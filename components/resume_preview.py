"""
Shows the resume in the chosen template and colour theme.

Five real layouts: Classic ATS, Modern Professional, Minimal Elegant,
Creative Professional and Executive Timeline, in seven colour themes. They all read the same checked structure
from utils/resume_view.py, so every template shows the same facts and
the same safe links. The look comes from assets/css/templates.css.

Safety: every piece of text is escaped, so user input or AI output can
never break the page. Links were checked by build_view() and open in a
new tab with rel="noopener noreferrer".

Headings are <div role="heading"> instead of <h1>-<h3>, because
Streamlit adds its own "link to heading" anchors to real headings.
"""

from html import escape

import streamlit as st

from services.resume_templates import TEMPLATES, css_variables, get_template_spec
from utils.profile_model import DEFAULT_TEMPLATE, DEFAULT_THEME
from utils.resume_view import build_view


def _a(href: str, text: str) -> str:
    """A safe link that opens in a new tab. `href` was already checked by build_view()."""
    return (f'<a href="{escape(href, quote=True)}" target="_blank" '
            f'rel="noopener noreferrer">{escape(text)}</a>')


def _h(level: int, cls: str, text: str) -> str:
    return f'<div class="{cls}" role="heading" aria-level="{level}">{text}</div>'


def _bullets(bullets: list[str]) -> str:
    items = "".join(f"<li>{escape(b)}</li>" for b in bullets)
    return f"<ul>{items}</ul>" if items else ""


def _contact_items(view: dict) -> list[str]:
    return [_a(c["href"], c["text"]) if c["href"] else escape(c["text"]) for c in view["contacts"]]


# ---------- Section bodies (shared by every template) ----------

def _summary(view):
    return f'<p class="rv-summary">{escape(view["summary"])}</p>' if view["summary"] else ""


def _education(view):
    meta = f'<span class="rv-date">{escape(view["education_meta"])}</span>' if view["education_meta"] else ""
    return (f'<div class="rv-entry-head"><span class="rv-entry-title">{escape(view["degree"])}</span>{meta}</div>'
            f'<div class="rv-sub">{escape(view["college"])}</div>')


def _skills(view, chips=False):
    if chips:
        tags = "".join(f'<span class="rv-chip">{escape(s)}</span>' for s in view["technical_skills"])
        soft = "".join(f'<span class="rv-chip rv-chip-soft">{escape(s)}</span>' for s in view["soft_skills"])
        return f'<div class="rv-chips">{tags}{soft}</div>'
    html = f'<p><strong>Technical:</strong> {escape(", ".join(view["technical_skills"]))}</p>'
    if view["soft_skills"]:
        html += f'<p><strong>Soft skills:</strong> {escape(", ".join(view["soft_skills"]))}</p>'
    return html


def _projects(view):
    html = []
    for project in view["projects"]:
        links = " · ".join(_a(link["href"], link["label"]) for link in project["links"])
        links_html = f'<span class="rv-links">{links}</span>' if links else ""
        html.append(f'<div class="rv-entry"><div class="rv-entry-head">'
                    f'<span class="rv-entry-title">{escape(project["name"])}</span>{links_html}</div>')
        if project["technologies"]:
            html.append(f'<div class="rv-sub">{escape(project["technologies"])}</div>')
        html.append(_bullets(project["bullets"]) + "</div>")
    return "".join(html)


def _experience(view):
    html = []
    for job in view["experience"]:
        date = f'<span class="rv-date">{escape(job["duration"])}</span>' if job["duration"] else ""
        html.append(f'<div class="rv-entry"><div class="rv-entry-head"><span class="rv-entry-title">'
                    f'{escape(job["role"])}</span>{date}</div>'
                    f'<div class="rv-sub">{escape(job["company"])}</div>{_bullets(job["bullets"])}</div>')
    return "".join(html)


