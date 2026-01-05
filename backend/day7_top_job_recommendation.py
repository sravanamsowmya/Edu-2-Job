import pandas as pd
import joblib
from datetime import datetime

# -------------------------------------------------
# STEP 1: Load model, encoder, feature columns
# -------------------------------------------------
model = joblib.load("job_role_model.pkl")
label_encoder = joblib.load("job_role_encoder.pkl")
feature_columns = joblib.load("feature_columns.pkl")

X_test = pd.read_csv("data/X_test.csv")

print("Model & test data loaded successfully ✅")

# -------------------------------------------------
# STEP 2: ALIGN FEATURES (CRITICAL FIX)
# -------------------------------------------------
X_test = X_test.reindex(columns=feature_columns, fill_value=0)

# -------------------------------------------------
# STEP 3: Predict probabilities
# -------------------------------------------------
proba = model.predict_proba(X_test)
class_labels = label_encoder.classes_

# -------------------------------------------------
# STEP 4: Get Top-K recommendations
# -------------------------------------------------
TOP_K = 3
recommendations = []

for i in range(len(X_test)):
    ranked = sorted(
        zip(class_labels, proba[i]),
        key=lambda x: x[1],
        reverse=True
    )[:TOP_K]

    recs = [
        {
            "role": role,
            "confidence": f"{round(prob * 100, 2)}%"
        }
        for role, prob in ranked
    ]

    recommendations.append(recs)

# -------------------------------------------------
# STEP 5: Display sample output
# -------------------------------------------------
print("\nSample Top Job Role Recommendations:")
for r in recommendations[0]:
    print(r)

# -------------------------------------------------
# STEP 6: Save prediction history
# -------------------------------------------------
history = []

for i, recs in enumerate(recommendations):
    history.append({
        "user_id": f"user_{i+1}",
        "recommended_roles": recs,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

history_df = pd.DataFrame(history)
history_df.to_csv("data/prediction_history.csv", index=False)

print("\nPrediction history saved successfully ✅")
