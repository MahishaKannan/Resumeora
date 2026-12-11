# Resumeora ✨

**Your Experience. Your Story. Your Next Opportunity.**

Resumeora is an AI-powered career platform for students and early-career job seekers. It builds resumes and cover letters, reviews them like an ATS and a hiring panel, coaches interviews, writes career messages and keeps track of job applications. It was built during a Generative AI internship at Wyntrix Innovations OPC Private Limited.

The main rule: **AI may improve the wording, but it never invents facts.** Names, dates, grades, links, numbers, tools and achievements always come from the user's own details. Every AI answer is checked in code before it is shown.

---

## Contents

1. [Features](#features)
2. [Installation](#installation)
3. [Gemini API key setup (.env)](#gemini-api-key-setup-env)
4. [Starting the app](#starting-the-app)
5. [Running the tests](#running-the-tests)
6. [Project structure](#project-structure)
7. [Security and privacy](#security-and-privacy)
8. [Troubleshooting](#troubleshooting)
9. [More documents](#more-documents)

---

## Features

The sidebar has 16 pages in 5 groups.

| Group | Page | What it does | Uses AI? |
|---|---|---|---|
| Start | Home | Landing page with hero, steps and feature cards | No |
| Start | Dashboard | Progress tracker, profile strength, section completion, quick access, recent activity | No |
| Create | Build Resume | 7-tab profile editor with live preview, strength meter, sample profile, saved profiles, resume import (PDF/DOCX/TXT), validation; AI resume with job targeting, keyword notes, missing-information notes, editable output, bullet improver, Professional and Impressive styles | Yes (optional) |
| Create | Templates | 5 different layouts × 7 colour themes, live preview, one-page fit | No |
| Create | Cover Letter | AI draft (tone, length, highlights) or your own words; letterhead preview; PDF, Word, TXT | Yes (optional) |
| AI coach | Skills | Your current skills (separated), job skills you have / are missing, AI suggestions, learning roadmap, PDF/Word/TXT report | Yes |
| AI coach | ATS Review | 15 rule-based ATS checks, keyword score with colour highlighting, 3-person AI hiring panel, report downloads. All scores are labelled estimates | Partly |
| AI coach | Interview Coach | Tailored questions, STAR scoring, fact-checked improved answers, instant rule-based STAR check, report | Yes |
| AI coach | Career Messages | LinkedIn headlines and About section, 5 email types, tone choice, editable, copy button, TXT download | Yes |
| Instant tools | Job Tracker | Board (Wishlist → Applied → Interview → Offer → Rejected), follow-up reminders, CSV export, "Target This Job" | No |
| Instant tools | Calendar | Month view, upcoming 14 days, tracker dates appear automatically, .ics export with reminders | No |
| Instant tools | Resume Checker | Grades every bullet A–F (clarity + impact), weak phrases, action verb bank, report | No |
| Instant tools | Job Match | Required vs nice-to-have skills, estimated match %, recommendations, report | No |
| Instant tools | Version History | Save, restore and compare versions (side-by-side differences) | No |
| Instant tools | Portfolio | One-page responsive website from your details, 4 themes, GitHub Pages-ready ZIP | No |
| More | About | What Resumeora is and how it works | No |

**Downloads:** the resume, cover letter and every report can be downloaded as PDF, Word (.docx) and TXT. PDF and Word use the same template, theme and size.

**Download / Upload My Data:** one `.json` file saves the profile and everything else (theme, saved profiles, job tracker, calendar, versions, cover letter, target job). Older files still load.

**Without a Gemini key** every non-AI feature still works, and Build Resume offers a draft resume made only from your own words (with PDF/Word/TXT downloads).

---

## Installation

You need **Python 3.12 or newer** (developed on 3.14) and an internet connection for the first install.

```bash
# 1. Open a terminal in the resumeora folder
cd resumeora

# 2. Create a virtual environment (skip if you already have one - keep your existing venv)
python -m venv venv

# 3. Turn it on
#    Windows (PowerShell):  venv\Scripts\Activate.ps1
#    Windows (cmd):         venv\Scripts\activate.bat
#    macOS / Linux:         source venv/bin/activate

# 4. Install the libraries
pip install -r requirements.txt
```

### Dependencies (requirements.txt)

| Library | Why |
|---|---|
| streamlit 1.68.0 | The web app |
| google-genai 3.8.0 | Official Google Gemini library (brings Pydantic for answer validation) |
| python-dotenv 1.2.4 | Reads the API key from `.env` |
| reportlab 5.1.3 | PDF files |
| python-docx 1.2.0 | Word files |
| pypdf 7.3.1 | Reads uploaded PDF resumes (and lets tests read PDFs back) |
| pytest 9.2.0 | Tests |

---

## Gemini API key setup (.env)

1. Go to <https://aistudio.google.com>, sign in and choose **Get API key → Create API key**.
2. In the `resumeora` folder, copy the example file:
   - Windows: `copy .env.example .env`
   - macOS / Linux: `cp .env.example .env`
3. Open `.env` and replace the placeholder:
   ```
   GEMINI_API_KEY=your-real-key
   ```
4. Save and restart the app.

`.env` is listed in `.gitignore`, so Git never uploads it. `.env.example` contains placeholders only.

### Optional settings (in .env)

| Setting | Default | Meaning |
|---|---|---|
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | First model to try |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.6-flash,gemini-3.1-flash-lite,gemini-2.5-flash` | Models to switch to when the first is unavailable or out of quota |
| `AI_SESSION_LIMIT` | `40` | Maximum AI requests per visit |

### Moving from the old secrets.toml

Earlier versions read the key from `.streamlit/secrets.toml`. That still works, so nothing breaks, but `.env` is now the recommended place:

1. Copy the key from `.streamlit/secrets.toml` into `.env` (step 3 above).
2. Restart the app and check that AI features work.
3. Then you may delete the key line from `secrets.toml`.

If both exist, `.env` (or a real environment variable) wins. Both files are in `.gitignore`. The key is never shown in the app, logs, downloads or reports.

### How the app talks to Gemini (reliability)

- 15-second timeout per request, up to 3 attempts with short waits for temporary problems.
- Automatic switch to the next model when a model is missing or out of quota.
- Identical requests in one visit are answered from a cache (no extra quota).
- Per-visit request limit (default 40), shown under each AI button.
- Every answer must match a strict schema (Pydantic); invalid answers are never shown.
- Friendly messages for a wrong key, quota, timeout, no internet or busy servers.
- Fact checker removes sentences with invented numbers, tools, awards or skills.

---

## Starting the app

```bash
# with the virtual environment turned on
streamlit run app.py
```

The app opens at <http://localhost:8501>. Stop it with **Ctrl + C**.

Tip: to try everything quickly, open **Build Resume → My data file → 🧪 Load sample profile** (a fictional person, Riya Sharma), then click **💾 Save My Details**.

---

## Running the tests

```bash
pytest            # all tests
pytest -q         # short output
pytest tests/test_ai_features.py   # one file
```

All tests use a **fake Gemini**: no internet and no API key are needed, and no real quota is used. See `docs/TEST_PLAN.md` and `docs/TEST_EXECUTION_REPORT.md`.

---

## Project structure

```
resumeora/
├── app.py                  # Starting point: page setup, CSS, sidebar, page selection
├── requirements.txt        # Libraries
├── .env.example            # Placeholder settings (copy to .env)
├── .gitignore              # Never upload .env, secrets.toml, venv
├── README.md
├── docs/                   # Test plan, reports, troubleshooting, GitHub Pages guide
├── .streamlit/
│   ├── config.toml         # Theme colour
│   └── secrets.toml.example  # Old key format (still supported)
├── assets/
│   ├── css/                # tokens, base, components, effects, home, builder, templates, pages, tools, responsive
│   ├── js/                 # effects.js (pointer glow), home.js (scroll reveal)
│   └── images/hero_illustration.svg
├── components/             # Reusable UI pieces
│   ├── sidebar.py          # Grouped 16-page menu
│   ├── ui.py               # Page header, buttons, score ring, tiles, "AI unavailable" note
│   ├── resume_form.py      # Form sections
│   ├── profile_tools.py    # My data file, Import a resume, Saved profiles
│   ├── resume_preview.py   # Resume HTML in each template and theme
│   ├── design_picker.py    # Template, theme and one-page pickers
│   ├── download_panel.py   # Resume PDF / Word / TXT buttons
│   ├── report_downloads.py # Report PDF / Word / TXT buttons
│   └── effects.py, profile_links.py, cards.py
├── services/               # Logic (no Streamlit pages)
│   ├── ai_service.py       # The only file that talks to Gemini (key, retries, models, cache, limits)
│   ├── ai_tasks.py         # Shared "never invent" rules and fact-check helpers
│   ├── prompts.py, resume_schema.py, resume_generator.py, fact_checker.py
│   ├── bullet_improver.py, cover_letter_ai.py, skills_ai.py, ats_review.py
│   ├── interview_coach.py, career_messages.py, resume_import.py
│   ├── keywords.py, job_match.py, resume_checker.py, profile_strength.py
│   ├── job_tracker.py, calendar_service.py, versions.py, portfolio.py, activity.py
│   ├── resume_templates.py # 5 template designs + 7 colour themes
│   └── pdf_export.py, docx_export.py, report_export.py, export_files.py, cover_letter.py
├── utils/                  # Data model, validation, saving, sample profile
│   ├── profile_model.py, validators.py, session.py, app_state.py
│   ├── data_io.py          # Download / Upload My Data (format 3)
│   ├── sample_profile.py   # Fictional sample person
│   └── resume_view.py, skills.py
├── views/                  # One file per page (16 pages)
└── tests/                  # Automated tests (fake Gemini)
```

---

## Security and privacy

- The API key is read only from `.env` / environment variables (or the older `secrets.toml`). It is never hardcoded, displayed, logged or written into downloads.
- `.env`, `.env.*` (except `.env.example`), `.streamlit/secrets.toml` and virtual environments are in `.gitignore`.
- Gemini receives only what a task needs. **Email, phone and links are never sent to Gemini.**
- Uploaded files are checked: size limits (data file 1 MB, resume 2 MB), real file type (magic bytes), PDF page limit and no encrypted PDFs, Word archive size check, UTF-8 text only. Script links (`javascript:`, `data:` …) are removed or rejected; only `https://` links are accepted.
- CSV exports are protected against spreadsheet formula injection.
- Logs contain only error types, never resume text or personal details.
- Data lives only in the browser session. Nothing is stored on a server. Download My Data is the way to keep it.

---

## Troubleshooting

See `docs/TROUBLESHOOTING.md`. The most common ones:

| Problem | Fix |
|---|---|
| "No Gemini API key found" / "AI writing needs a Gemini API key" | Create `.env` from `.env.example`, add `GEMINI_API_KEY`, restart |
| "Gemini rejected the request. Check that your API key is correct" | Copy the key again from Google AI Studio; no quotes or spaces |
| "Gemini's usage limit was reached" | Wait a minute (or until tomorrow for a daily limit); the app tries the fallback models first |
| `ModuleNotFoundError` | Turn on the venv and run `pip install -r requirements.txt` |
| Changes not showing | Stop with Ctrl + C and run `streamlit run app.py` again |

---

## More documents

| File | Contents |
|---|---|
| `docs/FEATURES.md` | How to use every page |
| `docs/TEST_PLAN.md` | What is tested and how |
| `docs/TEST_EXECUTION_REPORT.md` | Latest test results (automated and manual, separated) |
| `docs/TROUBLESHOOTING.md` | Problems and fixes |
| `docs/GITHUB_PAGES.md` | Publishing the portfolio website for free |
| `docs/CLIENT_REPORT_1.md` | Client Report 1, including requirement-by-requirement status |
