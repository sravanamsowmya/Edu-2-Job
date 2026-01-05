import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
import joblib

# ✅ USE ENCODED FEATURES ONLY
X = pd.read_csv("data/X_encoded_final.csv")

# ✅ LABELS
y = pd.read_csv("data/y_final.csv").values.ravel()

le = LabelEncoder()
y_encoded = le.fit_transform(y)

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y_encoded,
    test_size=0.2,
    random_state=42,
    stratify=y_encoded
)

model = RandomForestClassifier(
    n_estimators=300,
    class_weight="balanced",
    random_state=42
)

model.fit(X_train, y_train)

y_pred = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, y_pred))
print("Unique predictions:", set(y_pred))

joblib.dump(model, "job_role_model.pkl")
joblib.dump(le, "job_role_encoder.pkl")

print("✅ Model trains successfully")
print("✅ job_role_model.pkl saved")
