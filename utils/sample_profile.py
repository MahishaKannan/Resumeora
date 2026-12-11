"""A complete, FICTIONAL sample profile for "Load sample profile" and demos.

The person, college, company and links are invented (example.com and
sample accounts). It is never saved unless the user clicks Save.
"""

import copy

SAMPLE_PROFILE = {
    "personal": {"name": "Riya Sharma", "headline": "Final-year IT student · Data and dashboards",
                 "email": "riya.sharma@example.com", "phone": "+91 90000 12345", "location": "Pune, India",
                 "linkedin": "https://www.linkedin.com/in/riya-sample", "github": "https://github.com/riya-sample",
                 "leetcode": "", "portfolio": "https://riya.example.com"},
    "career": {"target_role": "Data Analyst",
               "objective": "Final-year IT student who enjoys turning raw data into clear reports. Looking for a "
                            "data analyst role where I can use Python, SQL and Power BI to support decisions."},
    "education": {"degree": "B.Sc. Information Technology", "college": "Sample College of Science",
                  "graduation_year": "2027", "cgpa": "8.9"},
    "skills": {"technical": ["Python", "SQL", "Pandas", "Power BI", "Excel", "Git"],
               "soft": ["Communication", "Teamwork", "Attention to Detail"]},
    "projects": [
        {"name": "Sales Dashboard", "technologies": "Python, Pandas, Power BI",
         "description": "Built a dashboard that summarises monthly sales by region. Cleaned raw CSV files with "
                        "Pandas before loading them into Power BI.",
         "github_url": "https://github.com/riya-sample/sales-dashboard", "demo_url": ""},
        {"name": "Library Tracker", "technologies": "SQL, Flask",
         "description": "Designed tables for books, members and loans. Wrote SQL queries for overdue reports.",
         "github_url": "", "demo_url": ""},
    ],
    "experience": [
        {"role": "Data Intern", "company": "Sample Analytics", "duration": "May 2026 - Jul 2026",
         "description": "Prepared weekly Excel reports for the operations team. Checked data quality before "
                        "each report."},
    ],
    "certifications": [{"name": "SQL Basics", "issuer": "Sample Academy", "date": "2025", "url": ""}],
    "research": [],
}


def sample_profile() -> dict:
    return copy.deepcopy(SAMPLE_PROFILE)
