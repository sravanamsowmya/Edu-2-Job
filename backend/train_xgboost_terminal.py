import pandas as pd
import numpy as np

from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, classification_report

print("\n==============================")
print("JOB ROLE PREDICTION - XGBOOST")
print("==============================\n")

# -----------------------------
# 1. Load datasets
# -----------------------------
print("Loading preprocessed datasets...")

X = pd.read_csv("data/X_onehot.csv")
y_raw = pd.read_csv("data/y_onehot.csv").values.ravel()

print(f"Total samples : {len(X)}")
print(f"Total features: {X.shape[1]}")

# -----------------------------
# 2. Fix y labels (IMPORTANT)
# -----------------------------
print("\nFixing class labels for XGBoost...")

label_encoder = LabelEncoder()
y = label_encoder.fit_transform(y_raw)

print("Class mapping:")
for idx, cls in enumerate(label_encoder.classes_):
    print(f"  {cls} -> {idx}")

# -----------------------------
# 3. Train-Test Split
# -----------------------------
print("\nPerforming Train-Test Split (80% train, 20% test)...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print(f"Training samples: {len(X_train)}")
print(f"Testing samples : {len(X_test)}")

# -----------------------------
# 4. Train XGBoost Model
# -----------------------------
print("\nTraining XGBoost model...")

model = XGBClassifier(
    objective="multi:softmax",
    num_class=len(np.unique(y)),
    n_estimators=300,
    learning_rate=0.1,
    max_depth=6,
    subsample=0.8,
    colsample_bytree=0.8,
    eval_metric="mlogloss",
    random_state=42
)

model.fit(X_train, y_train)

print("Model training completed ✅")

# -----------------------------
# 5. Predictions
# -----------------------------
print("\nGenerating predictions...")

y_pred = model.predict(X_test)

# -----------------------------
# 6. Evaluation (PERCENTAGE)
# -----------------------------
accuracy = accuracy_score(y_test, y_pred) * 100
f1 = f1_score(y_test, y_pred, average="weighted") * 100

print("\n==============================")
print("MODEL EVALUATION RESULTS")
print("==============================")
print(f"Accuracy Score : {accuracy:.2f}%")
print(f"F1 Score       : {f1:.2f}%")

print("\nClassification Report:")
print("------------------------------")
print(classification_report(y_test, y_pred))

# -----------------------------
# 7. Sample Predictions
# -----------------------------
print("\n==============================")
print("SAMPLE PREDICTIONS")
print("==============================")

y_test_decoded = label_encoder.inverse_transform(y_test)
y_pred_decoded = label_encoder.inverse_transform(y_pred)

for i in range(min(10, len(y_test))):
    print(f"Actual: {y_test_decoded[i]} | Predicted: {y_pred_decoded[i]}")

print("\n✅ XGBoost model evaluation completed successfully")
