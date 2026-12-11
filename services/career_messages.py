"""
Career Messages: LinkedIn headlines, a LinkedIn About section and five
kinds of email (application, follow-up, thank-you, networking and
recruiter outreach), written by Gemini from the user's profile.

Every sentence is fact-checked against the profile plus the details the
user typed for this message (company, person, job title, notes), so the
message can't claim tools, numbers or achievements the user never gave.
The result is editable before copying or downloading.
"""

from pydantic import BaseModel, Field

from services import fact_checker
from services.ai_service import AIServiceError
from services.ai_tasks import check_paragraph, ask, profile_for_ai, trim

MESSAGE_TYPES = {
    "LinkedIn headline": "Write 5 different LinkedIn headline options, each under 220 characters, using the "
                         "candidate's target role, real skills and focus. Put each in 'body'; leave 'subject' "
                         "empty.",
    "LinkedIn About section": "Write one LinkedIn About section (120-220 words, first person, 3 short "
                              "paragraphs separated by blank lines). Leave 'subject' empty.",
    "Job application email": "Write one short email applying for the job, mentioning the attached resume.",
    "Follow-up email": "Write one polite follow-up email about an application or interview with no reply yet.",
    "Thank-you email": "Write one thank-you email after an interview, referring only to details given.",
    "Networking message": "Write one short networking message (under 120 words) asking for advice or a chat.",
    "Recruiter outreach email": "Write one email to a recruiter introducing the candidate for suitable roles.",
}
EMAIL_TYPES = [t for t in MESSAGE_TYPES if "LinkedIn" not in t]
TONES = ["Professional", "Friendly", "Confident"]


class Message(BaseModel):
    subject: str = ""
    body: str


class MessageSet(BaseModel):
    messages: list[Message] = Field(default_factory=list)


def generate_messages(profile: dict, kind: str, details: dict, tone: str = "Professional", ai_call=None) -> dict:
    """Return {"messages": [{"subject", "body"}], "removed": [...]}.

    `details` may hold company, recipient, job_title, notes and job_description.
    """
    if kind not in MESSAGE_TYPES:
        raise ValueError("Unknown message type.")
    tone = tone if tone in TONES else "Professional"
    details = {k: trim(str(v), 3000) for k, v in (details or {}).items() if str(v).strip()}
    task = (f"You write career messages for a student or early-career candidate. {MESSAGE_TYPES[kind]} "
            f"Tone: {tone}. Sign with the candidate's name. Emails need a clear 'subject'. Use the details "
            "given (company, recipient, job title, notes); if the recipient is unknown use a neutral greeting.")
    answer = ask({"candidate": profile_for_ai(profile), "message_details": details}, task, MessageSet, ai_call)
    context = " ".join(str(v) for k, v in details.items() if k != "job_description")
    allowed = fact_checker.collect_user_text(profile) + " " + context.lower()
    messages, removed = [], []
    for message in answer.messages[:5 if kind == "LinkedIn headline" else 1]:
        if kind == "LinkedIn headline":
            body, dropped = message.body.strip()[:220], []
            if fact_checker.check_sentence(body, allowed):
                dropped = [f'"{body}" (contains a claim not found in your details)']
                body = ""
        else:
            kept_parts, dropped = [], []
            for chunk in message.body.replace("\r\n", "\n").split("\n\n"):
                lines = []
                for line in chunk.split("\n"):
                    text, gone = check_paragraph(line, allowed)
                    dropped += gone
                    if text:
                        lines.append(text)
                if lines:
                    kept_parts.append("\n".join(lines))
            body = "\n\n".join(kept_parts)
        removed += dropped
        if body:
            messages.append({"subject": " ".join(message.subject.split())[:150], "body": body})
    if not messages:
        raise AIServiceError("Gemini's draft didn't pass the fact check. Please add more details and try again.")
    return {"messages": messages, "removed": removed}


def message_txt(kind: str, messages: list[dict]) -> bytes:
    parts = []
    for i, message in enumerate(messages, start=1):
        head = f"Option {i}" if len(messages) > 1 else kind
        lines = [head, "-" * len(head)]
        if message.get("subject"):
            lines.append(f"Subject: {message['subject']}")
            lines.append("")
        lines.append(message["body"])
        parts.append("\n".join(lines))
    return ("\r\n\r\n".join(parts).replace("\n", "\r\n").replace("\r\r\n", "\r\n") + "\r\n").encode("utf-8")
