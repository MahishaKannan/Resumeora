"""
Portfolio website generator (instant, no AI).

Builds a small, responsive, static website from the saved profile:
index.html + style.css + README.md + .nojekyll, downloadable as a ZIP
that is ready for GitHub Pages (see the deployment steps in README.md).

Safety: every piece of text is HTML-escaped and only https:// links that
pass the app's link check are used. No JavaScript, trackers or external
files are included, so the site works offline and loads fast.
"""

import io
import zipfile
from html import escape

from utils.profile_model import upgrade_profile
from utils.resume_view import safe_link
from utils.validators import is_valid_email

THEMES = {
    "Midnight Violet": {"bg": "#0B0616", "panel": "#160D2B", "text": "#F5F0FF", "muted": "#B8AED0",
                        "accent": "#A78BFA", "accent2": "#F0ABFC"},
    "Ocean": {"bg": "#04141F", "panel": "#0A2333", "text": "#EAF6FF", "muted": "#9CC3D9",
              "accent": "#38BDF8", "accent2": "#5EEAD4"},
    "Forest": {"bg": "#06140D", "panel": "#0E241A", "text": "#ECFDF5", "muted": "#A7D7BE",
               "accent": "#34D399", "accent2": "#FDE68A"},
    "Clean Light": {"bg": "#F8FAFC", "panel": "#FFFFFF", "text": "#0F172A", "muted": "#475569",
                    "accent": "#4F46E5", "accent2": "#DB2777"},
}
SECTIONS = ["About", "Skills", "Projects", "Experience", "Education", "Certifications", "Research", "Contact"]


def _e(text) -> str:
    return escape(str(text or ""), quote=True)


def _link(url: str, text: str) -> str:
    href = safe_link(url)
    return f'<a href="{_e(href)}" target="_blank" rel="noopener noreferrer">{_e(text)}</a>' if href else ""


def build_html(profile: dict, sections: list[str] | None = None) -> str:
    p, _ = upgrade_profile(profile)
    sections = [s for s in (sections or SECTIONS) if s in SECTIONS]
    me, career = p["personal"], p["career"]
    nav = "".join(f'<a href="#{s.lower()}">{s}</a>' for s in sections)
    out = [f'<header class="hero"><nav>{nav}</nav><h1>{_e(me["name"])}</h1>'
           f'<p class="role">{_e(career["target_role"])}</p>']
    if me["headline"]:
        out.append(f'<p class="headline">{_e(me["headline"])}</p>')
    links = [_link(me[k], label) for k, label in (("github", "GitHub"), ("linkedin", "LinkedIn"),
                                                   ("leetcode", "LeetCode"), ("portfolio", "Website"))]
    out.append(f'<p class="links">{" ".join(x for x in links if x)}</p></header><main>')

    def section(name, body):
        if name in sections and body:
            out.append(f'<section id="{name.lower()}"><h2>{name}</h2>{body}</section>')

    section("About", f"<p>{_e(career['objective'])}</p>" if career["objective"] else "")
    skills = "".join(f"<li>{_e(s)}</li>" for s in p["skills"]["technical"] + p["skills"]["soft"])
    section("Skills", f'<ul class="chips">{skills}</ul>' if skills else "")
    cards = []
    for project in p["projects"]:
        links = " ".join(x for x in (_link(project["github_url"], "Code"), _link(project["demo_url"], "Live demo")) if x)
        cards.append(f'<article class="card"><h3>{_e(project["name"])}</h3>'
                     f'<p class="tech">{_e(project["technologies"])}</p><p>{_e(project["description"])}</p>'
                     f'<p class="card-links">{links}</p></article>')
    section("Projects", f'<div class="grid">{"".join(cards)}</div>' if cards else "")
    jobs = "".join(f'<article class="item"><h3>{_e(j["role"])} · {_e(j["company"])}</h3>'
                   f'<p class="when">{_e(j["duration"])}</p><p>{_e(j["description"])}</p></article>'
                   for j in p["experience"])
    section("Experience", jobs)
    edu = p["education"]
    if edu["degree"]:
        cgpa = f" · CGPA {_e(edu['cgpa'])}" if edu["cgpa"] else ""
        section("Education", f'<article class="item"><h3>{_e(edu["degree"])}</h3>'
                             f'<p class="when">{_e(edu["college"])} · {_e(edu["graduation_year"])}{cgpa}</p></article>')
    certs = "".join(f'<li>{_e(c["name"])}{" · " + _e(c["issuer"]) if c["issuer"] else ""}'
                    f'{" · " + _e(c["date"]) if c["date"] else ""} {_link(c["url"], "View")}</li>'
                    for c in p["certifications"])
    section("Certifications", f"<ul>{certs}</ul>" if certs else "")
    papers = "".join(f'<li><strong>{_e(r["title"])}</strong> {_e(r["venue"])} {_e(r["year"])} '
                     f'{_link(r["url"], "Read")}<br>{_e(r["summary"])}</li>' for r in p["research"])
    section("Research", f"<ul>{papers}</ul>" if papers else "")
    contact = []
    if is_valid_email(me["email"]):
        contact.append(f'<a href="mailto:{_e(me["email"])}">{_e(me["email"])}</a>')
    if me["location"]:
        contact.append(_e(me["location"]))
    section("Contact", f'<p>{" · ".join(contact)}</p>' if contact else "")
    out.append(f'</main><footer>© {_e(me["name"])} · Built with Resumeora</footer>')
    title = f'{_e(me["name"])} - {_e(career["target_role"])}'
    description = _e((career["objective"] or me["headline"] or career["target_role"])[:160])
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{title}</title>\n<meta name=\"description\" content=\"{description}\">\n"
            "<link rel=\"stylesheet\" href=\"style.css\">\n</head>\n<body>\n" + "\n".join(out) + "\n</body>\n</html>\n")


