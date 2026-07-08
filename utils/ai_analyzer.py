"""
AI Resume Analyzer — Google Gemini REST API (no SDK)
Analyzes the resume and GENERATES professional portfolio content.
Does NOT simply copy-paste — rewrites summaries, enhances experience,
crafts project descriptions, and extracts all links properly.
"""
import json, re
import urllib.request
import urllib.error

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"

PROMPT = """You are an expert portfolio content writer and career coach with 15+ years of experience crafting professional portfolios for top-tier candidates.

Your task: ANALYZE this resume and GENERATE a professional portfolio. Do NOT copy-paste resume text. Instead, understand the candidate's background and produce polished, portfolio-quality content.

══════════════════════════════════════════════════════════
SECTION-BY-SECTION INSTRUCTIONS
══════════════════════════════════════════════════════════

CONTACT (extract factual data EXACTLY — no invention):
  • name, email, phone, location: copy verbatim from resume
  • linkedin: find any URL containing "linkedin.com/in/" in the text or in the CLICKABLE LINKS section.
    Always include https:// prefix. Example: https://linkedin.com/in/username
  • github: find any URL containing "github.com/" (but NOT github.com/orgs or raw gist URLs) in the text or CLICKABLE LINKS section.
    Always include https:// prefix. Example: https://github.com/username
  • website: any personal site/portfolio URL that is not LinkedIn or GitHub

HEADLINE (generate — do not copy):
  Write a 1-line professional title. Format: "Role | Specialization | X Years Experience"
  Example: "Full Stack Developer | React & Node.js Specialist | 3+ Years Experience"

SUMMARY (generate — do NOT copy from resume):
  Write a compelling 3–4 sentence professional bio:
  • Sentence 1: Who the candidate is (role, years of experience, core domain)
  • Sentence 2: Their strongest technical skills and what they build/deliver
  • Sentence 3: Key achievement or impact they've made
  • Sentence 4: Career ambition or value they bring to future employers
  Use confident, first-person-friendly language (write as if describing the person).
  Do NOT start with "I". Use third-person professional tone.

SKILLS (extract ALL — categorize cleanly):
  • technical: programming languages, frameworks, libraries, databases, cloud platforms
  • tools: dev tools, IDEs, project management, CI/CD, design tools
  • soft: leadership, communication, teamwork, etc. (only if mentioned)
  • languages_spoken: spoken languages if mentioned

EXPERIENCE (for each role — keep facts exact, REWRITE descriptions):
  • title, company, location, start_date, end_date: copy EXACTLY from resume
  • bullets: TRANSFORM each point:
    - Start with a strong action verb: Engineered, Architected, Delivered, Spearheaded, Optimized, Reduced, Increased, Designed, Built, Led, Automated, Integrated, Deployed, Streamlined
    - Follow STAR structure: [Action] [what was done] resulting in [impact/outcome]
    - If a number/metric exists in the original, KEEP it exactly
    - If no metric, use impact language: "significantly improving", "reducing manual effort", "enabling scalability"
    - Maximum 4 bullets per role — merge weak bullets into stronger combined points

EDUCATION (copy factual data exactly):
  • degree, institution, location, start_date, end_date, gpa: copy verbatim
  • details: relevant coursework or honors if mentioned

PROJECTS (for each project — keep tech accurate, REWRITE description):
  • title: exact title from resume
  • technologies: exact tech stack from resume
  • link: look for GitHub URL near this project name in the text or CLICKABLE LINKS section
  • description: REWRITE as 2-sentence portfolio description:
    - Sentence 1: What the project does and the problem it solves
    - Sentence 2: Technical approach and key outcome or feature
  • date: if mentioned

CERTIFICATIONS (copy factual data exactly):
  • name, issuer, date, link: copy verbatim

ACHIEVEMENTS (copy factual, rephrase for impact if needed):
  Transform plain facts into achievement statements that show value.

══════════════════════════════════════════════════════════
OUTPUT FORMAT — RETURN ONLY VALID JSON
══════════════════════════════════════════════════════════
No markdown. No code fences. No explanations. Start with { end with }.
NO trailing commas. ALL keys in double quotes. Use null for missing strings, [] for missing arrays.

{
  "contact": {
    "name": "Full Name",
    "email": "email@example.com",
    "phone": "+1-234-567-8900",
    "location": "City, Country",
    "linkedin": "https://linkedin.com/in/username",
    "github": "https://github.com/username",
    "website": "https://portfolio.com"
  },
  "headline": "Software Engineer | Full Stack & Cloud | 4+ Years Experience",
  "summary": "Professional bio written by you — 3-4 compelling sentences.",
  "skills": {
    "technical": ["Python", "React", "AWS", "PostgreSQL"],
    "soft": ["Leadership", "Communication"],
    "tools": ["Git", "Docker", "Jira", "VS Code"],
    "languages_spoken": ["English", "Hindi"]
  },
  "experience": [
    {
      "title": "Job Title",
      "company": "Company Name",
      "location": "City, Country",
      "start_date": "Jan 2022",
      "end_date": "Present",
      "bullets": [
        "Engineered a microservices-based backend using Node.js and PostgreSQL, reducing API response time by 40% and enabling the platform to handle 10x traffic growth.",
        "Architected and deployed a CI/CD pipeline using GitHub Actions and Docker, cutting deployment time from 2 hours to under 10 minutes."
      ]
    }
  ],
  "education": [
    {
      "degree": "B.Tech Computer Science",
      "institution": "University Name",
      "location": "City, Country",
      "start_date": "2018",
      "end_date": "2022",
      "gpa": "8.5/10",
      "details": ["Relevant coursework or honors"]
    }
  ],
  "projects": [
    {
      "title": "Project Name",
      "description": "Portfolio-quality 2-sentence description written by you.",
      "technologies": ["Python", "Flask", "React"],
      "link": "https://github.com/user/project",
      "date": "2023"
    }
  ],
  "certifications": [
    {
      "name": "AWS Solutions Architect",
      "issuer": "Amazon Web Services",
      "date": "2023",
      "link": ""
    }
  ],
  "achievements": ["Strong achievement statement that shows value"],
  "languages_spoken": ["English - Native", "Hindi - Fluent"],
  "volunteering": ["Volunteer description"],
  "publications": ["Paper title, Journal, 2023"],
  "interests": ["Machine Learning", "Photography"]
}

══════════════════════════════════════════════════════════
RESUME TEXT TO ANALYZE:
══════════════════════════════════════════════════════════
"""


