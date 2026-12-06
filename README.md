# Premanand Maharaj YouTube Shorts Automation (24/7 Cloud, \$0/month)

A 100% automated, zero-cost system that researches trending devotional topics, generates **Hindi + Gujarati + English** Premanand Maharaj quote Shorts (18 seconds, 1080×1920), adds royalty-free music & spiritual backgrounds, and uploads **2 YouTube Shorts every day at 7:00 AM & 7:00 PM IST** using **GitHub Actions** — even when your PC is completely switched OFF.

---

## Architecture (All Free Services)

| Step | Free Tool / Service | Cost |
| --- | --- | --- |
| 24/7 Cloud Scheduler | **GitHub Actions** (`cron`: `30 1 * * *` & `30 13 * * *`) | \$0 |
| Trending Research | **YouTube Autocomplete** + **Google Trends RSS (India)** | \$0 |
| Hindi / Gujarati / English Quote + SEO | **Google Gemini API (Free Tier)** + curated fallback bank | \$0 |
| Background Images | **Pexels / Pixabay Free API** + local folder / gradient fallback | \$0 |
| Copyright-Safe Music | `assets/music/` (YouTube Audio Library / Pixabay Music) + ambient drone fallback | \$0 |
| Video Rendering (1080×1920) | **FFmpeg** + **Pango** (`Noto Sans Devanagari` + `Noto Sans Gujarati`) | \$0 |
| YouTube Upload | **YouTube Data API v3** (10,000 free quota units/day; 2 Shorts = ~3,200 units) | \$0 |

---

## Step-by-Step Setup Guide (15 Minutes, Zero Cost)

### 1. Create a GitHub Repository & Push This Project
1. Create a free account at [github.com](https://github.com) if you don't have one.
2. Create a new repository (e.g., `premanand-shorts-automation`).
   - **Tip:** Public repos get **unlimited** free GitHub Actions minutes; private repos get **2,000 free minutes/month** (this workflow uses only ~90–120 min/month, so both are \$0!).
3. Push this folder to GitHub:
   ```bash
   git init
   git add .
   git commit -m "Initial Premanand Maharaj Shorts automation"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/premanand-shorts-automation.git
   git push -u origin main
   ```

---

### 2. Get Your Free API Keys

#### A. Gemini API Key (Free Tier — Content, Titles, Hashtags)
1. Go to [Google AI Studio](https://aistudio.google.com/apikey).
2. Click **Create API Key** and copy it -> save for `GEMINI_API_KEY`.

#### B. Pexels or Pixabay API Key (Free — Devotional Backgrounds)
- **Pexels:** Sign up at [pexels.com/api](https://www.pexels.com/api/) and copy your free API key -> `PEXELS_API_KEY`.
- *(Optional)* **Pixabay:** Get a free key at [pixabay.com/api/docs](https://pixabay.com/api/docs/) -> `PIXABAY_API_KEY`.
- *(Optional)* You can also drop copyright-free flute/bhajan MP3 tracks into `assets/music/` and custom devotional images into `assets/backgrounds/`.

#### C. YouTube Data API v3 OAuth Credentials (Free — Auto Upload)
1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a new project (e.g. `PremanandShorts`).
2. Go to **APIs & Services -> Library**, search for **YouTube Data API v3**, and click **Enable**.
3. Go to **APIs & Services -> OAuth consent screen**:
   - Choose **External**, fill in App Name & your Gmail, save.
   - Under **Test users**, add your YouTube channel's Gmail address.
4. Go to **APIs & Services -> Credentials -> Create Credentials -> OAuth client ID**:
   - Application type: **Web application** (if using OAuth Playground below) or **Desktop app** (if running `scripts/get_youtube_token.py`).
   - If **Web application**, add Authorized Redirect URI: `https://developers.google.com/oauthplayground`
   - Copy your **Client ID** (`YOUTUBE_CLIENT_ID`) and **Client Secret** (`YOUTUBE_CLIENT_SECRET`).
5. Get your **Refresh Token** (`YOUTUBE_REFRESH_TOKEN`) using **either** method:
   - **Method 1 (No Python required — Browser):**
     1. Open [Google OAuth 2.0 Playground](https://developers.google.com/oauthplayground/).
     2. Click the gear icon (top right) -> check **Use your own OAuth credentials** -> paste your Client ID & Client Secret.
     3. On the left, enter scope: `https://www.googleapis.com/auth/youtube.upload` -> click **Authorize APIs** -> sign in with your YouTube channel Gmail and allow access.
     4. Click **Exchange authorization code for tokens** -> copy the **`refresh_token`** -> `YOUTUBE_REFRESH_TOKEN`.
   - **Method 2 (Local Python):**
     ```bash
     pip install google-auth-oauthlib
     python scripts/get_youtube_token.py
     ```

> **Important Google YouTube API Policy Note:**
> Newly created, unverified Google Cloud OAuth apps have `videos.insert` uploads restricted by Google to **Private** visibility until the project completes Google's free **YouTube API Services Audit / Verification** (or you publish the uploaded Shorts manually from YouTube Studio). To test safely right away, you can also set a repository variable `YOUTUBE_PRIVACY_STATUS=private` until your OAuth app is verified.

---

### 3. Add Secrets to GitHub Actions
In your GitHub repository, go to **Settings -> Secrets and variables -> Actions -> New repository secret** and add:

- `GEMINI_API_KEY`
- `PEXELS_API_KEY` *(optional)*
- `PIXABAY_API_KEY` *(optional)*
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

---

### 4. Test Once Before Going Live
1. Go to your GitHub repo -> **Actions** tab -> **Daily Premanand Maharaj YouTube Shorts**.
2. Click **Run workflow** -> select `dry_run = true` -> **Run workflow**.
3. Wait ~1–2 minutes, then download the `generated-short-...` artifact from the workflow run to preview your 18s Hindi + Gujarati + English Short!
4. When satisfied, run once with `dry_run = false` to verify YouTube upload.

After that, GitHub Actions will automatically generate and upload **2 Shorts every day** at **7:00 AM IST** and **7:00 PM IST**, 24/7, with your PC completely off!