def _certificates(view):
    items = []
    for cert in view["certificates"]:
        meta = f' <span class="rv-muted">· {escape(cert["meta"])}</span>' if cert["meta"] else ""
        link = f' · {_a(cert["href"], "View certificate")}' if cert["href"] else ""
        items.append(f"<li><strong>{escape(cert['name'])}</strong>{meta}{link}</li>")
    return f'<ul class="rv-plain">{"".join(items)}</ul>'


def _research(view):
    html = []
    for paper in view["research"]:
        meta = f'<span class="rv-date">{escape(paper["meta"])}</span>' if paper["meta"] else ""
        html.append(f'<div class="rv-entry"><div class="rv-entry-head"><span class="rv-entry-title">'
                    f'{escape(paper["title"])}</span>{meta}</div>')
        if paper["summary"]:
            html.append(f'<p class="rv-paper">{escape(paper["summary"])}</p>')
        if paper["href"]:
            html.append(f'<div class="rv-links">{_a(paper["href"], "Read paper")}</div>')
        html.append("</div>")
    return "".join(html)


def _sections(view, chips=False, skip=()):
    """(title, body) pairs in resume order, leaving out empty sections."""
    sections = [
        ("Professional Summary", _summary(view)),
        ("Education", _education(view)),
        ("Skills", _skills(view, chips)),
        ("Projects", _projects(view) if view["projects"] else ""),
        ("Experience", _experience(view) if view["experience"] else ""),
        ("Certifications", _certificates(view) if view["certificates"] else ""),
        ("Research", _research(view) if view["research"] else ""),
    ]
    return [(t, b) for t, b in sections if b and t not in skip]


def _section_html(title, body):
    return f'<section class="rv-section">{_h(2, "rv-h2", escape(title))}<div class="rv-body">{body}</div></section>'


def _header(view, cls="rv-header"):
    headline = f'<div class="rv-headline">{escape(view["headline"])}</div>' if view["headline"] else ""
    contacts = '<span class="rv-sep"> · </span>'.join(_contact_items(view))
    return (f'<header class="{cls}">{_h(1, "rv-name", escape(view["name"]))}'
            f'<div class="rv-role">{escape(view["target_role"])}</div>{headline}'
            f'<div class="rv-contact">{contacts}</div></header>')


# ---------- The four layouts ----------

def _single_column(view, chips=False):
    return _header(view) + "".join(_section_html(t, b) for t, b in _sections(view, chips))


def _creative(view):
    contacts = "".join(f'<li>{item}</li>' for item in _contact_items(view))
    side = [f'<div class="rv-side">{_h(1, "rv-name", escape(view["name"]))}',
            f'<div class="rv-role">{escape(view["target_role"])}</div>']
    if view["headline"]:
        side.append(f'<div class="rv-headline">{escape(view["headline"])}</div>')
    side.append(f'{_h(2, "rv-h2", "Contact")}<ul class="rv-plain rv-contact-list">{contacts}</ul>')
    side.append(f'{_h(2, "rv-h2", "Skills")}{_skills(view, chips=True)}')
    if view["certificates"]:
        side.append(f'{_h(2, "rv-h2", "Certifications")}{_certificates(view)}')
    side.append("</div>")
    main = "".join(_section_html(t, b) for t, b in _sections(view, skip=("Skills", "Certifications")))
    return f'{"".join(side)}<div class="rv-main">{main}</div>'


def _timeline_item(when: str, body: str) -> str:
    return (f'<div class="rv-tl-item"><div class="rv-tl-when">{escape(when)}</div>'
            f'<div class="rv-tl-body">{body}</div></div>')


