import pandas as pd
from sklearn.model_selection import train_test_split

# -------------------------------------------------
# STEP 1: Load Day-3 datasets
# -------------------------------------------------
X = pd.read_csv("data/X_day3.csv")
y = pd.read_csv("data/y_day3.csv")

print("Loaded datasets successfully")
print("X shape:", X.shape)
print("y shape:", y.shape)

# -------------------------------------------------
# STEP 2: Create Train-Test Split (80% train, 20% test)
# -------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

# -------------------------------------------------
# STEP 3: Save split datasets
# -------------------------------------------------
X_train.to_csv("data/X_train.csv", index=False)
X_test.to_csv("data/X_test.csv", index=False)
y_train.to_csv("data/y_train.csv", index=False)
y_test.to_csv("data/y_test.csv", index=False)

print("\nTrain-Test split completed successfully ✅")
print("X_train shape:", X_train.shape)
print("X_test shape:", X_test.shape)
print("y_train shape:", y_train.shape)
print("y_test shape:", y_test.shape)
