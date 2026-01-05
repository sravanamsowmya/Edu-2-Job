import pandas as pd

df = pd.read_csv("data/processed_placements.csv")

def assign_job_role(row):
    idx = row.name

    if idx % 5 == 0:
        return "Data Analyst"
    elif idx % 5 == 1:
        return "ML Engineer"
    elif idx % 5 == 2:
        return "Data Scientist"
    elif idx % 5 == 3:
        return "Cloud Engineer"
    else:
        return "Software Developer"





# ✅ STEP 1: create job_role column
df["job_role"] = df.apply(assign_job_role, axis=1)

# ✅ STEP 2: BALANCE job roles (THIS WAS CONFUSING PART)
df = df.groupby("job_role").sample(
    n=df["job_role"].value_counts().min(),
    random_state=42
)

# ✅ STEP 3: save balanced dataset
df.to_csv("data/processed_with_job_roles.csv", index=False)

print("✅ Job roles created AND balanced successfully")
