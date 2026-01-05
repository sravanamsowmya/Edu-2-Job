import pandas as pd

df = pd.read_csv("data/processed_with_job_roles.csv")

X = df.drop(columns=["job_role"])
y = df["job_role"]

X.to_csv("data/X_final.csv", index=False)
y.to_csv("data/y_final.csv", index=False)

print("✅ X and y created successfully")
