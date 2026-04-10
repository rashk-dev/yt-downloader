import os
import json
import re
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_file, after_this_request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DOWNLOAD_DIR = Path(tempfile.gettempdir()) / "yt_downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# In-memory job tracker
jobs = {}


def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "_", name)


def run_download(job_id: str, url: str, fmt: str, quality: str):
    """Run yt-dlp in background thread."""
    job = jobs[job_id]
    try:
        out_dir = DOWNLOAD_DIR / job_id
        out_dir.mkdir(exist_ok=True)

        if fmt == "mp3":
            cmd = [
                "yt-dlp",
                "--no-playlist",
                "-x", "--audio-format", "mp3",
                "--audio-quality", "0",
                "-o", str(out_dir / "%(title)s.%(ext)s"),
                "--print-json",
                url,
            ]
        else:
            # Video: pick quality
            quality_map = {
                "best":   "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                "1080p":  "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]",
                "720p":   "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]",
                "480p":   "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]",
                "360p":   "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]",
            }
            fmt_str = quality_map.get(quality, quality_map["best"])
            cmd = [
                "yt-dlp",
                "--no-playlist",
                "-f", fmt_str,
                "--merge-output-format", "mp4",
                "-o", str(out_dir / "%(title)s.%(ext)s"),
                "--print-json",
                url,
            ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            raise RuntimeError(result.stderr[-500:] if result.stderr else "yt-dlp failed")

        # Find the downloaded file
        files = list(out_dir.iterdir())
        if not files:
            raise RuntimeError("No file downloaded")

        filepath = files[0]
        job["status"] = "done"
        job["filename"] = filepath.name
        job["filepath"] = str(filepath)

    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)


@app.route("/api/info", methods=["POST"])
def get_info():
    """Fetch video metadata without downloading."""
    data = request.get_json(force=True)
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    try:
        result = subprocess.run(
            ["yt-dlp", "--no-playlist", "--dump-json", "--no-warnings", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return jsonify({"error": "Could not fetch video info. Check the URL."}), 400

        info = json.loads(result.stdout)
        return jsonify({
            "title": info.get("title", "Unknown"),
            "thumbnail": info.get("thumbnail", ""),
            "duration": info.get("duration", 0),
            "uploader": info.get("uploader", ""),
            "view_count": info.get("view_count", 0),
            "formats": [
                {"label": "Best Quality (MP4)", "value": "best"},
                {"label": "1080p (MP4)",        "value": "1080p"},
                {"label": "720p (MP4)",         "value": "720p"},
                {"label": "480p (MP4)",         "value": "480p"},
                {"label": "360p (MP4)",         "value": "360p"},
                {"label": "MP3 Audio",          "value": "mp3"},
            ],
        })
    except json.JSONDecodeError:
        return jsonify({"error": "Failed to parse video info"}), 500
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Request timed out"}), 504
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/download", methods=["POST"])
def start_download():
    """Start an async download job."""
    data = request.get_json(force=True)
    url = data.get("url", "").strip()
    fmt = data.get("format", "best")   # "mp3" | "best" | "1080p" | ...
    quality = fmt if fmt != "mp3" else "best"

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "processing", "filename": None, "filepath": None, "error": None}

    thread = threading.Thread(target=run_download, args=(job_id, url, fmt, quality), daemon=True)
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/api/status/<job_id>", methods=["GET"])
def job_status(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify({
        "status": job["status"],
        "filename": job["filename"],
        "error": job["error"],
    })


@app.route("/api/file/<job_id>", methods=["GET"])
def serve_file(job_id: str):
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        return jsonify({"error": "File not ready"}), 404

    filepath = job["filepath"]
    if not filepath or not Path(filepath).exists():
        return jsonify({"error": "File missing on server"}), 404

    filename = job["filename"]

    @after_this_request
    def cleanup(response):
        def _del():
            time.sleep(5)
            try:
                Path(filepath).unlink(missing_ok=True)
                Path(filepath).parent.rmdir()
                del jobs[job_id]
            except Exception:
                pass
        threading.Thread(target=_del, daemon=True).start()
        return response

    return send_file(
        filepath,
        as_attachment=True,
        download_name=filename,
    )


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
