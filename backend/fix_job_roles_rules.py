import pandas as pd

df = pd.read_csv("data/career_dataset.csv")

def assign_job_role(row):
    skills = str(row["skills"]).lower()
    certs = str(row["certifications"]).lower()
    cgpa = float(row["cgpa"])

    if ("ml" in skills or "ai" in skills) and cgpa >= 8.0:
        return "ML Engineer"

    if "aws" in certs or "azure" in certs or "cloud" in certs:
        return "Cloud Engineer"

    if "sql" in skills or "excel" in skills or "power bi" in skills:
        return "Data Analyst"

    if "python" in skills and cgpa >= 8.5:
        return "Data Scientist"

    return "Software Developer"


df["job_role"] = df.apply(assign_job_role, axis=1)

df.to_csv("data/career_dataset.csv", index=False)

print("Job roles reassigned using rules ✅")
