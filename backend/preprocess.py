# preprocess.py
import sqlite3
import os

# --- config ---
BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, "users.db")

# simple ordinal maps (adjust to your real categories)
degree_map = {
    "b.tech": 1, "btech": 1, "b.tech.": 1, "b.sc": 2, "m.tech": 3, "b.tech": 1,
    "b.tech": 1, "btech": 1, "b.tech": 1
}
spec_map = {
    "cse": 1, "computer science": 1, "ai": 2, "data science": 3, "ece": 4
}

# defaults
DEFAULT_DEGREE = 0   # unknown
DEFAULT_SPEC = 0     # unknown
DEFAULT_CGPA_NORM = 0.0

def db_conn(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def encode_degree(deg_raw):
    if not deg_raw:
        return DEFAULT_DEGREE
    key = str(deg_raw).strip().lower()
    return degree_map.get(key, DEFAULT_DEGREE)

def encode_spec(spec_raw):
    if not spec_raw:
        return DEFAULT_SPEC
    key = str(spec_raw).strip().lower()
    return spec_map.get(key, DEFAULT_SPEC)

def normalize_cgpa(cgpa_raw):
    if cgpa_raw is None or str(cgpa_raw).strip() == "":
        return DEFAULT_CGPA_NORM
    s = str(cgpa_raw).strip()
    try:
        v = float(s)
    except Exception:
        # try removing stray chars
        try:
            v = float(''.join(ch for ch in s if (ch.isdigit() or ch == '.')))
        except Exception:
            return DEFAULT_CGPA_NORM
    # cap and normalize 0..10 -> 0..1
    if v < 0:
        v = 0.0
    if v > 10:
        v = 10.0
    return round(v / 10.0, 4)

def preprocess_row(row):
    # convert to dict so .get works
    r = dict(row)

    degree_raw = r.get("degree") or r.get("Degree") or ""
    spec_raw = r.get("specialization") or r.get("special") or ""
    cgpa_raw = r.get("cgpa") or r.get("CGPA") or ""
    user_id = r.get("id") or r.get("user_id") or r.get("email") or None

    enc_deg = encode_degree(degree_raw)
    enc_spec = encode_spec(spec_raw)
    cgpa_norm = normalize_cgpa(cgpa_raw)

    vector = [enc_deg, enc_spec, cgpa_norm]
    return user_id, vector, r

def run_all():
    print("Running preprocessing...")
    conn = db_conn()
    cur = conn.cursor()
    # pick rows you want to process - example selects all users with some degree/cgpa
    cur.execute("SELECT * FROM users;")
    rows = cur.fetchall()
    if not rows:
        print("No rows found in users table.")
        conn.close()
        return

    for row in rows:
        try:
            uid, vector, raw = preprocess_row(row)
            # Print the desired line - exact format you asked for
            print(f"{raw.get('email','<no-email>')} -> vector: {vector}  (raw: { {k: raw.get(k) for k in ['degree','specialization','cgpa','graduation_year','certifications']} })")
        except Exception as e:
            print("Error preprocessing row:", e)

    conn.close()

if __name__ == "__main__":
    run_all()
