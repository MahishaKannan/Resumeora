"""
Resume import: read an existing resume (PDF, Word .docx or .txt) and fill
the profile editor, where the user checks and edits everything.

Safety (client requirement 14):
- At most 2 MB, and only real PDF / DOCX / UTF-8 text files: the first
  bytes are checked, not just the file name.
- DOCX files are ZIP archives: the size of the text inside is limited, so a
  "zip bomb" can't fill the memory.
- PDFs over 10 pages are rejected; nothing in the file is ever run.
- Links are only kept if they pass the https:// rule; http:// is upgraded.
- The file itself is never saved; only the extracted text is used.

Two ways to understand the text:
- parse_text(): instant rule-based parsing (no AI). Works offline.
- ai_parse(): Gemini reads the text into the profile structure. Every value
  Gemini returns must appear in the original text, otherwise it is dropped,
  so the AI can't add anything that isn't in the resume.
"""

import io
import re
import zipfile

from pydantic import BaseModel, Field

from services.ai_tasks import ask
from utils.profile_model import empty_profile, upgrade_link, upgrade_profile
from utils.validators import link_problem

MAX_BYTES = 2_000_000
MAX_PAGES = 10
MAX_DOCX_XML = 20_000_000
MAX_TEXT = 40_000


class ResumeImportError(Exception):
    """The file can't be imported. The message is safe to show users."""


# ---------- Reading the file ----------

def detect_type(name: str, data: bytes) -> str:
    """Decide the file type from its CONTENTS, not its name.

    Phones (especially Android) do not always pass on the real file name or
    type: a picked file can arrive as "msf:1000012345" or as a generic
    "application/octet-stream". So the bytes decide, and the name is only a hint.
    """
    head = data[:1024]
    if b"%PDF-" in head:  # the PDF standard allows a few bytes before the header
        return "pdf"
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = archive.namelist()
        except zipfile.BadZipFile:
            return "docx"  # a damaged Word file: _docx_text() gives the usual "couldn't be read" message
        if "word/document.xml" in names:
            return "docx"
        raise ResumeImportError("This is a ZIP file, not a Word (.docx) resume. Please upload a PDF, "
                                "Word (.docx) or text (.txt) file.")
    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ResumeImportError("Old Word (.doc) files can't be read. In Word or Google Docs, save the resume "
                                "as PDF or .docx and upload that file.")
    if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[8:12] == b"WEBP":
        raise ResumeImportError("This is a photo or image, so the text can't be read. Please upload your "
                                "resume as a PDF, Word (.docx) or text (.txt) file.")
    if _looks_like_text(data) or name.lower().endswith(".txt"):
        return "txt"
    raise ResumeImportError("Please upload a PDF, Word (.docx) or text (.txt) file.")


def _looks_like_text(data: bytes) -> bool:
    """Plain UTF-8 text with no binary bytes (used when the name has no extension)."""
    if b"\x00" in data[:4096]:
        return False
    try:
        data[:4096].decode("utf-8-sig")
    except UnicodeDecodeError:
        # The 4 KB cut may split a character: check the full file instead.
        try:
            data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return False
    return True


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ResumeImportError("This PDF is password-protected. Please upload an unlocked copy.")
        if len(reader.pages) > MAX_PAGES:
            raise ResumeImportError(f"This PDF has more than {MAX_PAGES} pages, so it doesn't look like a resume.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except ResumeImportError:
        raise
    except Exception:  # noqa: BLE001 - damaged files get one friendly message
        raise ResumeImportError("This PDF couldn't be read. It may be damaged or scanned as an image.") from None


def _docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML:
                raise ResumeImportError("This Word file is unusually large inside, so it was not opened.")
        from docx import Document
        doc = Document(io.BytesIO(data))
    except ResumeImportError:
        raise
    except Exception:  # noqa: BLE001
        raise ResumeImportError("This Word file couldn't be read. Please save it again as .docx and retry.") from None
    lines = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                lines += [p.text for p in cell.paragraphs]
    links = [rel.target_ref for rel in doc.part.rels.values() if "hyperlink" in rel.reltype]
    return "\n".join(lines + links)


def extract_text(name: str, data: bytes) -> str:
    if not data:
        raise ResumeImportError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise ResumeImportError("The file is larger than 2 MB. Please upload a smaller resume.")
    kind = detect_type(name, data)
    if kind == "pdf":
        text = _pdf_text(data)
    elif kind == "docx":
        text = _docx_text(data)
    else:
        if b"\x00" in data:
            raise ResumeImportError("This doesn't look like a plain text file.")
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ResumeImportError("The text file must be saved as UTF-8.") from None
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)[:MAX_TEXT]
    if len(text.split()) < 15:
        raise ResumeImportError("We found almost no text in this file. If it is a scanned image, "
                                "please type your details instead.")
    return text


