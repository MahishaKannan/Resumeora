# Test execution report: client upgrade

Date: 10 December 2026. All data is fictional (Riya Sharma, Arjun Mehta, Sample Corp, example.com). The only key used was the fake text `FAKE-TEST-KEY-NOT-REAL`; no real Gemini key was used or stored.

## Environment
| Item | Version |
|---|---|
| Python (test machine) | 3.13.18 (the app targets 3.14; nothing version-specific is used) |
| Streamlit | 1.68.0 |
| ReportLab / python-docx / pypdf | 5.1.3 / 1.2.0 / 7.3.1 |
| pytest | 9.2.0 |
| Browser for manual QA | Chrome for Testing 158 driven by Playwright 1.65 |
| Word rendering check | LibreOffice 24.2 (Microsoft Word not available) |

---

## Part A: Automated tests (pytest)

**Result: 319 passed, 0 failed, 0 skipped, 0 warnings** (`pytest -v`, about 11 seconds). Target was 289. Full log: `test_evidence/upgrade/automated_test_results.txt`.

| Test file | Tests | Status vs. before the upgrade | Area |
|---|---|---|---|
| `tests/test_ai_features.py` | 22 | New | All AI coach features with fake Gemini; invented claims removed; no contact details sent |
| `tests/test_ai_service.py` | 32 | Rewritten (3 old tests kept) | .env and secrets.toml loading, retries, model switching, quota, timeout, cache, limit, key redaction, .gitignore |
| `tests/test_app_pages.py` | 3 | Updated | 16 pages with icons, every page opens, Home buttons navigate |
| `tests/test_data_file_v3.py` | 9 | New | Data file format 3 extras: round trip, unsafe or invalid items skipped |
| `tests/test_data_io.py` | 20 | Unchanged | Download / Upload My Data formats 1 and 2 |
| `tests/test_design_and_reports.py` | 31 | New | Themes, timeline template, one-page fit, TXT, report PDF / Word / TXT |
| `tests/test_effects.py` | 7 | Unchanged | Background effects |
| `tests/test_exports.py` | 27 | Updated | Resume PDF / Word files, fonts, links, every template |
| `tests/test_fact_checker.py` | 7 | Unchanged | Fact checker rules |
| `tests/test_form_flow.py` | 8 | Updated | Editor flow with 7 tabs, saving, error tab names |
| `tests/test_home.py` | 8 | Unchanged | Home page |
| `tests/test_instant_tools.py` | 45 | New | Keywords, job match, checker, strength, tracker + CSV safety, calendar + .ics, versions, portfolio, resume import safety |
| `tests/test_new_pages_flow.py` | 7 | New | AppTest end-to-end: sample profile, dashboard, tracker, versions, job match, no-key behaviour |
| `tests/test_pages.py` | 10 | Updated | Cover Letter, Templates and About pages |
| `tests/test_profile_model.py` | 11 | Unchanged | Profile model and upgrades |
| `tests/test_prompts.py` | 3 | Unchanged | Prompt rules |
| `tests/test_resume_generator.py` | 11 | Unchanged | AI resume facts copied by code |
| `tests/test_resume_styles.py` | 21 | Unchanged | Professional / Impressive styles |
| `tests/test_templates.py` | 23 | Updated | 5 templates, preview HTML, Templates page |
| `tests/test_validators.py` | 14 | Updated | Validation and tab names |
| **Total** | **319** | 175 before the upgrade, 144 new | |

### How AI is tested
A fake Gemini function returns answers chosen by each test. Several are deliberately dishonest ("increased sales by 40%", "won a national award", "500 users", "Harvard University", skills the user never listed). The tests prove those sentences or values are removed before anything is shown, and that email, phone and links are never sent to Gemini.

### Existing tests changed because the client asked for different behaviour
No test was deleted to get a pass. These old tests checked rules that the client specification replaced, so they now check the new rule:

| Old test | Old rule | New test | New rule |
|---|---|---|---|
| `test_sidebar_lists_exactly_five_pages` | 5 pages | `test_sidebar_lists_all_sixteen_pages_with_icons` | 16 pages in 5 groups |
| `test_still_exactly_five_pages_with_no_extra_section_pages` | 5 pages | `test_no_separate_section_pages_all_sections_stay_in_build_resume` | 16 pages, but resume sections still only in Build Resume |
| `test_exactly_four_named_templates_with_their_own_design` | 4 templates | `test_exactly_five_named_templates_with_their_own_design` | 5 templates |
| `test_templates_page_shows_four_cards_and_selects_a_template` | 4 cards | `test_templates_page_shows_five_cards_and_selects_a_template` | 5 cards |
| `test_cover_letter_page_explains_itself_and_is_honest_about_ai` | AI letters "future feature", no AI button | `test_cover_letter_page_explains_itself_and_ai_needs_saved_details` | AI letters are real; no AI button until details are saved |
| Cover Letter downloads | 2 buttons | same test | 3 buttons (PDF, Word, TXT) |
| Form flow and validators | 5 tab names | same tests | 7 tab names |
| `test_ai_service.py` (3 tests) | secrets.toml only, single model | 32 tests (the 3 originals kept) | .env first, retries, fallback models, cache, limits |

