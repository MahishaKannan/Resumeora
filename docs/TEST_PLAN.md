# Resumeora test plan

## Goals
1. Every feature in the client specification works and keeps working.
2. AI never invents facts: names, dates, grades, links, numbers, tools, awards and skills come only from the user.
3. The app stays usable without Gemini, and Gemini failures produce friendly messages.
4. Imported files, links and downloads are safe; the API key never leaks.

## Test levels
| Level | Tool | What it covers | Needs key / internet? |
|---|---|---|---|
| Unit tests | pytest | Services and utilities (generator, fact checker, templates, exports, tools, data file, import) | No |
| AI tests | pytest + **fake Gemini** | Every AI feature with controlled answers, including dishonest ones with invented claims | No |
| App tests | Streamlit AppTest | Whole app without a browser: all 16 pages open, navigation, forms, saving, tracker, versions, job match, no-key behaviour | No |
| Manual browser QA | Playwright (Chromium) + fake Gemini server | Real browser clicks and screenshots of every page and flow; JavaScript errors recorded | No |
| Real Gemini check | Manual, with the user's own key | One real request per AI feature | Yes (done by the user) |

The fake Gemini answers by response schema (for example `SkillAdvice`, `PanelReview`), so tests run offline, quickly and without using quota.

## Test files
| File | Area |
|---|---|
| `test_ai_service.py` | Key loading (.env first, then secrets.toml), retries, model switching, quota, timeout, cache, per-visit limit, key redaction, schema validation, `.env.example` and `.gitignore` rules |
| `test_ai_features.py` | Skills advice, ATS/HR panel, interview questions and STAR feedback, career messages, AI cover letter, bullet improver, AI resume import, job-targeted resume, draft resume; invented claims removed; contact details never sent |
| `test_resume_generator.py`, `test_resume_styles.py`, `test_prompts.py`, `test_fact_checker.py` | AI resume: facts copied by code, Professional / Impressive, entry-level fact checks, fallback to user text, prompt rules |
| `test_templates.py`, `test_exports.py`, `test_design_and_reports.py` | 5 templates, 7 themes, preview HTML, PDF / Word / TXT for resume and reports, clickable links, one-page fit, PDF and Word consistency |
| `test_instant_tools.py` | Keywords and highlighting, job match, resume checker, profile strength, job tracker and CSV safety, calendar and .ics format, versions and compare, portfolio site and ZIP, resume import (rules and file safety) |
| `test_data_io.py`, `test_data_file_v3.py`, `test_profile_model.py` | Download / Upload My Data formats 1–3, extras round trip, unsafe links and invalid entries rejected, old data upgraded |
| `test_validators.py`, `test_form_flow.py` | Validation messages, https-only links, 7-tab editor flow, saving and loading |
| `test_app_pages.py`, `test_pages.py`, `test_home.py`, `test_effects.py`, `test_new_pages_flow.py` | Navigation, all pages, Home, About, Cover Letter, background effects, end-to-end flows on new pages without a key |

## Manual browser checklist (each run)
- Home, Dashboard and every sidebar page open with no JavaScript errors.
- Build Resume: load sample, save, import, saved profiles, target job, generate (fake Gemini), edit, bullet improver, downloads.
- Templates: all 5 designs, a theme change, one-page fit, downloads.
- Cover Letter: AI draft, edit, PDF / Word / TXT.
- Skills, ATS Review, Interview Coach, Career Messages with the fake Gemini, including fact-check removals.
- Job Tracker, Calendar, Resume Checker, Job Match, Version History, Portfolio.
- Phone width (390 px) for the main pages.

## Not covered by automated tests (stated honestly)
- Real Gemini answers (needs the user's key and quota).
- Opening the Word files in Microsoft Word (Word files are read back with python-docx and rendered with LibreOffice for a visual check).
- Real phones and tablets (browser width emulation only).

## Rules
- Fictional sample data only (Riya Sharma, example.com, Sample Corp).
- Fake test key only (`FAKE-TEST-KEY-NOT-REAL`); no real key in code, logs, screenshots, reports or ZIP.
- Automated and manual results are reported separately.
- Tests must give the same result whether or not the computer has a real key in `.env` or `.streamlit/secrets.toml`. "No key" app tests hide both locations during the test; they never read out, change or send the real key.
- No test is skipped or weakened to get a pass; changed tests are listed with the reason in the test execution report.