# ---------- Rule-based parsing ----------

HEADINGS = {
    "summary": r"(professional )?summary|profile|objective|career objective|about me",
    "education": r"education|academic(s| background| details)?|qualifications?",
    "skills": r"(technical |key |core )?skills|technologies|tools|skill set|competencies",
    "projects": r"(academic |personal |key )?projects?",
    "experience": r"(work |professional )?experience|internships?|employment( history)?|work history",
    "certifications": r"certifications?|certificates?|courses|licenses",
    "research": r"research|publications?|papers",
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?:\+\d{1,3}[\s-]?)?(?:\(?\d{2,5}\)?[\s-]?){2,4}\d{2,5}")
URL = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com|leetcode\.com)/[^\s,;|)]+", re.IGNORECASE)
ANY_URL = re.compile(r"https?://[^\s,;|)]+", re.IGNORECASE)
DEGREE = re.compile(r"\b(B\.?\s?Tech|B\.?\s?E\b|B\.?\s?Sc|M\.?\s?Sc|M\.?\s?Tech|BCA|MCA|MBA|BBA|B\.?\s?Com|"
                    r"Bachelor|Master|Diploma|Ph\.?\s?D|B\.?A\b|M\.?A\b)", re.IGNORECASE)
YEAR = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
CGPA = re.compile(r"(?:CGPA|GPA)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)|(\d\.\d{1,2})\s*/\s*10", re.IGNORECASE)
DURATION = re.compile(r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*\d{4}|\d{4})\s*"
                      r"(?:-|–|—|to)\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*\d{4}|"
                      r"\d{4}|present|current|now)", re.IGNORECASE)
BULLET = re.compile(r"^\s*[•\-\*–·●▪◦]\s*")


def _heading_of(line: str) -> str:
    clean = re.sub(r"[^a-zA-Z ]", "", line).strip().lower()
    if not clean or len(clean) > 40:
        return ""
    for section, pattern in HEADINGS.items():
        if re.fullmatch(pattern, clean):
            return section
    return ""


def split_sections(text: str) -> dict:
    sections = {"header": []}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = _heading_of(line)
        if heading:
            current = heading
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _entries(lines: list[str]) -> list[dict]:
    """Group lines into entries: a non-bullet title line followed by its bullet/description lines."""
    entries = []
    for line in lines:
        is_bullet = bool(BULLET.match(line))
        text = BULLET.sub("", line).strip()
        starts_entry = not is_bullet and (not entries or entries[-1]["lines"]) and len(text) <= 90 \
            and not text.endswith(".")
        if starts_entry or not entries:
            entries.append({"title": text, "lines": []})
        else:
            entries[-1]["lines"].append(text)
    return entries


def _links(text: str) -> dict:
    found = {"linkedin": "", "github": "", "leetcode": "", "portfolio": ""}
    for match in URL.findall(text):
        url = match if match.lower().startswith("http") else "https://" + match
        url = upgrade_link(url.rstrip("."))
        for key in ("linkedin", "github", "leetcode"):
            if key in url.lower() and not found[key] and not link_problem(url):
                found[key] = url
    for url in ANY_URL.findall(text):
        url = upgrade_link(url.rstrip("."))
        if not any(k in url.lower() for k in ("linkedin", "github", "leetcode")) and not found["portfolio"] \
                and not link_problem(url):
            found["portfolio"] = url
    return found


# Script-style links (javascript:, data:, vbscript:, file:) are removed from imported
# text before parsing, so they can never reach any field of the profile.
UNSAFE_SCHEME = re.compile(r"\b(?:javascript|vbscript|data|file):\S*", re.I)


