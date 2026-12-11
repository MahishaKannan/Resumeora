"""
AI bullet-point improver: rewrites ONE bullet in up to three better ways.

Each suggestion is checked against the same entry (project or job) it
belongs to: a suggestion with a number, tool or achievement that the entry
and profile don't contain is dropped. The user picks one or keeps theirs.
"""

from pydantic import BaseModel, Field

from services import fact_checker
from services.ai_service import AIServiceError
from services.ai_tasks import ask

MAX_LENGTH = 300


class BulletOptions(BaseModel):
    options: list[str] = Field(default_factory=list)


TASK = ("Rewrite the resume bullet point in 3 different, stronger ways. Each must start with an action verb, "
        "be one sentence of 10-25 words and keep exactly the same facts. Use only facts from the bullet and "
        "the entry details. If there is no result, do not add one.")


def improve_bullet(bullet: str, entry_details: str, profile: dict, style: str = "Professional",
                   ai_call=None) -> dict:
    bullet = " ".join((bullet or "").split())
    if len(bullet) < 5:
        raise ValueError("Pick a bullet to improve first.")
    data = {"bullet": bullet, "entry_details": entry_details[:2000], "writing_style": style}
    answer = ask(data, TASK, BulletOptions, ai_call)
    user_text = fact_checker.collect_user_text(profile) + " " + bullet.lower()
    scope = fact_checker.entry_text(entry_details, bullet)
    options, removed = [], []
    for option in answer.options[:5]:
        option = " ".join(str(option).split()).lstrip("•-* ")
        if not option or len(option) > MAX_LENGTH or option.lower() == bullet.lower():
            continue
        reasons = fact_checker.check_sentence(option, user_text, scope)
        if reasons:
            removed.append(f'"{option}" ({"; ".join(reasons)})')
        elif option not in options:
            options.append(option)
    if not options:
        raise AIServiceError("None of Gemini's suggestions passed the fact check. Your bullet is unchanged.")
    return {"options": options[:3], "removed": removed}
