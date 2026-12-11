"""
The five resume layouts and seven colour themes, described in one place.

Each template has a short description and the design values (colours
and fonts) that the preview (CSS), the PDF and the Word file all use,
so the three outputs look alike.

- Classic ATS: one column, black on white, plain headings. No colours,
  columns, icons or tables, so applicant tracking systems read it easily.
- Modern Professional: a deep violet header band, accent headings with a
  side bar, skill chips and right-aligned dates.
- Minimal Elegant: serif typography, centred name, section labels in a
  narrow left column, thin hairlines and generous white space.
- Creative Professional: two columns. A violet sidebar holds contact
  details, links, skills and certificates; the main column holds the rest.
- Executive Timeline: a split header (name left, contact right), a tinted
  summary box, a three-column skills grid and a vertical timeline with
  dates in a left gutter for experience, projects and research.

Colour themes only change colours (accent, headings, header band,
sidebar, light tint), never the layout, so every theme stays readable
and ATS-friendly. "Template colours" keeps each layout's own colours.
"""

import copy

from utils.profile_model import DEFAULT_TEMPLATE, DEFAULT_THEME, TEMPLATE_NAMES, THEME_NAMES

TEMPLATES = {
    "Classic ATS": {
        "key": "classic",
        "tagline": "Clean, single-column and ATS-friendly.",
        "best_for": "Job portals, large companies and online applications.",
        "features": ["Single column", "No graphics or columns", "Standard headings"],
        "accent": "#111111", "heading": "#111111", "text": "#1A1A1A", "muted": "#444444",
        "band": None, "sidebar": None, "tint": "#F2F2F2", "soft": "#444444", "link": "#1A1A1A",
        "pdf_font": "sans", "docx_font": "Arial", "docx_heading_font": "Arial",
    },
    "Modern Professional": {
        "key": "modern",
        "tagline": "Bold header band with violet accents.",
        "best_for": "Tech roles, product teams and modern companies.",
        "features": ["Colour header", "Accent headings", "Skill chips"],
        "accent": "#7C3AED", "heading": "#2E1065", "text": "#1F1A2E", "muted": "#5B5670",
        "band": "#2E1065", "sidebar": "#6D28D9", "tint": "#F3EEFF", "soft": "#DDD6FE", "link": "#6D28D9",
        "pdf_font": "sans", "docx_font": "Calibri", "docx_heading_font": "Calibri",
    },
    "Minimal Elegant": {
        "key": "minimal",
        "tagline": "Serif type, quiet lines and lots of space.",
        "best_for": "Research, design-minded and academic applications.",
        "features": ["Serif typography", "Side labels", "Hairline dividers"],
        "accent": "#6B5B73", "heading": "#2A2230", "text": "#2A2230", "muted": "#6E6475",
        "band": None, "sidebar": None, "tint": "#F4F0F5", "soft": "#D9D2DD", "link": "#4A3A55",
        "pdf_font": "serif", "docx_font": "Georgia", "docx_heading_font": "Georgia",
    },
    "Creative Professional": {
        "key": "creative",
        "tagline": "Two columns with a violet sidebar.",
        "best_for": "Startups, internships, hackathons and portfolios.",
        "features": ["Two columns", "Gradient sidebar", "Project highlights"],
        "accent": "#DB2777", "heading": "#3B0764", "text": "#1F1A2E", "muted": "#5B5670",
        "band": None, "sidebar": "#4C1D95", "tint": "#FDF2F8", "soft": "#FBCFE8", "link": "#7C3AED",
        "pdf_font": "sans", "docx_font": "Calibri", "docx_heading_font": "Calibri",
    },
    "Executive Timeline": {
        "key": "timeline",
        "tagline": "Split header and a dated career timeline.",
        "best_for": "Experienced candidates, consulting and management roles.",
        "features": ["Split header", "Timeline with date gutter", "Skills grid"],
        "accent": "#4F46E5", "heading": "#1E1B4B", "text": "#1F2937", "muted": "#4B5563",
        "band": None, "sidebar": None, "tint": "#EEF2FF", "soft": "#C7D2FE", "link": "#4338CA",
        "pdf_font": "sans", "docx_font": "Calibri", "docx_heading_font": "Calibri",
    },
}

assert list(TEMPLATES) == TEMPLATE_NAMES  # one source of truth for the names