### Update, 11 December 2026: 2 failures on a computer with a real key
On Mahisha's Windows computer, 2 tests in `tests/test_new_pages_flow.py` failed (317 passed). Cause: these "no key" tests removed the key from environment variables only, but the computer also has a real key in `.streamlit/secrets.toml` (and possibly `.env`). The app correctly found that key and showed the AI generator instead of the "add your key" note, so the tests were not checking a no-key app at all. This was reproduced here with fake keys: secrets.toml alone caused exactly the same 2 failures, and a `.env` alone caused 1 failure when the file was run on its own.

Fix (test isolation only, no assertion changed, app unchanged because it behaved correctly): the test fixture now hides both key locations during each test. AppTest is given its own secrets (so `secrets.toml` is not used), and `.env` is loaded before the environment variable is removed. Re-run: 319 passed with no key, with a `.env` key, with a `secrets.toml` key, and with both.

---

## Part B: Manual browser testing (separate from Part A)

Run in a real browser (Chrome, driven by a Playwright script that clicks like a user and records each check). For AI features the app was connected to a **simulated Gemini** that returns realistic answers, including invented claims, so every AI screen could be exercised without a real key. Logs: `test_evidence/upgrade/manual_browser_results.txt`, screenshots in `test_evidence/upgrade/screenshots/`, downloaded files in `test_evidence/upgrade/downloads/`.

**Result: 85 of 85 checks passed** (74 with simulated Gemini, 11 with no key at all). No JavaScript errors on any page.

### B1. With simulated Gemini (full user journeys, downloads, phone width)

| Check (with measured detail) | Result |
|---|---|
| Builder: sample profile loads into the form | PASS |
| Builder: details saved | PASS |
| Builder: live preview shows the saved name | PASS |
| Builder: 7 editor tabs 7 | PASS |
| Builder: named profile saved | PASS |
| Builder: AI resume generated for the target job keyword notes shown | PASS |
| Builder: fact check removed an invented statement | PASS |
| Builder: edited summary appears in the resume | PASS |
| Builder: bullet improver offers fact-checked options | PASS |
| Builder: chosen bullet applied | PASS |
| Download resume.pdf 44355 bytes | PASS |
| Download resume.docx 37999 bytes | PASS |
| Download resume.txt 1195 bytes | PASS |
| Builder: TXT resume contains no API key | PASS |
| Templates: 5 template cards | PASS |
| Templates: theme applied to preview | PASS |
| Templates: one-page fit active | PASS |
| Download templates_resume.pdf 44603 bytes | PASS |
| Download templates_resume.docx 38313 bytes | PASS |
| Cover letter: AI draft filled the form | PASS |
| Download letter.pdf 42028 bytes | PASS |
| Download letter.docx 37011 bytes | PASS |
| Download letter.txt 367 bytes | PASS |
| Skills: analysis with roadmap | PASS |
| Download skills_report.pdf 64536 bytes | PASS |
| ATS: 15 checks listed | PASS |
| ATS: 3-person panel shown | PASS |
| ATS: scores labelled as estimates | PASS |
| Download ats_report.pdf 65854 bytes | PASS |
| Download ats_report.docx 37951 bytes | PASS |
| Interview: STAR feedback shown | PASS |
| Interview: invented claim removed from improved answer | PASS |
| Messages: LinkedIn headlines generated, invented one removed | PASS |
| Messages: follow-up email with subject and copy button | PASS |
| Tracker: job added to board | PASS |
| Download jobs.csv 138 bytes | PASS |
| Tracker: Target This Job opens Build Resume with the job Sample Corp | PASS |
| Calendar: event added | PASS |
| Download calendar.ics 455 bytes | PASS |
| Calendar: .ics is valid VCALENDAR | PASS |
| Checker: bullets graded | PASS |
| Job match: estimate shown | PASS |
| Versions: at least 2 saved | PASS |
| Versions: restore works | PASS |
| Download portfolio.zip 3262 bytes | PASS |
| Portfolio: ZIP has GitHub Pages files | PASS |
| Portfolio: phone number not published | PASS |
| Dashboard: progress and recent activity | PASS |
| Import: TXT resume fills the form Arjun Mehta | PASS |
| Gemini failure shows a friendly message, page keeps working | PASS |
| No JavaScript errors on any page | PASS |
| Phone 390px: Home has no sideways scrolling scrollWidth 390 | PASS |
| Phone 390px: Dashboard has no sideways scrolling scrollWidth 390 | PASS |
| Phone 390px: Build Resume has no sideways scrolling scrollWidth 390 | PASS |
| Phone 390px: Job Tracker has no sideways scrolling scrollWidth 390 | PASS |
| Career Messages: LinkedIn headlines generated, invented one removed | PASS |
| Career Messages: Copy button puts the message on the clipboard button says '✅ Copied', clipboard 34 chars | PASS |
| Phone 390px: Home fits the screen scrollWidth 390 | PASS |
| Phone 390px: Dashboard fits the screen scrollWidth 390 | PASS |
| Phone 390px: Build Resume fits the screen scrollWidth 390 | PASS |
| Phone 390px: Templates fits the screen scrollWidth 390 | PASS |
| Phone 390px: Cover Letter fits the screen scrollWidth 390 | PASS |
| Phone 390px: Skills fits the screen scrollWidth 390 | PASS |
| Phone 390px: ATS Review fits the screen scrollWidth 390 | PASS |
| Phone 390px: Interview Coach fits the screen scrollWidth 390 | PASS |
| Phone 390px: Career Messages fits the screen scrollWidth 390 | PASS |
| Phone 390px: Job Tracker fits the screen scrollWidth 390 | PASS |
| Phone 390px: Calendar fits the screen scrollWidth 390 | PASS |
| Phone 390px: Resume Checker fits the screen scrollWidth 390 | PASS |
| Phone 390px: Job Match fits the screen scrollWidth 390 | PASS |
| Phone 390px: Version History fits the screen scrollWidth 390 | PASS |
| Phone 390px: Portfolio fits the screen scrollWidth 390 | PASS |
| Phone 390px: About fits the screen scrollWidth 390 | PASS |
| Extra checks: no JavaScript errors | PASS |

