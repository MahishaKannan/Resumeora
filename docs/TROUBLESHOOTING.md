# Troubleshooting

## Starting the app
| Problem | Fix |
|---|---|
| `streamlit` is not recognised | Turn on the virtual environment first (`venv\Scripts\activate` on Windows, `source venv/bin/activate` on macOS/Linux) |
| `ModuleNotFoundError: No module named ...` | Run `pip install -r requirements.txt` inside the venv |
| PowerShell says scripts are disabled | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use `venv\Scripts\activate.bat` in cmd |
| Port 8501 is busy | `streamlit run app.py --server.port 8502` |
| My code changes don't show | Stop with Ctrl + C and start again (Streamlit keeps imported modules in memory) |

## Gemini (AI features)
| Message | Meaning and fix |
|---|---|
| "No Gemini API key found. Add GEMINI_API_KEY to the .env file..." | Copy `.env.example` to `.env`, paste your key after `GEMINI_API_KEY=`, restart |
| "Gemini rejected the request. Check that your API key is correct..." | The key is wrong or disabled. Copy it again from Google AI Studio, with no quotes or spaces |
| "Gemini's usage limit was reached..." | The free quota is used up. The app already tried the fallback models. Wait a minute, or until the next day for a daily limit |
| "Gemini took longer than 15 seconds..." | Slow network or busy servers. Try again |
| "Could not reach Gemini. Check your internet connection..." | No internet, or a firewall blocks Google. Non-AI features keep working |
| "You have used all 40 AI requests for this session..." | Per-visit safety limit. Download My Data, open the app again in a new tab and upload the file, or raise `AI_SESSION_LIMIT` in `.env` |
| "Gemini returned an incomplete or invalid answer" | The answer didn't match the expected format and was not shown. Try again |
| Sentences "removed by the fact check" | Gemini wrote something not supported by your details (a number, award or tool). Add the real fact to your details if it is true |

I still use `.streamlit/secrets.toml`: that keeps working. Moving to `.env` is recommended (see README).

## Files and downloads
| Problem | Fix |
|---|---|
| Resume import: "doesn't look like a resume" / "not a real PDF" | Use a text-based PDF, a .docx or a .txt file under 2 MB. Scanned images and password-protected PDFs can't be read |
| Phone: a red (!) on the uploaded resume | The reason now shows in red under the file name. Tap ✕ and choose the file again (pick it from Files or Downloads), or use "Paste your resume text instead". The file type is checked from its contents, so names like `msf:1000012345` are fine |
| Upload My Data refused | Only files made by Download My Data (up to 1 MB) are accepted. Files with unsafe links are refused so nothing is changed |
| Word file looks slightly different from the preview | Word draws fonts its own way. The content, order, colours and links are the same |
| One-page fit still gives 2 pages | Text is reduced to 80% at most so it stays readable. Shorten long descriptions |
| Calendar file won't import | Use the `.ics` file with Google Calendar → Settings → Import, or open it with Outlook |
| CSV opens with strange characters | Open it with Excel's Data → From Text/CSV and pick UTF-8 |

## Tests
| Problem | Fix |
|---|---|
| `pytest` not found | `pip install -r requirements.txt` in the venv |
| Tests try to call Gemini | They never do: all AI tests use a fake. If one hangs, check you are running the project's own `tests/` folder |
