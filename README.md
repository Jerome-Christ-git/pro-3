# 🚀 AI Resume → Portfolio Generator

Beautiful custom web UI (Flask) + Google Gemini AI — **100% free, no subscriptions**.

---

## 📁 Project Structure

```
resume_portfolio/
├── app.py                   ← Flask server (entry point)
├── requirements.txt         ← Python dependencies
├── .env.example             ← Copy to .env and add your API key
├── utils/
│   ├── __init__.py
│   ├── pdf_parser.py        ← PDF text extraction (pdfplumber + PyPDF2)
│   └── ai_analyzer.py       ← Google Gemini AI resume parser
└── templates/
    ├── index.html            ← Upload page (custom UI, no Streamlit)
    └── portfolio.html        ← Generated portfolio (8 themes, fully custom)
```

---

## ⚙️ Setup & Run (VS Code Terminal)

### Step 1 — Get a FREE Gemini API Key
1. Go to: **https://aistudio.google.com/app/apikey**
2. Sign in with your Google account
3. Click **"Create API Key"** → copy the key (starts with `AIza...`)
> No credit card. No payment. 100% free.

---

### Step 2 — Open the folder in VS Code
```bash
cd resume_portfolio
```

### Step 3 — Create a virtual environment
```bash
python -m venv venv
```

### Step 4 — Activate it

**Windows:**
```bash
venv\Scripts\activate
```

**Mac / Linux:**
```bash
source venv/bin/activate
```

### Step 5 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 6 — (Optional) Set API key in .env
```bash
# Copy example file
cp .env.example .env

# Then open .env and replace: GEMINI_API_KEY=your_actual_key_here
```

### Step 7 — Run the app
```bash
python app.py
```

Open in browser: **http://localhost:5000**

---

## 🎯 How It Works

1. **Upload** your PDF resume on the homepage
2. **Enter** your Gemini API key (or set it in .env)
3. **Gemini AI** reads every word and extracts:
   - Name, email, phone, location, LinkedIn, GitHub, website
   - Professional summary
   - Technical skills, tools, soft skills
   - Work experience with bullets
   - Education with GPA
   - Projects with tech stack + links
   - Certifications with issuer & date
   - Achievements, languages, volunteering, interests
4. Your **portfolio page** loads instantly
5. **Customize** theme & font from the panel (top right)
6. **Download** the HTML file — works offline, share anywhere

---

## 🌐 FREE Permanent Public URL Options

### Option A — GitHub Pages (easiest for HTML)
1. Download your portfolio HTML
2. Create a GitHub repo → upload the HTML file as `index.html`
3. Go to repo **Settings → Pages** → set source to main branch
4. Your URL: `https://yourusername.github.io/your-repo-name`

### Option B — Netlify (drag & drop, 30 seconds)
1. Download your portfolio HTML
2. Go to **app.netlify.com** → drag the HTML file onto the page
3. Instant URL like `https://random-name.netlify.app`

### Option C — Deploy the full Flask app (Render.com — free)
1. Push this folder to GitHub
2. Go to **render.com** → New Web Service → connect repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add env var: `GEMINI_API_KEY=your_key`
6. Free permanent URL for the full app

---

## 🔧 Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `Invalid API key` | Check key at aistudio.google.com/app/apikey |
| `No text found in PDF` | PDF must be text-based (not a scanned image) |
| Port 5000 in use | Change port in app.py: `app.run(port=8080)` |
| AI returns empty data | Try a cleaner PDF — avoid graphics-heavy resumes |