def _api_get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _api_post(url: str, body: dict) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def _clean_json(raw: str) -> str:
    """Fix common Gemini JSON output problems before parsing."""
    # Strip markdown fences
    raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
    raw = re.sub(r'\s*```\s*$', '', raw, flags=re.MULTILINE)
    raw = raw.strip()

    # Remove trailing commas before } or ] (repeated passes for nesting)
    for _ in range(8):
        prev = raw
        raw = re.sub(r',(\s*[}\]])', r'\1', raw)
        if raw == prev:
            break

    # Remove JS-style block comments /* ... */ only when outside quoted strings
    # (line comments // are intentionally skipped — naive stripping destroys https:// URLs)
    raw = re.sub(r'/\*.*?\*/', '', raw, flags=re.DOTALL)

    # Fix Python-style literals
    raw = re.sub(r'\bNone\b', 'null',  raw)
    raw = re.sub(r'\bTrue\b', 'true',  raw)
    raw = re.sub(r'\bFalse\b', 'false', raw)

    # Remove non-breaking spaces and BOM
    raw = raw.replace('\xa0', ' ').lstrip('\ufeff')

    return raw


def _parse_json_robust(raw: str) -> dict:
    """Try multiple strategies to parse potentially malformed JSON."""
    cleaned = _clean_json(raw)

    # Strategy 1: find outermost { } via depth-tracking
    try:
        depth, start, end = 0, -1, -1
        for i, ch in enumerate(cleaned):
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if start != -1 and end > start:
            return json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError:
        pass

    # Strategy 2: regex match
    try:
        m = re.search(r'\{[\s\S]*\}', cleaned)
        if m:
            return json.loads(m.group())
    except json.JSONDecodeError:
        pass

    # Strategy 3: ast.literal_eval
    try:
        import ast
        m = re.search(r'\{[\s\S]*\}', cleaned)
        if m:
            result = ast.literal_eval(m.group())
            if isinstance(result, dict):
                return result
    except Exception:
        pass

    raise json.JSONDecodeError("Could not parse Gemini response as JSON", cleaned, 0)


def _list_models(api_key: str) -> list[str]:
    """Return model IDs that support generateContent, sorted by preference."""
    url = f"{GEMINI_BASE}/models?key={api_key}"
    try:
        data = _api_get(url)
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        if e.code in (400, 401, 403):
            raise ValueError(
                "Invalid API key. Please get a fresh key from "
                "https://aistudio.google.com/app/apikey — "
                "make sure it starts with 'AIza'."
            )
        raise ValueError(f"Could not reach Gemini API (HTTP {e.code}): {body[:200]}")
    except Exception as e:
        raise ValueError(f"Network error contacting Gemini: {e}")

    models = data.get("models", [])
    usable = [
        m["name"].replace("models/", "")
        for m in models
        if "generateContent" in m.get("supportedGenerationMethods", [])
    ]

    def rank(name: str) -> int:
        if "2.5" in name and "flash" in name: return 0
        if "2.0" in name and "flash" in name: return 1
        if "1.5" in name and "flash" in name and "8b" not in name: return 2
        if "1.5" in name and "flash" in name: return 3
        if "flash" in name: return 4
        if "pro" in name and "vision" not in name: return 5
        return 9

    usable.sort(key=rank)
    return usable


