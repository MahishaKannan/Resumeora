# Resumeora: feature guide

Pages are listed in sidebar order. 🤖 = uses Gemini (needs `GEMINI_API_KEY`); ⚡ = instant, no AI, nothing leaves your browser session.

## Start
### Home ⚡
Landing page: hero, how it works, feature cards. Buttons go to Build Resume and Cover Letter.

### Dashboard ⚡
- Progress tracker: Details → AI resume → Design → Download → Apply.
- Profile strength (0–100) and completion bar for each section.
- Status of the AI resume (style, target job, keyword estimate, your edits), saved versions and profiles, AI requests used.
- Quick access buttons and recent activity for this visit.

## Create
### Build Resume
**Profile editor (⚡)**
- 7 tabs: Personal & links, Career, Education, Skills, Projects, Experience, Certificates & research.
- Live preview next to the editor in your chosen template; profile strength meter with tips.
- Toolbar:
  - **My data file**: Download / Upload My Data (.json), 🧪 Load sample profile (fictional Riya Sharma).
  - **Import a resume**: PDF, DOCX or TXT up to 2 MB. Rule-based reading, or 🤖 "Read with Gemini" (every value must be found in your file). The result fills the form for you to check before saving.
  - **Saved profiles**: keep up to 10 named profiles (for example "Data roles", "Web roles") and switch between them.
- Validation: required fields, email/phone format, https-only links; errors name the tab to fix.

**AI resume (🤖)**
- Optional target job (title, company, description), or fill it from the Job Tracker.
- Professional or Impressive style.
- After generation: keyword match estimate (matched / partly / missing), missing-information notes, statements removed by the fact check.
- ✏️ Edit the summary and every bullet, then apply. 🪄 Bullet improver gives fact-checked alternatives.
- Template, colour theme, one-page fit, then PDF / Word / TXT downloads. 📌 Save as a version.
- Without a key: a draft made only from your own words, with the same downloads.

### Templates ⚡
- 5 layouts: Classic ATS (single column), Modern Professional (colour band), Minimal Elegant, Creative Professional (sidebar), Executive Timeline.
- 7 colour themes plus "Template colours".
- One-page fit: shrinks text step by step (down to 80%) until the PDF is one A4 page; Word and the preview use the same size.
- Shows your own resume (or a draft) in the chosen design, with downloads.

### Cover Letter
- 🤖 Write with AI: company, job title, manager, job description, tone (Professional, Enthusiastic, Confident, Friendly), length (Short, Medium, Long) and highlights from your projects and experience. Sentences that fail the fact check are removed and listed.
- Or write your own words. Everything stays editable.
- Letterhead preview with word count; PDF, Word and TXT downloads.

## AI coach
### Skills 🤖
- Your current skills, grouped, marking which ones your projects and experience actually show.
- With a job description: job skills you have vs are missing.
- AI suggestions (never a skill you already have), a step-by-step roadmap with weeks, and learning resources.
- PDF / Word / TXT report. Existing and suggested skills are always shown separately.

### ATS Review (⚡ checks + 🤖 panel)
- 15 checks (pass / warn / fail): email, phone, LinkedIn, target title, summary, education, skills, projects or experience, action verbs, measurable results, bullet length, first-person words, length, ATS-friendly layout, job keywords.
- Keyword score, missing keywords and your resume text with matched words highlighted (green = match, amber = partial).
- 🤖 Three reviewers (ATS Specialist, HR Recruiter, Hiring Manager): score, verdict, strengths (fact-checked), concerns, suggestions.
- All scores are labelled **estimates**. PDF / Word / TXT report.

### Interview Coach 🤖
- Questions tailored to your profile and the job (Technical, Behavioural, Project and Role-specific).
- Write an answer: ⚡ instant STAR check, then 🤖 STAR scores (Situation, Task, Action, Result out of 10), strengths, improvements and an improved answer that uses only your facts.
- Progress through the set; PDF / Word / TXT report.

### Career Messages 🤖
- LinkedIn headline (5 options), LinkedIn About section, Job application email, Follow-up email, Thank-you email, Networking message, Recruiter outreach email.
- Tone choice, editable subject and message, 📋 Copy button, TXT download.

## Instant tools ⚡
### Job Tracker
Board with Wishlist, Applied, Interview, Offer, Rejected. Add, edit, move and delete jobs; follow-up reminders for the next 7 days; CSV export (safe for Excel); 🎯 Target This Job sends the job to Build Resume.

### Calendar
Month view, next 14 days, your own events (Interview, Application deadline, Follow-up, Networking, Other) and tracker dates added automatically. Export `.ics` for Google Calendar or Outlook, with reminders for interviews and deadlines.

### Resume Checker
Every bullet graded A–F (clarity /50 + impact /50) with reasons: weak phrases, missing action verb, no result, length. Try any bullet instantly; action verb bank; report downloads. It never suggests inventing numbers.

### Job Match
Paste a job description: required vs nice-to-have skills, which you show, an estimated match % (70% required, 30% nice-to-have), recommendations and a report.

### Version History
Save snapshots of your details and resume, restore any (the current state is saved first), compare two versions line by line, delete old ones (up to 30).

### Portfolio
One-page responsive website from your details. 4 themes, choose sections, live preview, ZIP ready for GitHub Pages (see `GITHUB_PAGES.md`). Your phone number is never included.

## More
### About ⚡
What Resumeora does, how it works and the technology used.

## Saving your work
Everything lives in the browser session only. Use **Download My Data** (Build Resume → My data file) to keep it, and **Upload My Data** to continue later. The file holds your details, choices, saved profiles, jobs, events, versions, cover letter and target job.
