# 🎬 VORTEX — YouTube Downloader

A free, self-hosted YouTube downloader with a beautiful UI.  
**Frontend** → GitHub Pages (free) | **Backend** → Render or Railway (free tier)

---

## 📁 Project Structure

```
yt-downloader/
├── frontend/          ← Static site (deploys to GitHub Pages)
│   ├── index.html
│   └── app.js
├── backend/           ← Python Flask API
│   ├── app.py
│   ├── requirements.txt
│   └── Procfile
├── .github/
│   └── workflows/
│       └── deploy.yml ← Auto-deploys frontend to GitHub Pages
├── render.yaml        ← One-click Render deploy config
└── railway.toml       ← Railway deploy config
```

---

## 🚀 Deployment Guide

### Step 1 — Fork / Push to GitHub

1. Create a new GitHub repository (e.g. `yt-downloader`)
2. Push this entire folder to it:

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/yt-downloader.git
git push -u origin main
```

---

### Step 2 — Deploy the Backend (Free)

Choose **one** of these free options:

#### Option A — Render (Recommended)
1. Go to [render.com](https://render.com) and sign up (free)
2. Click **New → Web Service**
3. Connect your GitHub repo
4. Set **Root Directory** to `backend`
5. Set **Build Command**: `pip install -r requirements.txt`
6. Set **Start Command**: `gunicorn app:app --workers 2 --timeout 300 --bind 0.0.0.0:$PORT`
7. Choose **Free** plan → **Create Web Service**
8. Wait for deploy. Copy your URL: `https://YOUR-APP.onrender.com`

> ⚠️ Free Render services sleep after 15 min inactivity. First request after sleep takes ~30s.

#### Option B — Railway
1. Go to [railway.app](https://railway.app) and sign up (free tier: $5/mo credit)
2. Click **New Project → Deploy from GitHub repo**
3. Select your repo
4. Railway auto-detects the config from `railway.toml`
5. Copy your URL from the **Settings → Domains** tab

---

### Step 3 — Configure the Frontend

Open `frontend/app.js` and replace:

```js
const API_BASE = "https://YOUR-BACKEND-URL.onrender.com";
```

With your actual backend URL, e.g.:

```js
const API_BASE = "https://yt-downloader-api.onrender.com";
```

Commit and push:

```bash
git add frontend/app.js
git commit -m "Set backend URL"
git push
```

---

### Step 4 — Enable GitHub Pages

1. Go to your repo → **Settings → Pages**
2. Under **Source**, select **GitHub Actions**
3. The workflow (`.github/workflows/deploy.yml`) will auto-deploy your frontend
4. Your site will be live at: `https://YOUR_USERNAME.github.io/yt-downloader/`

---

## 🛠 Local Development

### Backend

```bash
cd backend
pip install -r requirements.txt
python app.py
# Runs on http://localhost:5000
```

### Frontend

```bash
cd frontend
# Temporarily set API_BASE = "http://localhost:5000" in app.js
python -m http.server 8080
# Open http://localhost:8080
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/info` | Get video metadata |
| POST | `/api/download` | Start async download job |
| GET | `/api/status/:job_id` | Poll job status |
| GET | `/api/file/:job_id` | Download the file |
| GET | `/api/health` | Health check |

---

## ⚠️ Legal Notice

This tool is for **personal use only**.  
Only download content you have the right to download.  
Respect copyright laws and [YouTube's Terms of Service](https://www.youtube.com/t/terms).

---

## 🧰 Tech Stack

- **Frontend**: Vanilla HTML/CSS/JS — no build step needed
- **Backend**: Python, Flask, [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- **Deploy**: GitHub Pages + Render/Railway free tier
