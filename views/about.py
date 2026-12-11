"""
About page (Phase 7): what Resumeora is, why it exists and how it works.

All text here is fixed text written by us, so no user input is placed
in this HTML. The shared background effects run on this page too.
"""

import streamlit as st

from components.ui import page_header

FEATURES = [
    ("📝", "Profile editor", "Seven tabs with a live preview, a strength score, resume import, a sample "
                            "profile and saved profiles."),
    ("✨", "AI writing with Gemini", "Google Gemini polishes your summary and bullet points in a "
                                    "Professional or Impressive style."),
    ("🛡️", "Facts protected", "Names, dates, scores, companies and links are copied by code. A fact "
                             "checker catches invented numbers, tools and achievements."),
    ("🎨", "Five real templates", "Classic ATS, Modern Professional, Minimal Elegant, Creative Professional "
                                 "and Executive Timeline, in seven colour themes, with one-page fit."),
    ("📥", "PDF, Word and TXT", "Download your resume, letters and reports, with clickable links."),
    ("✉️", "Cover letters", "Drafted by AI for a specific job, or written by you; always fact-checked and editable."),
    ("🧭", "AI career coach", "Skill-gap roadmap, ATS and HR review panel, interview practice with STAR "
                             "feedback, and LinkedIn and email messages."),
    ("⚡", "Instant tools", "Job tracker, calendar with .ics export, bullet checker, job match, version history "
                          "and a portfolio website. They work without AI."),
]

PRINCIPLES = [
    "Your facts are yours. The AI only improves wording and never adds achievements, numbers or skills.",
    "You stay in control. You review every line in the preview before you download.",
    "Honest limits. The fact checker is a safety net, not a guarantee, and the app says so.",
    "Private by design. Your details stay in your browser session; Download My Data saves them to your "
    "own computer. Your API key is never shown, saved in files or exported.",
]

TECH = ["Python", "Streamlit", "Google Gemini", "Pydantic", "ReportLab", "python-docx", "pypdf", "python-dotenv",
        "HTML and CSS"]


def render() -> None:
    """Draw the About page."""
    page_header(
        "About",
        "Resumeora,",
        "An AI-powered resume and cover letter studio for students and early-career job seekers.",
        highlight="your story told well",
    )
    st.markdown(
        '<div class="rz-about-hero"><div>'
        "<h2>Why Resumeora exists</h2>"
        "<p>Many students have real projects, internships and skills but struggle to describe them "
        "well. Resumeora helps you tell that story clearly, without inventing anything.</p>"
        "<p>You enter your details once. Gemini improves the wording, our code keeps every fact "
        "exactly as you wrote it, and you choose how the result looks.</p></div>"
        '<div class="rz-about-stats">'
        '<div class="rz-stat"><strong>16</strong><span>pages and tools</span></div>'
        '<div class="rz-stat"><strong>2</strong><span>writing styles</span></div>'
        '<div class="rz-stat"><strong>5</strong><span>real templates</span></div>'
        '<div class="rz-stat"><strong>3</strong><span>download formats</span></div>'
        "</div></div>",
        unsafe_allow_html=True,
    )
    cards = "".join(f'<div class="rz-glass"><div class="rz-icon">{icon}</div><h3>{title}</h3><p>{text}</p></div>'
                    for icon, title, text in FEATURES)
    st.markdown('<div class="rz-eyebrow">What it does</div>'
                f'<div class="rz-about-grid">{cards}</div>', unsafe_allow_html=True)
    principles = "".join(f"<li>{p}</li>" for p in PRINCIPLES)
    tech = "".join(f'<span class="rz-chip">{t}</span>' for t in TECH)
    st.markdown(
        '<div class="rz-about-cols">'
        f'<div class="rz-glass"><div class="rz-icon">🤝</div><h3>Our principles</h3>'
        f'<ul class="rz-about-list">{principles}</ul></div>'
        '<div class="rz-glass"><div class="rz-icon">🧭</div><h3>How it works</h3>'
        '<ol class="rz-about-list"><li>Fill in Build Resume, or upload a file you saved earlier.</li>'
        "<li>Pick a writing style and let Gemini polish the wording.</li>"
        "<li>Choose a template and colour theme and review the preview.</li>"
        "<li>Download PDF, Word or TXT. Then use the coach and tools for the rest of your job search.</li></ol>"
        f'<h3 style="margin-top:14px">Built with</h3><div class="rz-tech">{tech}</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="rz-about-foot">Resumeora was built as part of a Generative AI internship at '
        "Wyntrix Innovations OPC Private Limited. Your Experience. Your Story. Your Next Opportunity.</div>",
        unsafe_allow_html=True,
    )
