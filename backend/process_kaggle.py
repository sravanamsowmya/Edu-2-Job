# process_kaggle.py
import os
import random
import argparse
import pandas as pd
from sklearn.preprocessing import LabelEncoder, MinMaxScaler

CERT_POOL = ["AWS", "Azure", "Google Cloud", "IBM", "Cisco", "Oracle"]


def percent_to_cgpa(percent):
    try:
        p = float(percent)
        return round(max(0.0, min(100.0, p)) / 10.0, 2)
    except:
        return 0.0


def grad_level_from_row(row):
    text = str(row).lower()
    return 2 if any(x in text for x in ["m.tech", "m.sc", "mba", "mca", "ms"]) else 1


def choose_certifications():
    if random.random() < 0.4:
        return ""
    return ", ".join(random.sample(CERT_POOL, k=random.randint(1, 2)))


def process(input_csv, out_dir, nrows=None, seed=None):
    if seed:
        random.seed(seed)

    os.makedirs(out_dir, exist_ok=True)

    df = pd.read_csv(input_csv, nrows=nrows)

    # ---------------- RAW & BEFORE ----------------
    df.to_csv(os.path.join(out_dir, "raw_placements.csv"), index=False)

    before_cols = [c for c in df.columns if c.lower() in [
        "degree_t", "degree", "specialisation", "specialization",
        "percent", "cgpa", "qualification", "status", "skills", "certifications"
    ]]
    df[before_cols].to_csv(os.path.join(out_dir, "before_preprocessed.csv"), index=False)

    # ---------------- PROCESSED ----------------
    proc = pd.DataFrame()

    proc["degree"] = df["degree_t"] if "degree_t" in df else df.get("degree", "B.Tech")
    proc["specialization"] = (
        df["specialisation"] if "specialisation" in df else
        df["specialization"] if "specialization" in df else
        "General"
    )

    if "certifications" in df:
        proc["certifications"] = df["certifications"].astype(str).fillna("")
    elif "skills" in df:
        proc["certifications"] = df["skills"].astype(str).fillna("")
    else:
        proc["certifications"] = [choose_certifications() for _ in range(len(df))]

    if "cgpa" in df:
        proc["cgpa"] = pd.to_numeric(df["cgpa"], errors="coerce")
    elif "percent" in df:
        proc["cgpa"] = df["percent"].apply(percent_to_cgpa)
    else:
        proc["cgpa"] = 0.0

    proc["graduation_year"] = (
        pd.to_numeric(df["graduation_year"], errors="coerce")
        if "graduation_year" in df
        else random.choices(range(2019, 2026), k=len(df))
    )

    proc["grad_level"] = df.apply(grad_level_from_row, axis=1)

    proc.fillna(0, inplace=True)
    proc.to_csv(os.path.join(out_dir, "processed_placements.csv"), index=False)

    # ---------------- LABEL ENCODING ----------------
    label_df = proc.copy()
    for col in ["degree", "specialization", "certifications"]:
        le = LabelEncoder()
        label_df[col] = le.fit_transform(label_df[col].astype(str))

    scaler = MinMaxScaler()
    label_df[["cgpa", "graduation_year"]] = scaler.fit_transform(
        label_df[["cgpa", "graduation_year"]]
    )

    label_df.to_csv(os.path.join(out_dir, "processed_label_encoded.csv"), index=False)

    # ---------------- ONE HOT ENCODING ----------------
    onehot_df = pd.get_dummies(
        proc,
        columns=["degree", "specialization", "certifications"],
        drop_first=True
    )

    onehot_df[["cgpa", "graduation_year"]] = scaler.fit_transform(
        onehot_df[["cgpa", "graduation_year"]]
    )

    onehot_df.to_csv(os.path.join(out_dir, "processed_onehot_encoded.csv"), index=False)

    # ---------------- FINAL X & y ----------------
    X_label = label_df.drop("grad_level", axis=1)
    y_label = label_df["grad_level"]

    X_onehot = onehot_df.drop("grad_level", axis=1)
    y_onehot = onehot_df["grad_level"]

    X_label.to_csv(os.path.join(out_dir, "X_label.csv"), index=False)
    y_label.to_csv(os.path.join(out_dir, "y_label.csv"), index=False)

    X_onehot.to_csv(os.path.join(out_dir, "X_onehot.csv"), index=False)
    y_onehot.to_csv(os.path.join(out_dir, "y_onehot.csv"), index=False)

    print("✅ Day-3 completed successfully")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_csv")
    parser.add_argument("--out-dir", default="data")
    parser.add_argument("--nrows", type=int)
    parser.add_argument("--seed", type=int)

    args = parser.parse_args()
    process(args.input_csv, args.out_dir, args.nrows, args.seed)


if __name__ == "__main__":
    main()
