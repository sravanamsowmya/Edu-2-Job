# preprocess_extended.py
import sqlite3
import os
import csv

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, "users.db")
OUT_CSV = os.path.join(BASE, "processed_data.csv")

def db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# helper normalize
def normalize_cgpa(cgpa_raw):
    if cgpa_raw is None or str(cgpa_raw).strip() == "":
        return 0.0
    s = str(cgpa_raw).strip()
    try:
        v = float(s)
    except:
        try:
            v = float(''.join(ch for ch in s if (ch.isdigit() or ch=='.')))
        except:
            return 0.0
    v = max(0.0, min(10.0, v))
    return round(v / 10.0, 4)

def fetch_all_users():
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users;")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def build_maps(rows):
    deg_set = set()
    spec_set = set()
    for r in rows:
        deg = (r.get("degree") or "").strip().lower()
        spec = (r.get("specialization") or "").strip().lower()
        if deg: deg_set.add(deg)
        if spec: spec_set.add(spec)
    deg_list = sorted(deg_set)
    spec_list = sorted(spec_set)
    deg_map = {v:i for i,v in enumerate(deg_list)}
    spec_map = {v:i for i,v in enumerate(spec_list)}
    return deg_list, spec_list, deg_map, spec_map

def one_hot_vector(idx, size):
    vec = [0]*size
    if idx is None or idx < 0 or idx >= size:
        return vec
    vec[idx] = 1
    return vec

def run():
    print("Loading users from DB...")
    rows = fetch_all_users()
    if not rows:
        print("No users found.")
        return

    deg_list, spec_list, deg_map, spec_map = build_maps(rows)
    print("Found degrees:", deg_list)
    print("Found specs:", spec_list)

    header = []
    # headers for degree one-hot
    for d in deg_list:
        header.append(f"degree__{d}")
    # headers for spec one-hot
    for s in spec_list:
        header.append(f"spec__{s}")
    # then cgpa, graduation_year and user id/email
    header += ["cgpa_norm", "graduation_year", "user_email", "user_id"]

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fout:
        writer = csv.writer(fout)
        writer.writerow(header)

        for r in rows:
            deg_raw = (r.get("degree") or "").strip().lower()
            spec_raw = (r.get("specialization") or "").strip().lower()
            cgpa_norm = normalize_cgpa(r.get("cgpa"))
            grad = (r.get("graduation_year") or "").strip()
            email = r.get("email")
            uid = r.get("id") or r.get("user_id")

            deg_idx = deg_map.get(deg_raw, None)
            spec_idx = spec_map.get(spec_raw, None)

            deg_vec = one_hot_vector(deg_idx, len(deg_list))
            spec_vec = one_hot_vector(spec_idx, len(spec_list))

            row_out = deg_vec + spec_vec + [cgpa_norm, grad, email, uid]
            writer.writerow(row_out)

    print("Saved processed CSV to", OUT_CSV)
    # print example
    with open(OUT_CSV, "r", encoding="utf-8") as f:
        lines = [next(f) for _ in range(5)]
        print("First lines of CSV:\n", "".join(lines))

if __name__ == "__main__":
    run()
