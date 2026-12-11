"""A realistic, valid form used by several test files."""


def make_profile() -> dict:
    return {
        "personal": {
            "name": "Asha Kumar",
            "email": "asha@example.com",
            "phone": "+91 98765 43210",
            "location": "Chennai, India",
            "linkedin": "https://www.linkedin.com/in/asha",
            "github": "https://github.com/asha",
        },
        "career": {
            "target_role": "Python Developer",
            "objective": "Aspiring Python developer interested in AI applications.",
        },
        "education": {
            "degree": "B.Tech Computer Science",
            "college": "ABC College of Engineering",
            "graduation_year": "2027",
            "cgpa": "8.6",
        },
        "skills": {"technical": ["Python", "Streamlit", "SQL"], "soft": ["Teamwork"]},
        "projects": [
            {"name": "Resumeora", "description": "AI resume generator built with Python and Streamlit."},
            {"name": "Weather App", "description": "Shows the weather forecast for a city."},
        ],
        "experience": [
            {
                "role": "Generative AI Intern",
                "company": "Wyntrix Innovations",
                "duration": "Dec 2026 - Feb 2027",
                "description": "Building an AI resume generator using Gemini.",
            }
        ],
        "certifications": ["Python Basics - Coursera"],
    }


def make_profile_v2() -> dict:
    """The same person in the Phase 3 format, with every new field filled."""
    profile = make_profile()
    profile["personal"].update({
        "headline": "Final-year CSE student",
        "leetcode": "https://leetcode.com/u/asha",
        "portfolio": "https://asha.dev",
    })
    profile["projects"][0].update({
        "technologies": "Python, Streamlit, Gemini",
        "github_url": "https://github.com/asha/resumeora",
        "demo_url": "https://resumeora.streamlit.app",
    })
    profile["projects"][1].update({"technologies": "", "github_url": "", "demo_url": ""})
    profile["certifications"] = [
        {"name": "Python Basics", "issuer": "Coursera", "date": "2025",
         "url": "https://coursera.org/verify/ABC123"},
    ]
    profile["research"] = [
        {"title": "Fact-safe resume generation", "venue": "Student AI Symposium", "year": "2026",
         "summary": "Keeping facts while improving wording.", "url": "https://doi.org/10.1000/xyz"},
    ]
    return profile
