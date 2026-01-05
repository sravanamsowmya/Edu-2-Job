import pandas as pd
import joblib

df = pd.read_csv("data/processed_with_job_roles.csv")

X = df.drop(columns=["job_role"])

joblib.dump(list(X.columns), "feature_columns.pkl")

print("✅ feature_columns.pkl saved")