### B2. With no Gemini key (app must stay usable)

| Check (with measured detail) | Result |
|---|---|
| No key: Build Resume explains .env setup | PASS |
| No key: draft resume offered | PASS |
| No key: draft PDF downloads | PASS |
| No key: Skills opens and works or explains | PASS |
| No key: ATS Review opens and works or explains | PASS |
| No key: Interview Coach opens and works or explains | PASS |
| No key: Career Messages opens and works or explains | PASS |
| No key: Cover Letter opens and works or explains | PASS |
| No key: Job Match opens and works or explains | PASS |
| No key: Resume Checker opens and works or explains | PASS |
| No key: no JavaScript errors | PASS |

### B3. PDF and Word consistency (visual)
All 5 templates were exported with a different colour theme each and one-page fit on. Each PDF has 1 page; each Word file, rendered with LibreOffice, also has 1 page with the same sections, order, colours and links. Comparison image: `test_evidence/upgrade/screenshots/pdf_vs_word_all_templates.png` (top row PDF, bottom row Word).

### Problems found during manual testing and fixed
| Problem | Fix |
|---|---|
| Job Tracker "Actions" button was black (Streamlit default) | Styled to match the violet design |
| Two versions saved in the same minute had the same name | Duplicate names now get " (2)", " (3)" |
| Calendar on phones showed only Monday to Thursday (rest needed sideways scrolling) | Compact 7-column month on phones |
| Upload boxes said "5MB per file" while the app allows 2 MB | Upload limit set to 2 MB so the hint is true |
| Session-limit message said "Your work is saved" although reloading loses unsaved work | Now tells the user to use Download My Data |
| Imported text could carry `javascript:` links into plain fields | Script-style links are stripped before parsing |
| Export errors could log resume text | Logs now record only the error type |

---

## Part C: Not tested (stated honestly)
| Item | Why | What to do |
|---|---|---|
| Real Gemini answers | No real key is used in testing, by your rule | Add your key to `.env` and try each AI page once (about 10 requests) |
| Microsoft Word | Not available on the test machine; LibreOffice and python-docx were used | Open one resume and one report in Word |
| Real phones and tablets | Only browser phone emulation (390 px) | Open the app from a phone on the same Wi-Fi (`streamlit run app.py --server.address 0.0.0.0`) |
| Python 3.14 on Windows | Tests ran on Python 3.13 on Linux | Run `pytest` in your own venv; expect 319 passed |
| Resume import on many real-world layouts | Rule-based reading is tested on typical layouts only | Always review imported fields (the app says so) |
