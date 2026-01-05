import pandas as pd
import random

random.seed(42)

ROWS = 200

degrees = ["B.Tech", "MBA", "BBA"]
branches = ["CSE", "ECE", "EEE", "MECH", "IT", "AI", "DS"]
years = list(range(2018, 2025))

skills_pool = [
    "python", "sql", "excel", "power bi",
    "ml", "ai", "aws", "azure", "cloud",
    "java", "c++", "statistics"
]
certifications_pool = [
    "AWS", "Azure", "Google Cloud", "IBM", "Oracle", "None"
]
def assign_job_role(skills, cgpa):
    skills = skills.lower()

    if ("ml" in skills or "ai" in skills) and cgpa >= 8.0:
        return "ML Engineer"

    if "aws" in skills or "azure" in skills or "cloud" in skills:
        return "Cloud Engineer"

    if "sql" in skills or "excel" in skills or "power bi" in skills:
        return "Data Analyst"

    if "python" in skills and cgpa >= 8.5:
        return "Data Scientist"

    return "Software Developer"


data = []

for _ in range(ROWS):
    degree = random.choice(degrees)
    specialization = random.choice(branches)
    cgpa = round(random.uniform(6.0, 9.8), 2)
    graduation_year = random.choice(years)

    skill_count = random.randint(2, 4)
    skills = ", ".join(random.sample(skills_pool, skill_count))

    cert_count = random.randint(1, 2)
    certifications = ", ".join(random.sample(certifications_pool, cert_count))


    job_role = assign_job_role(skills, cgpa)

    data.append({
    "degree": degree,
    "specialization": specialization,
    "skills": skills,
    "certifications": certifications,
    "cgpa": cgpa,
    "graduation_year": graduation_year,
    "job_role": job_role
    })

df = pd.DataFrame(data)

df.to_csv("data/career_dataset.csv", index=False)

print("✅ career_dataset.csv generated successfully")
print("Total rows:", len(df))
print("\nJob role distribution:")
print(df["job_role"].value_counts())