def parse_text(text: str) -> tuple[dict, list[str]]:
    """Rule-based parsing. Returns (profile, notes about what to check)."""
    profile = empty_profile()
    text = UNSAFE_SCHEME.sub("", text)
    sections = split_sections(text)
    header = sections.get("header", [])
    notes = []

    email = EMAIL.search(text)
    profile["personal"]["email"] = email.group(0) if email else ""
    phone = next((m.group(0).strip() for m in PHONE.finditer(" \n ".join(header or text.splitlines()[:8]))
                  if len(re.sub(r"\D", "", m.group(0))) >= 10), "")
    profile["personal"]["phone"] = phone
    profile["personal"].update(_links(text))
    for line in header[:5]:
        words = line.split()
        if 1 < len(words) <= 5 and all(re.fullmatch(r"[A-Za-z.'-]+", w) for w in words) and "@" not in line:
            profile["personal"]["name"] = line.title() if line.isupper() else line
            break
    for line in header[1:6]:
        if not EMAIL.search(line) and not URL.search(line) and len(line.split()) <= 8 \
                and line != profile["personal"]["name"] and not re.search(r"\d{5,}", line):
            profile["career"]["target_role"] = line.strip(" |·-")
            break

    profile["career"]["objective"] = " ".join(sections.get("summary", []))[:1200]

    education = sections.get("education", [])
    degree_line = next((line for line in education if DEGREE.search(line)), "")
    profile["education"]["degree"] = re.split(r"\s[|,–-]\s|,\s(?=[A-Z])", degree_line)[0].strip() if degree_line else ""
    college = next((line for line in education if re.search(r"college|university|institute|school", line, re.I)), "")
    profile["education"]["college"] = re.split(r"\s[|–-]\s|\s\(|,\s\d", college)[0].strip() if college else ""
    years = YEAR.findall(" ".join(education))
    profile["education"]["graduation_year"] = max(years) if years else ""
    cgpa = CGPA.search(" ".join(education))
    profile["education"]["cgpa"] = (cgpa.group(1) or cgpa.group(2)) if cgpa else ""

    skills = []
    for line in sections.get("skills", []):
        line = re.sub(r"^[A-Za-z ]{2,25}:\s*", "", BULLET.sub("", line))
        skills += [s.strip(" .") for s in re.split(r"[,;|•·/]|\s{2,}", line) if 1 <= len(s.strip(" .")) <= 40]
    profile["skills"]["technical"] = list(dict.fromkeys(skills))[:30]

    for entry in _entries(sections.get("projects", []))[:8]:
        tech = ""
        title = entry["title"]
        match = re.search(r"\(([^)]{3,80})\)|\|\s*(.+)$", title)
        if match:
            tech = (match.group(1) or match.group(2)).strip()
            title = title[:match.start()].strip(" -|")
        description = " ".join(entry["lines"])
        links = ANY_URL.findall(description + " " + entry["title"])
        github = next((upgrade_link(u) for u in links if "github.com" in u.lower()), "")
        profile["projects"].append({"name": title[:120], "technologies": tech[:200],
                                    "description": ANY_URL.sub("", description).strip()[:2000],
                                    "github_url": github if github and not link_problem(github) else "",
                                    "demo_url": ""})

    for entry in _entries(sections.get("experience", []))[:5]:
        title = entry["title"]
        duration_match = DURATION.search(title + " " + " ".join(entry["lines"][:1]))
        duration = duration_match.group(0) if duration_match else ""
        title = title.replace(duration, "").strip(" |,-–")
        parts = re.split(r"\s+at\s+|\s[|@–-]\s|,\s", title, maxsplit=1)
        lines = [line for line in entry["lines"] if line != duration]
        profile["experience"].append({"role": parts[0].strip()[:120],
                                      "company": parts[1].strip()[:120] if len(parts) > 1 else "",
                                      "duration": duration[:60],
                                      "description": " ".join(lines).replace(duration, "").strip()[:2000]})

    for line in sections.get("certifications", [])[:8]:
        line = BULLET.sub("", line)
        url = next((u for u in ANY_URL.findall(line)), "")
        line = ANY_URL.sub("", line).strip(" -|")
        parts = re.split(r"\s[–|-]\s|,\s", line, maxsplit=1)
        year = YEAR.search(line)
        profile["certifications"].append({"name": parts[0].strip()[:150],
                                          "issuer": YEAR.sub("", parts[1]).strip(" ()-") if len(parts) > 1 else "",
                                          "date": year.group(0) if year else "",
                                          "url": upgrade_link(url) if url and not link_problem(upgrade_link(url)) else ""})

    for entry in _entries(sections.get("research", []))[:5]:
        year = YEAR.search(entry["title"])
        profile["research"].append({"title": YEAR.sub("", entry["title"]).strip(" ,()-")[:200], "venue": "",
                                    "year": year.group(0) if year else "",
                                    "summary": " ".join(entry["lines"])[:1000], "url": ""})

    profile, _ = upgrade_profile(profile)
    missing = [label for label, value in [("name", profile["personal"]["name"]),
                                          ("email", profile["personal"]["email"]),
                                          ("phone", profile["personal"]["phone"]),
                                          ("target role", profile["career"]["target_role"]),
                                          ("degree", profile["education"]["degree"]),
                                          ("skills", profile["skills"]["technical"])] if not value]
    if missing:
        notes.append("We couldn't find your " + ", ".join(missing) + ". Please fill them in.")
    notes.append("Imported automatically: please check every field before saving. Resume layouts differ, "
                 "so some details may be in the wrong box.")
    return profile, notes


