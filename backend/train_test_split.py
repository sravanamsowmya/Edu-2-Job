# train_test_split.py
import os
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

DATA_DIR = "data"

# =========================
# 1. LOAD DAY-3 DATASETS
# =========================
X_label = pd.read_csv(os.path.join(DATA_DIR, "X_label.csv"))
y_label = pd.read_csv(os.path.join(DATA_DIR, "y_label.csv"))

X_onehot = pd.read_csv(os.path.join(DATA_DIR, "X_onehot.csv"))
y_onehot = pd.read_csv(os.path.join(DATA_DIR, "y_onehot.csv"))

print("✅ Loaded Day-3 datasets")

# =========================
# 2. TRAIN–TEST SPLIT (NO LEAKAGE)
# =========================
Xl_train, Xl_test, yl_train, yl_test = train_test_split(
    X_label,
    y_label,
    test_size=0.2,
    random_state=42,
    stratify=y_label
)

Xo_train, Xo_test, yo_train, yo_test = train_test_split(
    X_onehot,
    y_onehot,
    test_size=0.2,
    random_state=42,
    stratify=y_onehot
)

print("✅ Train–Test split completed (80–20)")

# =========================
# 3. FEATURE SCALING (TRAIN ONLY → NO LEAKAGE)
# =========================
scale_cols = [col for col in Xl_train.columns if "cgpa" in col or "graduation_year" in col]

scaler = MinMaxScaler()

Xl_train[scale_cols] = scaler.fit_transform(Xl_train[scale_cols])
Xl_test[scale_cols] = scaler.transform(Xl_test[scale_cols])

Xo_train[scale_cols] = scaler.fit_transform(Xo_train[scale_cols])
Xo_test[scale_cols] = scaler.transform(Xo_test[scale_cols])

print("✅ Feature scaling done safely (train → test)")

# =========================
# 4. SAVE FINAL DATASETS
# =========================
Xl_train.to_csv(os.path.join(DATA_DIR, "X_label_train.csv"), index=False)
Xl_test.to_csv(os.path.join(DATA_DIR, "X_label_test.csv"), index=False)
yl_train.to_csv(os.path.join(DATA_DIR, "y_label_train.csv"), index=False)
yl_test.to_csv(os.path.join(DATA_DIR, "y_label_test.csv"), index=False)

Xo_train.to_csv(os.path.join(DATA_DIR, "X_onehot_train.csv"), index=False)
Xo_test.to_csv(os.path.join(DATA_DIR, "X_onehot_test.csv"), index=False)
yo_train.to_csv(os.path.join(DATA_DIR, "y_onehot_train.csv"), index=False)
yo_test.to_csv(os.path.join(DATA_DIR, "y_onehot_test.csv"), index=False)

print("🎉 Day-4 FINAL train/test datasets saved successfully")