def _timeline(view):
    """Executive Timeline: split header, summary box, skills grid, dated timeline."""
    contacts = "".join(f"<li>{item}</li>" for item in _contact_items(view))
    headline = f'<div class="rv-headline">{escape(view["headline"])}</div>' if view["headline"] else ""
    html = [f'<header class="rv-tl-header"><div>{_h(1, "rv-name", escape(view["name"]))}'
            f'<div class="rv-role">{escape(view["target_role"])}</div>{headline}</div>'
            f'<ul class="rv-tl-contact">{contacts}</ul></header>']
    if view["summary"]:
        html.append(f'<div class="rv-summary-box">{_summary(view)}</div>')
    skills = "".join(f"<span>{escape(s)}</span>" for s in view["technical_skills"] + view["soft_skills"])
    html.append(_section_html("Skills", f'<div class="rv-skill-grid">{skills}</div>'))
    html.append(_section_html("Education", _timeline_item(
        view["education_meta"], f'<span class="rv-entry-title">{escape(view["degree"])}</span>'
        f'<div class="rv-sub">{escape(view["college"])}</div>')))
    if view["experience"]:
        items = [_timeline_item(job["duration"], f'<span class="rv-entry-title">{escape(job["role"])}</span>'
                                f'<div class="rv-sub">{escape(job["company"])}</div>{_bullets(job["bullets"])}')
                 for job in view["experience"]]
        html.append(_section_html("Experience", f'<div class="rv-tl">{"".join(items)}</div>'))
    if view["projects"]:
        items = []
        for project in view["projects"]:
            links = " · ".join(_a(link["href"], link["label"]) for link in project["links"])
            tech = f'<div class="rv-sub">{escape(project["technologies"])}</div>' if project["technologies"] else ""
            link_html = f'<div class="rv-links">{links}</div>' if links else ""
            items.append(_timeline_item("Project", f'<span class="rv-entry-title">{escape(project["name"])}</span>'
                                        f'{tech}{_bullets(project["bullets"])}{link_html}'))
        html.append(_section_html("Projects", f'<div class="rv-tl">{"".join(items)}</div>'))
    if view["research"]:
        items = []
        for paper in view["research"]:
            body = f'<span class="rv-entry-title">{escape(paper["title"])}</span>'
            if paper["summary"]:
                body += f'<p class="rv-paper">{escape(paper["summary"])}</p>'
            if paper["href"]:
                body += f'<div class="rv-links">{_a(paper["href"], "Read paper")}</div>'
            items.append(_timeline_item(paper["meta"] or "Research", body))
        html.append(_section_html("Research", f'<div class="rv-tl">{"".join(items)}</div>'))
    if view["certificates"]:
        html.append(_section_html("Certifications", _certificates(view)))
    return "".join(html)


def resume_html(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME,
                scale: float = 1.0) -> str:
    """Return the preview HTML for `resume` in `template` and colour `theme`.

    `scale` below 1 shrinks the page the same way the one-page PDF and Word
    files are shrunk (it comes from services.export_files.one_page_scale).
    """
    template = template if template in TEMPLATES else DEFAULT_TEMPLATE
    spec = get_template_spec(template, theme)
    view = build_view(resume)
    if spec["key"] == "creative":
        body = _creative(view)
    elif spec["key"] == "timeline":
        body = _timeline(view)
    else:
        body = _single_column(view, chips=spec["key"] == "modern")
    theme_badge = (f'<span class="rz-preview-template">{escape(spec["theme"])} theme</span>'
                   if spec["theme"] != DEFAULT_THEME else "")
    fit_badge = '<span class="rz-preview-template">Fitted to one page</span>' if scale < 1 else ""
    meta = (f'<div class="rz-preview-meta"><span class="resume-style-badge">{escape(view["style"])} style</span>'
            f'<span class="rz-preview-template">{escape(template)}'
            f" template</span>{theme_badge}{fit_badge}</div>")
    style = css_variables(spec)
    scale_attr = ""
    if scale < 1:
        style += f"; --rv-scale: {scale:.2f}"
        scale_attr = f' data-scale="{scale:.2f}"'
    return (f'<div class="rz-preview-wrap">{meta}'
            f'<div class="resume-preview rv rv-{spec["key"]}" style="{escape(style, quote=True)}"{scale_attr}>'
            f'{body}</div></div>')


def render_resume_preview(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME,
                          scale: float = 1.0) -> None:
    """Draw the resume preview in the chosen template and theme."""
    st.markdown(resume_html(resume, template, theme, scale), unsafe_allow_html=True)
