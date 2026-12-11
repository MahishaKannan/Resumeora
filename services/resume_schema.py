"""
The exact shape of the answer we want from Gemini.

These Pydantic models do two jobs:
1. They are sent to Gemini as response_schema, so it knows which fields to fill.
2. We use them to validate Gemini's answer before showing it.

Notice what is NOT here: name, email, degree, CGPA, company names or dates.
Gemini only writes wording. Facts always come from the user's form.
"""

from pydantic import BaseModel, Field


class AIProject(BaseModel):
    """Bullet points for one project. index = its position in the form (0, 1, 2...)."""

    index: int
    bullets: list[str] = Field(default_factory=list)


class AIExperience(BaseModel):
    """Bullet points for one job or internship. index = its position in the form."""

    index: int
    bullets: list[str] = Field(default_factory=list)


class AIResearch(BaseModel):
    """A one-line summary for one research paper (Phase 4). index = its position in the form."""

    index: int
    summary: str = ""


class AIResumeContent(BaseModel):
    """Everything Gemini writes for one resume.

    Gemini writes only four kinds of text: the summary, project bullets,
    experience bullets and one-line research summaries.
    """

    summary: str = ""
    projects: list[AIProject] = Field(default_factory=list)
    experience: list[AIExperience] = Field(default_factory=list)
    research: list[AIResearch] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)  # notes for the user, never shown on the resume
