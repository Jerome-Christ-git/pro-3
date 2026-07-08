"""
PDF Parser — extracts raw text AND embedded hyperlinks from the resume PDF.
Hyperlinks (LinkedIn, GitHub, website) are appended as a special section
so the AI knows the exact clickable URLs from the document.
"""
import io, re


def _extract_links_pdfplumber(file_bytes: bytes) -> list[str]:
    """Extract hyperlink URIs via pdfplumber annotations."""
    links = []
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                annots = page.annots or []
                for annot in annots:
                    try:
                        # pdfplumber annot is a dict-like object
                        uri = (
                            annot.get("uri")
                            or annot.get("URI")
                            or (annot.get("A") or {}).get("URI")
                            or ""
                        )
                        if uri and isinstance(uri, (str, bytes)):
                            if isinstance(uri, bytes):
                                uri = uri.decode("utf-8", errors="replace")
                            uri = uri.strip()
                            if uri.startswith("http"):
                                links.append(uri)
                    except Exception:
                        pass
    except Exception:
        pass
    return links


def _extract_links_pypdf2(file_bytes: bytes) -> list[str]:
    """Extract hyperlink URIs via PyPDF2/pypdf annotation objects."""
    links = []
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            try:
                annots = page.get("/Annots")
                if not annots:
                    continue
                for annot_ref in annots:
                    try:
                        annot = annot_ref.get_object() if hasattr(annot_ref, "get_object") else annot_ref
                        if annot.get("/Subtype") != "/Link":
                            continue
                        action = annot.get("/A")
                        if action:
                            uri = action.get("/URI", "")
                            if hasattr(uri, "decode"):
                                uri = uri.decode("utf-8", errors="replace")
                            uri = str(uri).strip()
                            if uri.startswith("http"):
                                links.append(uri)
                    except Exception:
                        pass
            except Exception:
                pass
    except Exception:
        pass
    return links


def _find_urls_in_text(text: str) -> list[str]:
    """Find LinkedIn, GitHub, and other URLs written as plain text in resume."""
    found = []

    # Full URLs with protocol
    for m in re.finditer(r'https?://[^\s,)\]>\"\']+', text):
        found.append(m.group().rstrip(".,;)"))

    # linkedin.com/in/xxx without protocol
    for m in re.finditer(r'(?<![/\w])linkedin\.com/in/[\w\-]+', text, re.I):
        url = "https://" + m.group()
        if url not in found:
            found.append(url)

    # github.com/xxx without protocol
    for m in re.finditer(r'(?<![/\w])github\.com/[\w\-]+', text, re.I):
        url = "https://" + m.group()
        if url not in found:
            found.append(url)

    return found


def extract_text(file_bytes: bytes) -> str:
    """
    Extract all text from the PDF resume, then append any detected URLs/hyperlinks
    as a labelled section so the AI can pick up the exact clickable link values.
    """
    text = ""

    # ── Primary: pdfplumber ────────────────────────────────────────────────────
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            pages = [p.extract_text() for p in pdf.pages if p.extract_text()]
        text = "\n".join(pages)
    except Exception:
        pass

    # ── Fallback: PyPDF2 ───────────────────────────────────────────────────────
    if not text.strip():
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
            pages = [p.extract_text() for p in reader.pages if p.extract_text()]
            text = "\n".join(pages)
        except Exception as e:
            raise ValueError(f"Could not read PDF: {e}")

    if not text.strip():
        raise ValueError("No text found. Make sure the PDF is text-based, not a scanned image.")

    # Clean common PDF artifacts
    text = text.replace("\uf0b7", "•").replace("\u2022", "•")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    # ── Collect all URLs from annotations + plain text ─────────────────────────
    all_links: list[str] = []
    seen: set[str] = set()

    # 1. Embedded PDF hyperlinks (most reliable source)
    for url in (_extract_links_pdfplumber(file_bytes) + _extract_links_pypdf2(file_bytes)):
        u = url.strip().rstrip(".,;)")
        if u and u not in seen:
            seen.add(u)
            all_links.append(u)

    # 2. URLs written as plain text in the resume
    for url in _find_urls_in_text(text):
        u = url.strip().rstrip(".,;)")
        if u and u not in seen:
            seen.add(u)
            all_links.append(u)

    # ── Append links block so AI can see the actual URLs ──────────────────────
    if all_links:
        text += (
            "\n\n"
            "=== CLICKABLE LINKS FOUND IN THIS PDF ===\n"
            "Use these EXACT URLs for linkedin, github, website fields:\n"
            + "\n".join(f"  • {u}" for u in all_links)
            + "\n========================================="
        )

    return text