def build_css(theme: str = "Midnight Violet") -> str:
    t = THEMES.get(theme, THEMES["Midnight Violet"])
    return f""":root {{ --bg: {t['bg']}; --panel: {t['panel']}; --text: {t['text']}; --muted: {t['muted']};
  --accent: {t['accent']}; --accent2: {t['accent2']}; }}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background: var(--bg);
  color: var(--text); line-height: 1.6; }}
a {{ color: var(--accent); }}
.hero {{ padding: 32px 6vw 56px; background: linear-gradient(135deg, var(--panel), var(--bg)); }}
nav {{ display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 48px; }}
nav a {{ color: var(--muted); text-decoration: none; font-size: .95rem; }}
nav a:hover, nav a:focus-visible {{ color: var(--accent); }}
h1 {{ font-size: clamp(2.2rem, 6vw, 4rem); margin: 0; line-height: 1.1;
  background: linear-gradient(90deg, var(--accent), var(--accent2)); -webkit-background-clip: text;
  background-clip: text; color: transparent; }}
.role {{ font-size: 1.3rem; margin: 8px 0 0; }}
.headline, .when, .tech {{ color: var(--muted); }}
.links a {{ display: inline-block; margin: 12px 12px 0 0; padding: 8px 16px; border: 1px solid var(--accent);
  border-radius: 999px; text-decoration: none; }}
main {{ padding: 0 6vw 48px; max-width: 1100px; }}
section {{ padding-top: 48px; }}
h2 {{ font-size: 1.6rem; border-bottom: 2px solid var(--accent); display: inline-block; padding-bottom: 4px; }}
.chips {{ list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }}
.chips li {{ background: var(--panel); border: 1px solid var(--muted); border-radius: 999px; padding: 4px 14px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 18px; }}
.card, .item {{ background: var(--panel); border-radius: 14px; padding: 18px 20px; margin-bottom: 14px;
  border: 1px solid rgba(127, 127, 127, .25); }}
.card h3, .item h3 {{ margin: 0 0 4px; }}
footer {{ text-align: center; color: var(--muted); padding: 32px; font-size: .9rem; }}
@media (max-width: 600px) {{ .hero {{ padding-bottom: 36px; }} nav {{ gap: 10px; margin-bottom: 28px; }} }}
@media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
"""


def build_readme(profile: dict) -> str:
    name = upgrade_profile(profile)[0]["personal"]["name"] or "My"
    return f"""# {name} - Portfolio website

Made with Resumeora. Plain HTML and CSS: no build step, no JavaScript.

## Files
- `index.html` - the page
- `style.css` - the design
- `.nojekyll` - tells GitHub Pages to serve the files as they are

## Publish free on GitHub Pages
1. Sign in to GitHub and create a new **public** repository, for example `portfolio`
   (or `your-username.github.io` to get the shorter address).
2. Click **Add file > Upload files**, drag in `index.html`, `style.css`, `README.md` and `.nojekyll`,
   then click **Commit changes**. (Tip: `.nojekyll` is hidden on some computers. Show hidden files to see it.)
3. Open **Settings > Pages**. Under **Build and deployment**, choose **Deploy from a branch**,
   pick the `main` branch and the `/ (root)` folder, then **Save**.
4. Wait a minute and refresh. Your site address appears at the top of the Pages settings,
   usually `https://your-username.github.io/portfolio/`.

## Update it later
Change your details in Resumeora, download the website again and upload the new files to the same
repository (they replace the old ones).

## Check before publishing
This site is public. Review every line, and remove anything (like your phone number) that you don't
want everyone to see. Resumeora never adds your phone number to the website.
"""


def build_zip(profile: dict, theme: str = "Midnight Violet", sections: list[str] | None = None) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("portfolio/index.html", build_html(profile, sections))
        archive.writestr("portfolio/style.css", build_css(theme))
        archive.writestr("portfolio/README.md", build_readme(profile))
        archive.writestr("portfolio/.nojekyll", "")
    return buffer.getvalue()


def preview_html(profile: dict, theme: str, sections: list[str] | None = None) -> str:
    """One self-contained page (CSS inlined) for the in-app preview."""
    return build_html(profile, sections).replace('<link rel="stylesheet" href="style.css">',
                                                 f"<style>{build_css(theme)}</style>")