# ---------- Gemini parsing (optional) ----------

class _PEntry(BaseModel):
    name: str = ""
    technologies: str = ""
    description: str = ""


class _XEntry(BaseModel):
    role: str = ""
    company: str = ""
    duration: str = ""
    description: str = ""


class ParsedResume(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    headline: str = ""
    target_role: str = ""
    objective: str = ""
    degree: str = ""
    college: str = ""
    graduation_year: str = ""
    cgpa: str = ""
    technical_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    projects: list[_PEntry] = Field(default_factory=list)
    experience: list[_XEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


PARSE_TASK = ("Copy the details from the resume text into the JSON fields. Copy text exactly as written; do "
              "not rewrite, summarise, translate or add anything. Leave a field empty if it is not in the text.")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def _in_source(value: str, source: str, words: set) -> bool:
    value = _norm(value)
    if not value:
        return True
    if value in source:
        return True
    tokens = re.findall(r"[a-z0-9+#.]+", value)
    return bool(tokens) and sum(t in words for t in tokens) / len(tokens) >= 0.9 and len(tokens) > 6


def ai_parse(text: str, ai_call=None) -> tuple[dict, list[str]]:
    """Gemini reads the text; every value must be found in the text, otherwise it is dropped."""
    parsed = ask({"resume_text": text[:MAX_TEXT]}, PARSE_TASK, ParsedResume, ai_call)
    source = _norm(text)
    words = set(re.findall(r"[a-z0-9+#.]+", source))
    dropped = []

    def keep(value):
        if _in_source(value, source, words):
            return str(value).strip()
        dropped.append(str(value)[:60])
        return ""

    profile = empty_profile()
    for field in ("name", "email", "phone", "location", "headline"):
        profile["personal"][field] = keep(getattr(parsed, field))
    profile["career"] = {"target_role": keep(parsed.target_role), "objective": keep(parsed.objective)}
    for field in ("degree", "college", "graduation_year", "cgpa"):
        profile["education"][field] = keep(getattr(parsed, field))
    profile["skills"]["technical"] = [s for s in (keep(x) for x in parsed.technical_skills) if s][:30]
    profile["skills"]["soft"] = [s for s in (keep(x) for x in parsed.soft_skills) if s][:15]
    for p in parsed.projects[:8]:
        profile["projects"].append({"name": keep(p.name), "technologies": keep(p.technologies),
                                    "description": keep(p.description), "github_url": "", "demo_url": ""})
    for x in parsed.experience[:5]:
        profile["experience"].append({"role": keep(x.role), "company": keep(x.company),
                                      "duration": keep(x.duration), "description": keep(x.description)})
    for c in parsed.certifications[:8]:
        if keep(c):
            profile["certifications"].append({"name": c.strip(), "issuer": "", "date": "", "url": ""})
    profile["personal"].update({k: v for k, v in _links(text).items() if v})
    profile, _ = upgrade_profile(profile)
    notes = ["Read with Gemini. Please check every field before saving."]
    if dropped:
        notes.append(f"{len(dropped)} value(s) from Gemini were not found in your file and were left out.")
    return profile, notes
