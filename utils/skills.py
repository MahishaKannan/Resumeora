"""
Skill lists shared by the form and the fact checker.

The form shows these as suggestions. The fact checker also uses
KNOWN_TOOLS to spot tools the AI mentions that the user never entered.
"""

TECHNICAL_SKILL_OPTIONS = [
    "Python", "Java", "C", "C++", "JavaScript", "HTML", "CSS", "SQL",
    "React", "Node.js", "Django", "Flask", "Streamlit", "Git", "GitHub",
    "Machine Learning", "Deep Learning", "Generative AI", "Data Analysis",
    "Pandas", "NumPy", "Power BI", "Excel", "AWS", "Docker",
]

SOFT_SKILL_OPTIONS = [
    "Communication", "Teamwork", "Leadership", "Problem Solving",
    "Time Management", "Critical Thinking", "Adaptability", "Creativity",
    "Presentation", "Attention to Detail",
]

# Extra tools the fact checker watches for, on top of the list above.
EXTRA_KNOWN_TOOLS = [
    "TypeScript", "Angular", "Vue", "Next.js", "Express", "Spring", "Spring Boot",
    "FastAPI", "TensorFlow", "PyTorch", "Keras", "Scikit-learn", "OpenCV",
    "LangChain", "Hugging Face", "MySQL", "PostgreSQL", "MongoDB", "SQLite",
    "Firebase", "Redis", "Kubernetes", "Azure", "Google Cloud", "GCP",
    "Tableau", "Jira", "Figma", "Linux", "Kotlin", "Swift", "Flutter",
    "Go", "Rust", "PHP", "Ruby", "R", "MATLAB", "Hadoop", "Spark",
    "Selenium", "Postman", "REST API", "GraphQL", "Jenkins", "Terraform",
]

# "C", "R" and "Go" are skipped because they also appear as normal letters or words.
KNOWN_TOOLS = [
    tool for tool in TECHNICAL_SKILL_OPTIONS + EXTRA_KNOWN_TOOLS
    if tool not in ("C", "R", "Go")
]
