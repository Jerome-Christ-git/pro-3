"""
AI Resume → Portfolio Generator
Flask web app — custom UI, file-based storage, GitHub Gist publishing
Run: python app.py
"""
import os, json, uuid, secrets, io
from pathlib import Path
from flask import (
    Flask, render_template, request,
    jsonify, make_response, redirect, url_for
)
from dotenv import load_dotenv
from utils.pdf_parser import extract_text
from utils.ai_analyzer import analyze_with_gemini
import urllib.request, urllib.error

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", secrets.token_hex(16))

# ── Persistent file-based storage (survives restarts) ─────────────────────────
PORTFOLIOS_DIR = Path("portfolios")
PORTFOLIOS_DIR.mkdir(exist_ok=True)


def save_portfolio(sid: str, data: dict) -> None:
    path = PORTFOLIOS_DIR / f"{sid}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_portfolio(sid: str) -> dict | None:
    path = PORTFOLIOS_DIR / f"{sid}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    api_key = request.form.get("api_key", "").strip()
    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        return jsonify({"error": "Gemini API key is required. Get one free at https://aistudio.google.com/app/apikey"}), 400

    file = request.files.get("resume")
    if not file or not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file."}), 400

    try:
        file_bytes = file.read()
        raw_text = extract_text(file_bytes)
        data = analyze_with_gemini(raw_text, api_key)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        err = str(e)
        if "API_KEY" in err.upper() or "api key" in err.lower():
            return jsonify({"error": "Invalid API key. Please check your Gemini API key."}), 400
        return jsonify({"error": f"AI analysis failed: {err}"}), 500

    sid = str(uuid.uuid4())
    save_portfolio(sid, data)
    return jsonify({"ok": True, "sid": sid, "data": data})


@app.route("/portfolio/<sid>")
def portfolio(sid):
    data = load_portfolio(sid)
    if not data:
        return redirect(url_for("index"))
    theme = request.args.get("theme", "ocean")
    font  = request.args.get("font",  "Inter")
    return render_template("portfolio.html", data=data, theme=theme, font=font, sid=sid)


@app.route("/download/<sid>")
def download(sid):
    """Stream the portfolio HTML directly — no temp files, works on all OSes."""
    data = load_portfolio(sid)
    if not data:
        return redirect(url_for("index"))
    theme = request.args.get("theme", "ocean")
    font  = request.args.get("font",  "Inter")
    html  = render_template("portfolio.html", data=data, theme=theme, font=font, sid=sid, standalone=True)
    name  = (data.get("contact", {}).get("name") or "portfolio").replace(" ", "_")

    resp = make_response(html)
    resp.headers["Content-Disposition"] = f'attachment; filename="{name}_portfolio.html"'
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/publish/<sid>", methods=["POST"])
def publish(sid):
    """
    Publish portfolio to GitHub Gist → returns a permanent htmlpreview.github.io URL
    that renders the portfolio as a beautiful webpage for anyone who clicks it.
    """
    data = load_portfolio(sid)
    if not data:
        return jsonify({"error": "Portfolio not found. Please re-upload your resume."}), 404

    body   = request.get_json(silent=True) or {}
    theme  = body.get("theme", "ocean")
    font   = body.get("font",  "Inter")
    token  = body.get("github_token", "").strip()

    if not token:
        return jsonify({"error": "GitHub token is required. Follow the 3 steps above to get your free token."}), 400

    html = render_template(
        "portfolio.html", data=data,
        theme=theme, font=font, sid=sid, standalone=True
    )

    try:
        name = data.get("contact", {}).get("name") or "Portfolio"
        url  = _github_gist_deploy(html, token, name)
        data["_published_url"] = url
        save_portfolio(sid, data)
        return jsonify({"ok": True, "url": url})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Publish failed: {e}"}), 500


def _github_gist_deploy(html: str, token: str, name: str = "Portfolio") -> str:
    """
    Create a public GitHub Gist with the portfolio HTML.
    Returns a htmlpreview.github.io URL — renders as a real webpage for anyone.

    Get a free token:
      github.com → Settings → Developer settings →
      Personal access tokens → Tokens (classic) → New token →
      name it 'Portfolio' → tick 'gist' only → Generate → copy
    """
    safe_name = name.replace(" ", "_").replace("/", "-")
    filename  = f"{safe_name}_portfolio.html"

    payload = json.dumps({
        "description": f"{name} — Portfolio (AI Resume Generator)",
        "public": True,
        "files": {filename: {"content": html}}
    }).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
        "User-Agent": "ResumePortfolioGenerator/1.0",
    }

    req = urllib.request.Request(
        "https://api.github.com/gists",
        data=payload,
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))

            # Get raw URL from the response
            files    = result.get("files", {})
            raw_url  = None
            for fname, fdata in files.items():
                raw_url = fdata.get("raw_url", "")
                break

            if not raw_url:
                raise ValueError("GitHub did not return a file URL. Please try again.")

            # htmlpreview.github.io renders raw gist HTML as a proper webpage
            rendered_url = f"https://htmlpreview.github.io/?{raw_url}"
            return rendered_url

    except urllib.error.HTTPError as e:
        body_txt = e.read().decode("utf-8", errors="replace")
        if e.code in (401, 403):
            raise ValueError(
                "Invalid GitHub token. Make sure you copied the full token "
                "and selected the 'gist' scope when creating it."
            )
        if e.code == 422:
            raise ValueError("GitHub rejected the upload — the portfolio HTML may be too large.")
        raise ValueError(f"GitHub API error (HTTP {e.code}): {body_txt[:300]}")
    except urllib.error.URLError as e:
        raise ValueError(f"Network error reaching GitHub: {e.reason}")


if __name__ == "__main__":
    print("\n🚀  Resume Portfolio Generator")
    print("   Open  → http://localhost:5000")
    print("   Portfolios saved in → portfolios/\n")
    app.run(debug=True, port=5000)
