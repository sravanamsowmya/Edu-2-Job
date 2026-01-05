import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score

# -----------------------------
# COMMON SKILLS LIST
# -----------------------------
COMMON_SKILLS = [
    "python", "java", "c", "c++", "sql",
    "html", "css", "javascript",
    "react", "node", "django", "flask",
    "machine learning", "deep learning",
    "data analysis", "pandas", "numpy",
    "aws", "azure", "docker", "kubernetes",
    "git", "linux"
]

def encode_skills(df, skill_column="skills"):
    for skill in COMMON_SKILLS:
        col_name = f"skill_{skill.replace(' ', '_')}"
        df[col_name] = df[skill_column].str.contains(skill).astype(int)
    return df

# -----------------------------
# STEP 1: Load dataset
# -----------------------------
df = pd.read_csv("data/career_dataset.csv")

# -----------------------------
# STEP 2: Clean data
# -----------------------------
df["degree"] = df["degree"].fillna("unknown").str.lower()
df["specialization"] = df["specialization"].fillna("unknown").str.lower()
df["skills"] = df["skills"].fillna("none").str.lower()
df["certifications"] = df["certifications"].fillna("none").str.lower()
df["cgpa"] = df["cgpa"].fillna(0)
df["graduation_year"] = df["graduation_year"].fillna(0)

# -----------------------------
# STEP 3: Skill Encoding (ONCE)
# -----------------------------
df = encode_skills(df)

# -----------------------------
# STEP 4: Feature Engineering (FIXED)
# -----------------------------

# One-hot encode categorical features (NO skills text)
X_cat = pd.get_dummies(
    df[["degree", "specialization", "certifications"]],
    drop_first=False
)

# Skill binary features
skill_cols = [col for col in df.columns if col.startswith("skill_")]

# Numeric features
X_num = df[["cgpa", "graduation_year"] + skill_cols]

# Final feature matrix
X = pd.concat([X_cat, X_num], axis=1)

y = df["job_role"]

print("Total features after encoding:", X.shape[1])
print("\nJob role distribution:")
print(df["job_role"].value_counts())

# -----------------------------
# STEP 5: Train-test split
# -----------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# -----------------------------
# STEP 6: Encode target labels
# -----------------------------
label_encoder = LabelEncoder()
y_train_enc = label_encoder.fit_transform(y_train)
y_test_enc = label_encoder.transform(y_test)

# -----------------------------
# STEP 7: Train Random Forest
# -----------------------------
model = RandomForestClassifier(
    n_estimators=600,
    max_depth=20,
    min_samples_split=2,
    min_samples_leaf=1,
    max_features="sqrt",
    class_weight="balanced_subsample",
    random_state=42
)

model.fit(X_train, y_train_enc)

# -----------------------------
# STEP 8: Evaluation
# -----------------------------
y_pred_enc = model.predict(X_test)

accuracy = accuracy_score(y_test_enc, y_pred_enc)
f1 = f1_score(y_test_enc, y_pred_enc, average="weighted")

print("\nModel Performance")
print("-----------------")
print("Accuracy :", round(accuracy * 100, 2), "%")
print("F1 Score :", round(f1 * 100, 2), "%")

# -----------------------------
# STEP 9: Save EVERYTHING
# -----------------------------
joblib.dump(model, "job_role_model.pkl")
joblib.dump(label_encoder, "job_role_encoder.pkl")
joblib.dump(X.columns.tolist(), "feature_columns.pkl")

print("\n✅ Model trained successfully with SKILL-BASED FEATURES")
print("✅ Label encoder saved")
print("✅ Feature columns saved")
print("✅ Ready for backend prediction")
