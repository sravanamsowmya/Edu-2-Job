import pandas as pd
from sklearn.preprocessing import LabelEncoder, MinMaxScaler

# -------------------------------------------------
# STEP 0: Load dataset
# -------------------------------------------------
df = pd.read_csv("data/career_dataset.csv")

print("Initial shape:", df.shape)
print(df.head())
print(df.isnull().sum())

# -------------------------------------------------
# STEP 1: Handle Missing Values
# -------------------------------------------------
num_cols = ["cgpa", "graduation_year"]
cat_cols = ["degree", "specialization", "skills", "certifications"]

for col in num_cols:
    df[col] = df[col].fillna(df[col].mean())

for col in cat_cols:
    df[col] = df[col].fillna(df[col].mode()[0])

print("\nAfter handling missing values:")
print(df.isnull().sum())

# -------------------------------------------------
# STEP 2: Label Encode Degree
# -------------------------------------------------
le = LabelEncoder()
df["degree_encoded"] = le.fit_transform(df["degree"])

# -------------------------------------------------
# STEP 3: One-Hot Encode Specialization
# -------------------------------------------------
df = pd.get_dummies(df, columns=["specialization"], drop_first=True)

# -------------------------------------------------
# STEP 4: MULTI-HOT ENCODING (CRITICAL FIX)
# -------------------------------------------------
def multi_hot_encode(df, column, prefix):
    unique_vals = set()
    df[column].str.split(", ").apply(unique_vals.update)

    for val in unique_vals:
        df[f"{prefix}_{val}"] = df[column].apply(
            lambda x: int(val in x)
        )

    df.drop(columns=[column], inplace=True)
    return df

df = multi_hot_encode(df, "skills", "skill")
df = multi_hot_encode(df, "certifications", "cert")

# -------------------------------------------------
# STEP 5: Feature Scaling
# -------------------------------------------------
scaler = MinMaxScaler()
df[["cgpa", "graduation_year"]] = scaler.fit_transform(
    df[["cgpa", "graduation_year"]]
)

# -------------------------------------------------
# STEP 6: Create Final X and y
# -------------------------------------------------
y = df["job_role"]
X = df.drop(columns=["job_role", "degree"])

# Save datasets
X.to_csv("data/X_day3.csv", index=False)
y.to_csv("data/y_day3.csv", index=False)

print("\nDay-3 preprocessing completed successfully ✅")
print("Final X shape:", X.shape)
print("Final y shape:", y.shape)