# The seven colour themes. Each value replaces the template's own colour.
THEMES = {
    "Midnight Violet": {"accent": "#7C3AED", "heading": "#2E1065", "band": "#2E1065", "sidebar": "#4C1D95",
                        "tint": "#F3EEFF", "soft": "#DDD6FE", "link": "#6D28D9"},
    "Ocean Blue": {"accent": "#0369A1", "heading": "#0C2D48", "band": "#0C4A6E", "sidebar": "#075985",
                   "tint": "#E0F2FE", "soft": "#BAE6FD", "link": "#0369A1"},
    "Emerald Green": {"accent": "#047857", "heading": "#064E3B", "band": "#064E3B", "sidebar": "#065F46",
                      "tint": "#D1FAE5", "soft": "#A7F3D0", "link": "#047857"},
    "Crimson Red": {"accent": "#B91C1C", "heading": "#450A0A", "band": "#7F1D1D", "sidebar": "#991B1B",
                    "tint": "#FEE2E2", "soft": "#FECACA", "link": "#B91C1C"},
    "Slate Graphite": {"accent": "#475569", "heading": "#0F172A", "band": "#1E293B", "sidebar": "#334155",
                       "tint": "#F1F5F9", "soft": "#CBD5E1", "link": "#334155"},
    "Amber Gold": {"accent": "#B45309", "heading": "#451A03", "band": "#78350F", "sidebar": "#92400E",
                   "tint": "#FEF3C7", "soft": "#FDE68A", "link": "#B45309"},
    "Teal Lagoon": {"accent": "#0F766E", "heading": "#134E4A", "band": "#134E4A", "sidebar": "#115E59",
                    "tint": "#CCFBF1", "soft": "#99F6E4", "link": "#0F766E"},
}

assert ["Template colours", *THEMES] == THEME_NAMES

# Templates without a header band or sidebar keep None there, whatever the theme.
_THEMED_KEYS = ("accent", "heading", "band", "sidebar", "tint", "soft", "link")


def get_template_spec(name: str, theme: str = DEFAULT_THEME) -> dict:
    """Return the design values for a template in a colour theme.

    Unknown template names fall back to Classic ATS; unknown themes keep
    the template's own colours. A new dict is returned every time.
    """
    spec = copy.deepcopy(TEMPLATES.get(name, TEMPLATES[DEFAULT_TEMPLATE]))
    colours = THEMES.get(theme)
    if colours:
        for key in _THEMED_KEYS:
            if key in ("band", "sidebar") and spec[key] is None:
                continue
            spec[key] = colours[key]
        if spec["key"] == "minimal":
            spec["soft"] = TEMPLATES["Minimal Elegant"]["soft"]  # hairlines stay light grey
    spec["theme"] = theme if colours else DEFAULT_THEME
    return spec


def css_variables(spec: dict) -> str:
    """The theme colours as CSS custom properties for the preview."""
    pairs = [(key, spec[key]) for key in _THEMED_KEYS if spec.get(key)]
    return "; ".join(f"--rv-{key}: {value}" for key, value in pairs)


# A fictional resume used for the template thumbnails on the Templates page.
# It is NOT the user's data and is never saved.
SAMPLE_RESUME = {
    "style": "Professional",
    "personal": {
        "name": "Riya Sharma", "headline": "Final-year IT student", "email": "riya@example.com",
        "phone": "+91 90000 12345", "location": "Pune, India",
        "linkedin": "https://www.linkedin.com/in/riya-sample", "github": "https://github.com/riya-sample",
        "leetcode": "", "portfolio": "https://riya.example.com",
    },
    "target_role": "Data Analyst",
    "summary": "Data analyst in training with projects in Python, SQL and dashboards. "
               "B.Sc. IT student who enjoys turning raw data into clear reports.",
    "education": {"degree": "B.Sc. Information Technology", "college": "Sample College of Science",
                  "graduation_year": "2027", "cgpa": "8.9"},
    "skills": {"technical": ["Python", "SQL", "Pandas", "Power BI", "Excel"],
               "soft": ["Communication", "Teamwork"]},
    "projects": [
        {"name": "Sales Dashboard", "technologies": "Python, Pandas, Power BI",
         "github_url": "https://github.com/riya-sample/sales", "demo_url": "",
         "bullets": ["Built a dashboard that summarises monthly sales by region.",
                     "Cleaned raw CSV files with Pandas before loading them."], "ai_written": True},
        {"name": "Library Tracker", "technologies": "SQL, Flask", "github_url": "", "demo_url": "",
         "bullets": ["Designed tables for books, members and loans."], "ai_written": True},
    ],
    "experience": [
        {"role": "Data Intern", "company": "Sample Analytics", "duration": "May 2026 - Jul 2026",
         "bullets": ["Prepared weekly Excel reports for the operations team."], "ai_written": True},
    ],
    "certifications": ["SQL Basics - Sample Academy (2025)"],
    "certification_details": [{"name": "SQL Basics", "issuer": "Sample Academy", "date": "2025", "url": ""}],
    "research": [],
    "removed_statements": [],
}