def analyze_with_gemini(resume_text: str, api_key: str) -> dict:
    """Call Gemini REST API — analyze resume and generate professional portfolio content."""
    models = _list_models(api_key)

    if not models:
        raise ValueError(
            "No Gemini models found for your API key. "
            "Enable the Gemini API at https://aistudio.google.com/app/apikey"
        )

    last_error = ""
    for model_id in models[:6]:
        url = f"{GEMINI_BASE}/models/{model_id}:generateContent?key={api_key}"
        body = {
            "contents": [{"parts": [{"text": PROMPT + resume_text[:28000]}]}],
            "generationConfig": {
                "temperature": 0.4,        # some creativity for rewrites, but grounded
                "maxOutputTokens": 8192,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = _api_post(url, body)
            raw = (
                resp.get("candidates", [{}])[0]
                   .get("content", {})
                   .get("parts", [{}])[0]
                   .get("text", "")
                   .strip()
            )
            if not raw:
                last_error = f"{model_id}: empty response"
                continue

            data = _parse_json_robust(raw)
            return _normalize(data)

        except json.JSONDecodeError as e:
            last_error = f"{model_id}: JSON parse error — {e}"
            continue
        except urllib.error.HTTPError as e:
            body_txt = e.read().decode()
            if "responseMimeType" in body_txt or "generationConfig" in body_txt:
                # Model doesn't support JSON mode — retry without it
                try:
                    body["generationConfig"].pop("responseMimeType", None)
                    resp2 = _api_post(url, body)
                    raw2 = (
                        resp2.get("candidates", [{}])[0]
                            .get("content", {})
                            .get("parts", [{}])[0]
                            .get("text", "")
                            .strip()
                    )
                    if raw2:
                        data = _parse_json_robust(raw2)
                        return _normalize(data)
                except Exception as e2:
                    last_error = f"{model_id} (no-json-mode): {e2}"
            else:
                last_error = f"{model_id}: HTTP {e.code} — {body_txt[:150]}"
            continue
        except Exception as e:
            last_error = f"{model_id}: {e}"
            continue

    raise ValueError(
        f"All Gemini models failed to analyze your resume. "
        f"Last error: {last_error}. "
        f"Please check your API key and try again."
    )


# ─── Normalization ─────────────────────────────────────────────────────────────

def _ensure_https(url: str) -> str:
    """Ensure URLs have https:// prefix."""
    if not url:
        return url
    url = url.strip().rstrip(".,;)")
    if url and not url.startswith("http"):
        url = "https://" + url
    return url


def _normalize(data: dict) -> dict:
    contact   = data.get("contact") or {}
    skills_raw = data.get("skills") or {}

    # Flatten all skills for the badge cloud
    all_skills: list[str] = []
    if isinstance(skills_raw, dict):
        for v in skills_raw.values():
            if isinstance(v, list):
                all_skills.extend(str(s).strip() for s in v if s)
    elif isinstance(skills_raw, list):
        all_skills = [str(s).strip() for s in skills_raw if s]

    seen, unique = set(), []
    for s in all_skills:
        k = s.lower()
        if k and k not in seen:
            seen.add(k)
            unique.append(s)

    langs = (
        data.get("languages_spoken")
        or (skills_raw.get("languages_spoken") if isinstance(skills_raw, dict) else None)
        or []
    )

    # Ensure social links have proper https:// prefix
    linkedin = _ensure_https(_str(contact.get("linkedin")))
    github   = _ensure_https(_str(contact.get("github")))
    website  = _ensure_https(_str(contact.get("website")))

    return {
        "contact": {
            "name":     _str(contact.get("name")),
            "email":    _str(contact.get("email")),
            "phone":    _str(contact.get("phone")),
            "location": _str(contact.get("location")),
            "linkedin": linkedin,
            "github":   github,
            "website":  website,
        },
        "headline":         _str(data.get("headline")),
        "summary":          _str(data.get("summary")),
        "skills":           unique,
        "skills_raw":       skills_raw if isinstance(skills_raw, dict) else {},
        "experience":       _lst(data.get("experience")),
        "education":        _lst(data.get("education")),
        "projects":         _lst(data.get("projects")),
        "certifications":   _lst(data.get("certifications")),
        "achievements":     _strlst(data.get("achievements")),
        "languages_spoken": _strlst(langs),
        "volunteering":     _strlst(data.get("volunteering")),
        "publications":     _strlst(data.get("publications")),
        "interests":        _strlst(data.get("interests")),
    }


def _str(v) -> str:
    return "" if v is None or v == "null" else str(v).strip()

def _lst(v) -> list:
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []

def _strlst(v) -> list:
    return [str(x).strip() for x in v if x and str(x).strip()] if isinstance(v, list) else []
