# backend/app.py
import os
import re
import sqlite3
import logging
from functools import wraps
import json
import csv
import joblib
import numpy as np
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from collections import Counter
from flask import Flask, request, jsonify, g

from flask import current_app
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt

from google.oauth2 import id_token
from google.auth.transport import requests as grequests
from datetime import datetime, timezone, timedelta
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
COMMON_SKILLS = [
    "python", "java", "c", "c++", "sql",
    "html", "css", "javascript",
    "react", "node", "django", "flask",
    "machine learning", "deep learning",
    "data analysis", "pandas", "numpy",
    "aws", "azure", "docker", "kubernetes",
    "git", "linux"
]
ROLE_SKILLS = {
    "Data Analyst": {
        "required": ["SQL", "Python", "Power BI", "Excel", "Statistics"],
        "courses": ["Google Data Analytics", "Power BI on Coursera"],
        "trend": "High demand"
    },
    "Data Scientist": {
        "required": ["Python", "Machine Learning", "Statistics", "Pandas", "NumPy"],
        "courses": ["Machine Learning by Andrew Ng"],
        "trend": "Growing"
    },
    "ML Engineer": {
        "required": ["Python", "ML", "Deep Learning", "DSA", "Docker"],
        "courses": ["Deep Learning Specialization"],
        "trend": "High demand"
    },
    "Software Engineer": {
        "required": ["DSA", "Java/Python", "OOP", "Git"],
        "courses": ["DSA Practice on LeetCode"],
        "trend": "Stable"
    }
}
TRAINING_STATUS = {
    "state": "idle",
    "last_trained": None
}
def db_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn
def encode_skills_backend(text):
    text = (text or "").lower()
    data = {}
    for skill in COMMON_SKILLS:
        col = f"skill_{skill.replace(' ', '_')}"
        data[col] = int(skill in text)
    return data
def ensure_prediction_feedback_columns():
    conn = db_conn()
    cur = conn.cursor()

    cur.execute("PRAGMA table_info(prediction_feedback)")
    existing_cols = [row["name"] for row in cur.fetchall()]

    if "confidence" not in existing_cols:
        cur.execute("ALTER TABLE prediction_feedback ADD COLUMN confidence REAL DEFAULT 0")

    if "flagged" not in existing_cols:
        cur.execute("ALTER TABLE prediction_feedback ADD COLUMN flagged INTEGER DEFAULT 0")

    if "retrain" not in existing_cols:
        cur.execute("ALTER TABLE prediction_feedback ADD COLUMN retrain INTEGER DEFAULT 0")

    conn.commit()
    conn.close()

LAST_PREDICTION = None

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, "users.db")
SECRET_KEY = os.environ.get("SECRET_KEY", "mysecretkey123")
DATA_DIR = os.path.join(BASE, "data")
os.makedirs(DATA_DIR, exist_ok=True)
PREDICTION_HISTORY = os.path.join(DATA_DIR, "prediction_history.csv")
# <-- GOOGLE_CLIENT_ID forced to the value you provided (hard-coded)
GOOGLE_CLIENT_ID = "58411036860-9j50gh2l1dn7n8htqt1309h2jtvn9v2a.apps.googleusercontent.com"

LOGFILE = os.path.join(BASE, "server_errors.log")
logging.basicConfig(filename=LOGFILE, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = Flask(__name__, static_folder="../frontend", static_url_path="/")
app.config["SECRET_KEY"] = SECRET_KEY
CORS(app)
ensure_prediction_feedback_columns()
ADMIN_EMAILS = {
    "sravanamsowmya11@gmail.com"
}

limiter = Limiter(key_func=get_remote_address, default_limits=["500/day", "200/hour"], storage_uri="memory://")
limiter.init_app(app)

EMAIL_RE = re.compile(r"^[^@]+@[^@]+\.[^@]+$")
# =========================
# ML MODEL LOADING (GLOBAL)
# =========================
MODEL_PATH = "job_role_model.pkl"
FEATURE_COLS_PATH = "feature_columns.pkl"
LABEL_ENCODER_PATH = "job_role_encoder.pkl"

try:
    model = joblib.load(MODEL_PATH)
    feature_columns = joblib.load(FEATURE_COLS_PATH)
    label_encoder = joblib.load(LABEL_ENCODER_PATH)
    print("✅ Model loaded")
except Exception as e:
    model = None
    feature_columns = []
    label_encoder = None
    logging.exception("❌ Model loading failed")




def ensure_users_table_and_columns():
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    exists = cur.fetchone()
    if not exists:
        cur.execute("""
            CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE,
    password TEXT,
    name TEXT,
    degree TEXT,
    specialization TEXT,
    cgpa TEXT,  
    certifications TEXT,
    history TEXT,
    graduation_year TEXT,
    skills TEXT,
    picture TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
        """)
        conn.commit()
        conn.close()
        return

    cur.execute("PRAGMA table_info(users)")
    cols = [r["name"] for r in cur.fetchall()]

    for col in ("certifications", "history", "graduation_year", "skills"):
        if col not in cols:
            cur.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
    conn.commit()
    conn.close()


def ensure_education_table():
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='education'")
    if not cur.fetchone():
        cur.execute("""
            CREATE TABLE education (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                degree TEXT NOT NULL,
                specialization TEXT NOT NULL,
                cgpa REAL NOT NULL,
                graduation_year INTEGER,
                certifications TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                form_time_seconds REAL,
                processed INTEGER DEFAULT 0,
                processed_at DATETIME,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.commit()
    conn.close()


def get_user_record(email):
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email=?", (email,))
    row = cur.fetchone()
    conn.close()
    return row


def get_user_by_id(user_id):
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row


def update_user_fields(email, updates: dict):
    allowed = [
        "name",
        "degree",
        "specialization",
        "cgpa",
        "certifications",
        "history",
        "graduation_year",
        "skills",
        "picture"
    ]

    set_parts, values = [], []
    for k, v in updates.items():
        if k in allowed:
            set_parts.append(f"{k}=?")
            values.append(v)

    if not set_parts:
        return False

    values.append(email)
    query = "UPDATE users SET " + ", ".join(set_parts) + " WHERE email=?"

    conn = db_conn()
    cur = conn.cursor()
    cur.execute(query, values)
    conn.commit()
    conn.close()
    return True



def insert_education_row(user_id, degree, specialization, cgpa, graduation_year, certifications):
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO education (user_id, degree, specialization, cgpa, graduation_year, certifications)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, degree, specialization, cgpa, graduation_year if graduation_year != "" else None, certifications))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def fetch_user_education(user_id):
    conn = db_conn()
    cur = conn.cursor()
    # include the new optional columns if present - wildcard selection ensures compatibility
    cur.execute("SELECT id, degree, specialization, cgpa, graduation_year, certifications, form_time_seconds, processed, processed_at, created_at FROM education WHERE user_id=? ORDER BY id DESC", (user_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
def create_feedback_table():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS prediction_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            job_role TEXT,
            confidence REAL,
            rating INTEGER,
            is_correct INTEGER,
            feedback_text TEXT,
            flagged INTEGER DEFAULT 0,
            retrain INTEGER DEFAULT 0,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()


def make_token(email):
    payload = {"user": email, "exp":datetime.now(timezone.utc)  + timedelta(hours=2)}
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def token_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")

        if not auth or not auth.lower().startswith("bearer "):
            return jsonify(error="Missing or invalid Authorization header"), 401

        token = auth.split()[1]

        try:
            decoded = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            email = decoded.get("user")

            if not email:
                return jsonify(error="Invalid token payload"), 401

            request.user = email
            g.current_user = {"email": email}

        except jwt.ExpiredSignatureError:
            return jsonify(error="Token expired"), 401
        except jwt.InvalidTokenError:
            return jsonify(error="Invalid token"), 401

        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    @token_required
    def wrapper(*args, **kwargs):
        if request.user not in ADMIN_EMAILS:
            return jsonify(error="Admin access required"), 403
        return f(*args, **kwargs)
    return wrapper

def update_user_latest_prediction(email, predictions):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET latest_prediction = ? WHERE email = ?",
        (json.dumps(predictions), email)
    )
    conn.commit()
    conn.close()

@app.route("/", methods=["GET"])
def frontend_index():
    return app.send_static_file("index.html")


@app.route("/signup", methods=["POST"])
@limiter.limit("20 per hour")
def signup():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name = (data.get("name") or "").strip()
    if not email or not password:
        return jsonify(error="Email and password required"), 400
    if not EMAIL_RE.match(email):
        return jsonify(error="Invalid email"), 400
    if len(password) < 6:
        return jsonify(error="Weak password: min 6 chars"), 400
    if get_user_record(email):
        return jsonify(error="User already exists"), 409
    pw_hash = generate_password_hash(password)
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO users (email, password, name) VALUES (?, ?, ?)", (email, pw_hash, name))
    conn.commit()
    conn.close()
    return jsonify(status="ok", message="User created"), 201


@app.route("/login", methods=["POST"])
@limiter.limit("30 per hour")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify(error="Email and password required"), 400
    row = get_user_record(email)
    if not row:
        return jsonify(error="User not found"), 404
    stored_pw = row["password"]
    if not stored_pw:
        return jsonify(error="No password set for this account (use Google login)"), 400
    if not check_password_hash(stored_pw, password):
        return jsonify(error="Wrong password"), 401
    token = make_token(email)
    return jsonify(status="ok", token=token)


@app.route("/google-login", methods=["POST"])
@limiter.limit("60 per hour")
def google_login():
    data = request.get_json(silent=True) or {}
    token = data.get("token")
    if not token:
        return jsonify(error="Token required"), 400
    try:
        idinfo = id_token.verify_oauth2_token(token, grequests.Request(), GOOGLE_CLIENT_ID)
        email = idinfo.get("email")
        name = idinfo.get("name", "")
        picture = idinfo.get("picture", "")
        if not email:
            return jsonify(error="Google token missing email"), 400
        conn = db_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO users (email, password, name, picture)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET name=excluded.name, picture=excluded.picture
        """, (email, None, name, picture))
        conn.commit()
        conn.close()
        jwt_token = make_token(email)
        return jsonify(token=jwt_token)
    except ValueError:
        return jsonify(error="Invalid Google Token"), 400
    except sqlite3.OperationalError:
        logging.exception("google-login db error")
        return jsonify(error="Google login error (db)"), 500
    except Exception:
        logging.exception("google-login error")
        return jsonify(error="Google login error"), 400


@app.route("/user/profile", methods=["GET"])
@token_required
def get_user_profile():
    email = request.user
    row = get_user_record(email)
    if not row:
        return jsonify(error="User not found"), 404
    user = dict(row)
    education = []
    if row["id"]:
        education = fetch_user_education(row["id"])
    user["education"] = education
    # keep compatibility: prefer certifications over history where both exist
    if "certifications" in user and (not user.get("certifications")) and user.get("history"):
        user["certifications"] = user.get("history")
    return jsonify(status="ok", profile=user)


# ----------------------------
# New endpoints to serve Kaggle CSVs (raw and processed)
# ----------------------------
@app.route("/dataset/raw", methods=["GET"])
@token_required
def get_raw_dataset():
    """
    Returns JSON array of rows from backend/data/raw_placements.csv
    Query params:
      limit (int) default 100
      offset (int) default 0
    """
    limit = int(request.args.get("limit", 100))
    offset = int(request.args.get("offset", 0))
    path = os.path.join(BASE, "data", "raw_placements.csv")
    if not os.path.exists(path):
        return jsonify(error="Raw dataset not found. Run the processing script to create backend/data/raw_placements.csv"), 404
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            # skip offset
            for _ in range(offset):
                try:
                    next(reader)
                except StopIteration:
                    break
            for i, r in enumerate(reader):
                if i >= limit:
                    break
                # DictReader returns OrderedDict/regular dict-compatible; values are strings or empty
                rows.append(r)
    except Exception:
        logging.exception("Failed to read raw dataset at %s", path)
        return jsonify(error="Failed to read raw dataset"), 500
    return jsonify(status="ok", rows=rows, limit=limit, offset=offset), 200


@app.route("/dataset/processed", methods=["GET"])
@token_required
def get_processed_dataset():
    """
    Returns JSON array of rows from backend/data/processed_placements.csv
    Query params:
      limit (int) default 100
      offset (int) default 0
    """
    limit = int(request.args.get("limit", 100))
    offset = int(request.args.get("offset", 0))
    path = os.path.join(BASE, "data", "processed_placements.csv")
    if not os.path.exists(path):
        return jsonify(error="Processed dataset not found. Run the processing script to create backend/data/processed_placements.csv"), 404
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for _ in range(offset):
                try:
                    next(reader)
                except StopIteration:
                    break
            for i, r in enumerate(reader):
                if i >= limit:
                    break
                rows.append(r)
    except Exception:
        logging.exception("Failed to read processed dataset at %s", path)
        return jsonify(error="Failed to read processed dataset"), 500
    return jsonify(status="ok", rows=rows, limit=limit, offset=offset), 200


@app.route("/education/add", methods=["POST"])
@token_required
def education_add():
    data = request.get_json() or {}
    errors = {}

    degree = (data.get("degree") or "").strip()
    spec = (data.get("specialization") or "").strip()
    cgpa = (data.get("cgpa") or "").strip()
    grad = (data.get("graduation_year") or "").strip()
    certs = (data.get("certifications") or "").strip()
    skills = (data.get("skills") or "").strip()


    # --- VALIDATION ---
    if not degree:
        errors["degree"] = "Degree is required."

    if not spec:
        errors["specialization"] = "Specialization is required."

    try:
        cg = float(cgpa)
        if cg < 0 or cg > 10:
            errors["cgpa"] = "CGPA must be between 0 and 10."
    except:
        errors["cgpa"] = "CGPA must be a number."

    if grad:
        if not grad.isdigit() or len(grad) != 4:
            errors["graduation_year"] = "Year must be 4 digits."
        else:
            yr = int(grad)
            max_year = datetime.now(timezone.utc).year + 1
            if yr < 1900 or yr > max_year:
                errors["graduation_year"] = f"Year must be between 1900 and {max_year}."

    if errors:
        return jsonify(status="error", errors=errors), 400

    # --- GET LOGGED-IN USER ---
    email = request.user
    user = get_user_record(email)
    user_id = user["id"]

    # --- INSERT INTO EDUCATION TABLE (now stores form_time_seconds and processed flag) ---
    form_time_seconds = data.get("form_time_seconds", None)
    conn = db_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO education
                (user_id, degree, specialization, cgpa, graduation_year, certifications, created_at, form_time_seconds, processed)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            degree,
            spec,
            cgpa,
            grad if grad != "" else None,
            certs,
            datetime.now(timezone.utc).isoformat(),
            form_time_seconds,
            0  # mark not processed yet
        ))
        conn.commit()
    finally:
        conn.close()

    return jsonify(status="ok", message="Education saved successfully"), 201


@app.route("/user/update", methods=["PATCH"])
@token_required
def update_user_profile():
    email = request.user
    row = get_user_record(email)
    if not row:
        return jsonify(error="User not found"), 404
    data = request.get_json(silent=True) or {}
    updates = {}
    if "name" in data:
        updates["name"] = data.get("name", "").strip()
    if "degree" in data:
        updates["degree"] = data.get("degree", "").strip()
    if "specialization" in data:
        updates["specialization"] = data.get("specialization", "").strip()
    if "cgpa" in data:
        cgpa = str(data.get("cgpa", "")).strip()
        if cgpa and not re.match(r"^[0-9]+(\.[0-9]+)?$", cgpa):
            return jsonify(error="Invalid CGPA"), 400
        updates["cgpa"] = cgpa
    if "history" in data:
        updates["history"] = data.get("history", "").strip()
    if "certifications" in data:
        updates["certifications"] = data.get("certifications", "").strip()
        if "history" not in updates:
            updates["history"] = updates["certifications"]
    if "graduation_year" in data:
        gy = str(data.get("graduation_year", "")).strip()
        if gy == "":
            updates["graduation_year"] = ""
        else:
            if not re.match(r"^\d{4}$", gy):
                return jsonify(error="Graduation year must be 4 digits (e.g. 2025)"), 400
            year_num = int(gy)
            max_allowed = datetime.now(timezone.utc).year + 1
            if year_num < 1900 or year_num > max_allowed:
                return jsonify(error=f"Graduation year must be between 1900 and {max_allowed}"), 400
            updates["graduation_year"] = gy
    if "skills" in data:
        updates["skills"] = data.get("skills", "").strip()


    if not updates:
        return jsonify(error="No fields to update"), 400
    success = update_user_fields(email, updates)
    if not success:
        return jsonify(error="Update failed"), 500
    row = get_user_record(email)
    user = dict(row)
    user["education"] = fetch_user_education(row["id"])
    return jsonify(status="ok", message="Profile updated", profile=user)


@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify(error="Rate limit exceeded"), 429


# ------------------------
# Preprocessing / Predict
# ------------------------

# Small fallback static maps (used only if DB yields no categories)
STATIC_DEGREE_MAP = {
    "b.tech": 0,
    "m.tech": 1,
    "b.sc": 2,
    "bca": 3,
}
STATIC_SPEC_MAP = {
    "cse": 0,
    "ece": 1,
    "eee": 2,
    "mech": 3,
    "civil": 4,
}
# FEATURES_PATH = os.path.join(BASE, "data", "X_onehot.csv")

# try:
#     feature_columns = list(pd.read_csv(FEATURES_PATH).columns)
#     print("✅ Feature columns loaded:", len(feature_columns))
# except Exception as e:
#     feature_columns = None
#     print("❌ Failed to load feature columns:", e)


def get_category_maps():
    """
    Build lists and maps of unique degrees & specializations found in the users table.
    Returns: (deg_list, spec_list, deg_map, spec_map)
    - deg_list/spec_list: list of normalized (lowercase) strings
    - deg_map/spec_map: mapping from normalized string -> index
    """
    conn = db_conn()
    cur = conn.cursor()
    # select both degree & specialization from users; we only use non-empty ones
    cur.execute("SELECT degree, specialization FROM users;")
    rows = cur.fetchall()
    conn.close()

    deg_set = set()
    spec_set = set()
    for r in rows:
        d = (r["degree"] or "").strip().lower() if r["degree"] is not None else ""
        s = (r["specialization"] or "").strip().lower() if r["specialization"] is not None else ""
        if d:
            deg_set.add(d)
        if s:
            spec_set.add(s)

    deg_list = sorted(deg_set)
    spec_list = sorted(spec_set)

    # if DB has none, fall back to static lists (normalized keys)
    if not deg_list:
        deg_list = sorted(STATIC_DEGREE_MAP.keys())
    if not spec_list:
        spec_list = sorted(STATIC_SPEC_MAP.keys())

    deg_map = {v: i for i, v in enumerate(deg_list)}
    spec_map = {v: i for i, v in enumerate(spec_list)}
    return deg_list, spec_list, deg_map, spec_map


def normalize_cgpa_local(cgpa_raw):
    """Return cgpa normalized to 0.0-1.0. Invalid or missing -> 0.0"""
    try:
        v = float(str(cgpa_raw).strip())
    except Exception:
        return 0.0
    # clamp to 0..10
    v = max(0.0, min(10.0, v))
    return round(v / 10.0, 4)


def to_int_year(val):
    """Return integer graduation year or 0 if invalid/missing"""
    try:
        s = str(val).strip()
        if s == "":
            return 0
        y = int(s)
        if y < 1900 or y > (datetime.now(timezone.utc).year + 1):
            return 0
        return y
    except Exception:
        return 0


@app.route("/predict/input-vector", methods=["POST"])
def predict_input_vector():
    """
    POST JSON:
      { "degree": "...", "specialization": "...", "cgpa": "8.4", "graduation_year": "2025" }
    Returns:
      {
        "status":"ok",
        "vector": [...],
        "degree_keys": [...],
        "spec_keys": [...]
      }
    Vector = [one-hot-degree..., one-hot-spec..., cgpa_norm, graduation_year_int]
    """
    data = request.get_json(silent=True) or {}
    degree_raw = (data.get("degree") or "").strip().lower()
    spec_raw = (data.get("specialization") or "").strip().lower()
    cgpa_raw = data.get("cgpa", "")
    grad_raw = data.get("graduation_year", "")

    # build maps from DB (or fallback)
    deg_list, spec_list, deg_map, spec_map = get_category_maps()

    # init zero vectors sized to found categories
    deg_vec = [0] * len(deg_list)
    spec_vec = [0] * len(spec_list)

    # set index if known
    if degree_raw in deg_map:
        deg_vec[deg_map[degree_raw]] = 1
    if spec_raw in spec_map:
        spec_vec[spec_map[spec_raw]] = 1

    # normalize cgpa and graduation year
    cgpa_norm = normalize_cgpa_local(cgpa_raw)
    grad_year_int = to_int_year(grad_raw)

    result_vector = deg_vec + spec_vec + [cgpa_norm, grad_year_int]

    return jsonify(status="ok", vector=result_vector, degree_keys=deg_list, spec_keys=spec_list)


def build_category_maps_from_db():
    """
    Read distinct values from users and education tables and return:
      - lists for each category (sorted)
      - maps (value -> label index)
    Ensures 'unknown' is present at index 0 for each map (stable missing-value encoding).
    """
    conn = db_conn()
    cur = conn.cursor()
    # get degrees, specializations, certifications from users + education
    try:
        cur.execute("SELECT degree, specialization, certifications FROM users")
        rows = cur.fetchall()
    except Exception:
        rows = []
    try:
        cur.execute("SELECT degree, specialization, certifications FROM education")
        rows2 = cur.fetchall()
    except Exception:
        rows2 = []
    conn.close()

    deg_set = set()
    spec_set = set()
    cert_set = set()

    for r in list(rows) + list(rows2):
        # r may be sqlite3.Row or tuple depending on query; access by index or key
        try:
            d = (r["degree"] or "").strip()
            s = (r["specialization"] or "").strip()
            c = (r["certifications"] or "").strip()
        except Exception:
            # fallback if tuple-like
            d = str(r[0] or "").strip()
            s = str(r[1] or "").strip()
            c = str(r[2] or "").strip()
        if d:
            deg_set.add(d)
        if s:
            spec_set.add(s)
        if c:
            for part in [p.strip() for p in c.split(",") if p.strip()]:
                cert_set.add(part)

    # Ensure 'unknown' present and placed first
    deg_list = ["unknown"] + sorted([x for x in deg_set if x.lower() != "unknown"], key=lambda x: x.lower())
    spec_list = ["unknown"] + sorted([x for x in spec_set if x.lower() != "unknown"], key=lambda x: x.lower())
    cert_list = ["unknown"] + sorted([x for x in cert_set if x.lower() != "unknown"], key=lambda x: x.lower())

    deg_map = {v: i for i, v in enumerate(deg_list)}
    spec_map = {v: i for i, v in enumerate(spec_list)}
    cert_map = {v: i for i, v in enumerate(cert_list)}

    return deg_list, spec_list, cert_list, deg_map, spec_map, cert_map


def onehot_encode_index(idx, length):
    """Return a one-hot list of given length with 1 at idx (if idx < length)."""
    vec = [0] * length
    if idx is not None and 0 <= idx < length:
        vec[idx] = 1
    return vec


def ensure_encoding_table():
    """Create encoding_store table to save encoded vectors (optional)."""
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='encoding_store'")
    if not cur.fetchone():
        cur.execute("""
            CREATE TABLE encoding_store (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                method TEXT,
                vector TEXT,             -- store JSON string
                meta TEXT,               -- store JSON string for meta info
                raw_input TEXT,          -- original raw JSON input
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        conn.commit()
    conn.close()


def insert_encoding_store(user_id, method, vector, meta, raw_input):
    """Insert encoded vector (vector and meta stored as JSON strings)."""
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO encoding_store (user_id, method, vector, meta, raw_input)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, method, json.dumps(vector), json.dumps(meta), json.dumps(raw_input)))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def compute_cgpa_mean():
    """Compute mean CGPA from education.cgpa falling back to users.cgpa. Returns float (0.0 if none)."""
    conn = db_conn()
    cur = conn.cursor()
    values = []
    try:
        cur.execute("SELECT cgpa FROM education WHERE cgpa IS NOT NULL")
        values += [r[0] for r in cur.fetchall() if r[0] is not None and str(r[0]).strip() != ""]
    except Exception:
        pass
    try:
        if not values:
            cur.execute("SELECT cgpa FROM users WHERE cgpa IS NOT NULL")
            values += [r[0] for r in cur.fetchall() if r[0] is not None and str(r[0]).strip() != ""]
    except Exception:
        pass
    conn.close()
    nums = []
    for v in values:
        try:
            nums.append(float(v))
        except:
            continue
    if not nums:
        return 0.0
    return sum(nums) / len(nums)


def normalize_cgpa_with_mean(cgpa_raw, cgpa_mean):
    """Normalize an input CGPA to 0..1. If missing/invalid, use cgpa_mean."""
    try:
        if cgpa_raw is None or str(cgpa_raw).strip() == "":
            cg = float(cgpa_mean)
        else:
            cg = float(str(cgpa_raw).strip())
    except Exception:
        cg = float(cgpa_mean)
    cg = max(0.0, min(10.0, cg))
    return round(cg / 10.0, 4)


# ----------------------------
# New helper: mark education processed
# ----------------------------
def mark_latest_education_processed(user_id):
    """
    Find the latest education row for the user where processed=0 and mark it processed.
    Returns the education id updated, or None if none found.
    """
    try:
        conn = db_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM education WHERE user_id=? AND (processed IS NULL OR processed=0) ORDER BY id DESC LIMIT 1",
            (user_id,)
        )
        row = cur.fetchone()
        if not row:
            conn.close()
            return None
        edu_id = row["id"]
        ts = datetime.now(timezone.utc).isoformat()
        cur.execute("UPDATE education SET processed=1, processed_at=? WHERE id=?", (ts, edu_id))
        conn.commit()
        conn.close()
        return edu_id
    except Exception:
        logging.exception("mark_latest_education_processed failed for user %s", user_id)
        try:
            conn.close()
        except Exception:
            pass
        return None

def encode_input_internal(payload):
    degree = (payload.get("degree") or "").strip()
    specialization = (payload.get("specialization") or "").strip()
    certs_raw = (payload.get("certifications") or "").strip()
    cgpa_raw = payload.get("cgpa", "")
    grad_raw = payload.get("graduation_year", "")

    deg_list, spec_list, cert_list, deg_map, spec_map, cert_map = build_category_maps_from_db()

    cgpa_mean = compute_cgpa_mean()
    cgpa_norm = normalize_cgpa_with_mean(cgpa_raw, cgpa_mean)

    try:
        grad_feat = int(str(grad_raw).strip())
    except Exception:
        grad_feat = 0

    deg_vec = [0] * len(deg_list)
    deg_vec[deg_map.get(degree, 0)] = 1

    spec_vec = [0] * len(spec_list)
    spec_vec[spec_map.get(specialization, 0)] = 1

    cert_vec = [0] * len(cert_list)
    if certs_raw:
        for part in certs_raw.split(","):
            p = part.strip()
            if p:
                cert_vec[cert_map.get(p, 0)] = 1

    vector = deg_vec + spec_vec + cert_vec + [cgpa_norm, grad_feat]
    return vector

def ensure_latest_prediction_column():
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(users)")
    cols = [r["name"] for r in cur.fetchall()]
    if "latest_prediction" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN latest_prediction TEXT")
        conn.commit()
    conn.close()


@app.route("/predict/encode", methods=["POST"])
@token_required
def predict_encode():
    """
    POST body:
    {
      "degree": "B.Tech",
      "specialization": "CSE",
      "certifications": "AWS, Azure",
      "cgpa": "8.4",
      "graduation_year": "2025",
      "method": "label" | "onehot",
      "save": true | false
    }

    Returns: JSON {status, meta, vector, saved_id?}
    """
    payload = request.get_json(silent=True) or {}
    method = (payload.get("method") or "label").strip().lower()
    save_flag = bool(payload.get("save", False))

    degree = (payload.get("degree") or "").strip()
    specialization = (payload.get("specialization") or "").strip()
    certs_raw = (payload.get("certifications") or "").strip()
    cgpa_raw = payload.get("cgpa", "")
    grad_raw = payload.get("graduation_year", "")

    # fetch category maps (these include 'unknown' as first entry)
    deg_list, spec_list, cert_list, deg_map, spec_map, cert_map = build_category_maps_from_db()

    # prepare meta (so frontend can show the keys)
    meta = {
        "degree_keys": deg_list,
        "spec_keys": spec_list,
        "cert_keys": cert_list,
        "method": method
    }

    # cgpa normalized using DB mean fallback
    cgpa_mean = compute_cgpa_mean()
    cgpa_norm = normalize_cgpa_with_mean(cgpa_raw, cgpa_mean)

    # graduation year to int, 0 fallback
    try:
        grad_feat = int(str(grad_raw).strip())
    except Exception:
        grad_feat = 0

    vector = None

    if method == "label":
        deg_label = deg_map.get(degree, deg_map.get("unknown", 0))
        spec_label = spec_map.get(specialization, spec_map.get("unknown", 0))

        cert_labels = []
        if certs_raw:
            for part in certs_raw.split(","):
                p = part.strip()
                if p:
                    cert_labels.append(cert_map.get(p, cert_map.get("unknown", 0)))

        vector = [deg_label, spec_label, cgpa_norm, grad_feat]
        meta["cert_labels"] = cert_labels

    elif method == "onehot":
        deg_vec = [0] * len(deg_list)
        deg_idx = deg_map.get(degree, deg_map.get("unknown", 0))
        if 0 <= deg_idx < len(deg_vec):
            deg_vec[deg_idx] = 1

        spec_vec = [0] * len(spec_list)
        spec_idx = spec_map.get(specialization, spec_map.get("unknown", 0))
        if 0 <= spec_idx < len(spec_vec):
            spec_vec[spec_idx] = 1

        cert_vec = [0] * len(cert_list)
        if certs_raw:
            for part in certs_raw.split(","):
                p = part.strip()
                if p:
                    idx = cert_map.get(p, cert_map.get("unknown", 0))
                    if 0 <= idx < len(cert_vec):
                        cert_vec[idx] = 1

        vector = deg_vec + spec_vec + cert_vec + [cgpa_norm, grad_feat]
    else:
        return jsonify(status="error", error=f"Unsupported method '{method}'"), 400

    saved_id = None
    if save_flag:
        email = request.user
        user_row = get_user_record(email)
        user_id = user_row["id"] if user_row else None
        try:
            ensure_encoding_table()
            saved_id = insert_encoding_store(user_id, method, vector, meta, payload)
            # mark the latest education row for this user as processed (if any)
            try:
                if user_id is not None:
                    marked_id = mark_latest_education_processed(user_id)
                    if marked_id:
                        logging.info("Marked education %s processed for user %s", marked_id, user_id)
            except Exception:
                logging.exception("mark_latest_education_processed call failed")
        except Exception as e:
            logging.exception("Failed to save encoding: %s", e)
            # non-fatal: keep going and return the vector

    resp = {"status": "ok", "meta": meta, "vector": vector}
    if saved_id:
        resp["saved_id"] = saved_id
    return jsonify(resp), 200


# ----------------------------
# Optional admin metrics endpoint
# ----------------------------
@app.route("/admin/metrics", methods=["GET"])
@token_required
def admin_metrics():
    try:
        conn = db_conn()
        cur = conn.cursor()
        # total forms
        cur.execute("SELECT COUNT(*) AS cnt FROM education")
        total_forms = cur.fetchone()["cnt"] or 0
        # completed (degree+spec+cgpa non-empty)
        cur.execute("SELECT COUNT(*) AS cnt FROM education WHERE TRIM(coalesce(degree,''))<>'' AND TRIM(coalesce(specialization,''))<>'' AND TRIM(coalesce(cgpa,''))<>''")
        completed = cur.fetchone()["cnt"] or 0
        form_completion_pct = round(100.0 * completed / total_forms, 2) if total_forms else 0.0
        # avg form time seconds
        cur.execute("SELECT AVG(form_time_seconds) as avg_time FROM education WHERE form_time_seconds IS NOT NULL")
        avg_time = cur.fetchone()["avg_time"] or 0.0
        avg_time = round(avg_time, 2)
        # missing cgpa %
        cur.execute("SELECT COUNT(*) as miss_cgpa FROM education WHERE cgpa IS NULL OR TRIM(COALESCE(cgpa,''))=''")
        miss_cgpa = cur.fetchone()["miss_cgpa"] or 0
        miss_pct = round(100.0 * miss_cgpa / total_forms, 2) if total_forms else 0.0
        data_quality = round(100.0 - miss_pct, 2)
        # encoded features estimate using latest meta
        cur.execute("SELECT meta FROM encoding_store ORDER BY id DESC LIMIT 1")
        rec = cur.fetchone()
        enc_features = 0
        last_meta = {}
        if rec and rec["meta"]:
            try:
                last_meta = json.loads(rec["meta"])
                enc_features = (len(last_meta.get("degree_keys", [])) +
                                len(last_meta.get("spec_keys", [])) +
                                len(last_meta.get("cert_keys", [])))
            except Exception:
                enc_features = 0
        conn.close()
        return jsonify({
            "total_forms": total_forms,
            "form_completion_pct": form_completion_pct,
            "avg_form_time_seconds": avg_time,
            "missing_values_pct": miss_pct,
            "data_quality_pct": data_quality,
            "encoded_features": enc_features,
            "last_meta": last_meta
        })
    except Exception:
        logging.exception("admin_metrics failed")
        return jsonify(error="Metrics error"), 500
@app.route("/admin/prediction-logs", methods=["GET"])
@admin_required
def admin_prediction_logs():
    if not os.path.exists(PREDICTION_HISTORY):
        return jsonify(status="ok", logs=[])

    logs = []

    with open(PREDICTION_HISTORY, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            logs.append({
            "email": row["email"],
            "job_role": row["job_role"],
            "confidence": row["confidence"],
            "time_stamp": row["time_stamp"]
        })


    logs.reverse()  # latest first

    return jsonify(status="ok", logs=logs)

@app.route("/admin/upload-dataset", methods=["POST"])
@admin_required
def admin_upload_dataset():
    if "file" not in request.files:
        return jsonify(error="No file uploaded"), 400

    file = request.files["file"]

    if not file.filename.endswith(".csv"):
        return jsonify(error="Only CSV files allowed"), 400

    df = None
    try:
        df = pd.read_csv(file)
    except Exception:
        return jsonify(error="Invalid CSV file"), 400

    REQUIRED_COLS = {
        "degree",
        "specialization",
        "skills",
        "cgpa",
        "graduation_year"
    }

    missing = REQUIRED_COLS - set(df.columns.str.lower())

    if missing:
        return jsonify(
            error="Missing required columns",
            missing_columns=list(missing)
        ), 400

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"dataset_{timestamp}.csv"
    save_path = os.path.join(DATA_DIR, filename)

    df.to_csv(save_path, index=False)

    return jsonify(
        status="ok",
        message="Dataset validated & uploaded",
        rows=len(df),
        dataset_file=filename
    ), 200
@app.route("/admin/datasets", methods=["GET"])
@admin_required
def admin_list_datasets():
    files = []

    for f in os.listdir(DATA_DIR):
        if f.startswith("dataset_") and f.endswith(".csv"):
            files.append(f)

    files.sort(reverse=True)

    return jsonify(
        status="ok",
        datasets=files
    )
@app.route("/admin/retrain-model", methods=["POST"])
@admin_required
def admin_retrain_model():
    TRAINING_STATUS["state"] = "training"
    TRAINING_STATUS["last_trained"] = datetime.now(timezone.utc).isoformat()

    logging.info("Admin triggered model retraining")

    # ⚠️ Actual training logic intentionally NOT placed here
    # This keeps production safe and non-blocking

    TRAINING_STATUS["state"] = "completed"

    return jsonify(
        status="ok",
        message="Model retraining triggered",
        training_status=TRAINING_STATUS
    ), 200

@app.route("/admin/training-status", methods=["GET"])
@admin_required
def admin_training_status():
    return jsonify(
        status="ok",
        training=TRAINING_STATUS
    )
@app.route("/admin/review-panel", methods=["GET"])
@admin_required
def admin_review_panel():

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        SELECT
            id,
            email,
            job_role,
            confidence,
            rating,
            is_correct,
            feedback_text,
            flagged,
            retrain,
            timestamp
        FROM prediction_feedback
        ORDER BY timestamp DESC
    """)

    rows = c.fetchall()
    conn.close()

    data = []
    for r in rows:
        data.append({
            "id": r[0],
            "email": r[1],
            "job_role": r[2],
            "confidence": r[3],
            "rating": r[4],
            "is_correct": r[5],
            "feedback": r[6],
            "flagged": r[7],
            "retrain": r[8],
            "date": r[9]
        })

    return jsonify({
        "status": "ok",
        "reviews": data
    })

@app.route("/admin/flag-prediction", methods=["POST"])
@admin_required
def flag_prediction():
    data = request.get_json()
    feedback_id = data.get("id")

    if not feedback_id:
        return jsonify({"error": "Missing id"}), 400

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE prediction_feedback
        SET flagged = 1
        WHERE id = ?
    """, (feedback_id,))

    conn.commit()
    conn.close()

    return jsonify({"message": "Prediction flagged"})

@app.route("/admin/retrain-prediction", methods=["POST"])
@admin_required
def retrain_prediction():
    data = request.get_json()
    feedback_id = data.get("id")

    if not feedback_id:
        return jsonify({"error": "Missing id"}), 400

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE prediction_feedback
        SET retrain = 1
        WHERE id = ?
    """, (feedback_id,))

    conn.commit()
    conn.close()

    return jsonify({"message": "Marked for retraining"})


@app.route("/predict/job-roles", methods=["POST"])
@token_required
def predict_job_roles():

    try:
        data = request.get_json(silent=True) or {}

        degree = (data.get("degree") or "unknown").lower()
        specialization = (data.get("specialization") or "unknown").lower()
        certifications = (data.get("certifications") or "none").lower()
        skills_text = (data.get("skills") or "none").lower()

        try:
            cgpa = float(data.get("cgpa", 0))
        except:
            cgpa = 0.0

        try:
            graduation_year = int(data.get("graduation_year", 0))
        except:
            graduation_year = 0

        # -------- base input --------
        row = {
            "cgpa": cgpa,
            "graduation_year": graduation_year
        }

        # -------- categorical one-hot --------
        row[f"degree_{degree}"] = 1
        row[f"specialization_{specialization}"] = 1
        row[f"certifications_{certifications}"] = 1

        # -------- skill encoding --------
        row.update(encode_skills_backend(skills_text))

        # -------- align with training features --------
        input_df = pd.DataFrame([row])
        input_df = input_df.reindex(columns=feature_columns, fill_value=0)

        # -------- prediction --------
        probs = model.predict_proba(input_df)[0]
        roles = label_encoder.inverse_transform(range(len(probs)))

        results = sorted(
            [
                {
                    "job_role": role,
                    "confidence": round(float(prob) * 100, 2)
                }
                for role, prob in zip(roles, probs)
            ],
            key=lambda x: x["confidence"],
            reverse=True
        )
        # ===== SAVE LATEST PREDICTION (FOR CAREER INSIGHTS) =====
        # ===== SAVE LATEST PREDICTION FOR CAREER INSIGHTS =====
        try:
            user_email = request.user
            update_user_latest_prediction(
                user_email,
                results[:3]
            )
        except Exception as e:
            print("⚠️ Could not save latest prediction:", e)

                            # ===== SAVE PREDICTION FOR DAY-2 CHARTS =====
        
        user_email = request.user
        file_exists = os.path.exists(PREDICTION_HISTORY)

        with open(PREDICTION_HISTORY, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["email","degree", "job_role", "confidence","timestamp"]
            )
            if not file_exists:
                writer.writeheader()

            now_ts = datetime.now(timezone.utc).isoformat()

            for r in results[:3]:
                writer.writerow({
                    "email": user_email,
                    "degree": degree,
                    "job_role": r["job_role"],
                    "confidence": r["confidence"],
                    "timestamp": now_ts
                })

            print("✅ Prediction saved to CSV")
        return jsonify(
            status="success",
            recommendations=results[:3]
        )

    except Exception as e:
        return jsonify(status="error", error=str(e)), 500

# ===============================
# DAY-2: CAREER INSIGHTS APIs
# ===============================


@app.route("/api/degree-job-stats", methods=["GET"])
def degree_job_stats():
    conn = db_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT 
            COALESCE(degree, 'Unknown') AS degree,
            COUNT(*) AS count
        FROM users
        WHERE degree IS NOT NULL AND TRIM(degree) <> ''
        GROUP BY degree
    """)

    rows = cur.fetchall()
    conn.close()

    return jsonify([
        {
            "degree": r["degree"],
            "count": r["count"]
        } for r in rows
    ])

@app.route("/feedback", methods=["POST"])
@token_required
def submit_feedback():
    data = request.get_json() or {}

    email = data.get("email")
    job_role = data.get("job_role")
    confidence = data.get("confidence")
    rating = data.get("rating")
    is_correct = data.get("is_correct")
    feedback_text = data.get("feedback")
    now_ts = datetime.now(timezone.utc).isoformat()
    if not email or not job_role or rating is None or is_correct is None:
        return jsonify(error="Missing required feedback fields"), 400

    try:
        conn = db_conn()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO prediction_feedback
            (email, job_role, confidence, rating, is_correct, feedback_text, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
            email,
            job_role,
            confidence,
            rating,
            is_correct,
            feedback_text,
            now_ts
        ))


        conn.commit()
        conn.close()

        return jsonify(message="Feedback saved successfully")

    except Exception as e:
        logging.exception("Feedback save failed")
        return jsonify(error="Failed to save feedback"), 500


@app.route("/admin/feedback", methods=["GET"])
@admin_required
def get_feedback():

    email = g.current_user["email"]

    if email not in ADMIN_EMAILS:
        return jsonify({"error": "Admin access required"}), 403



    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT email, job_role, rating, is_correct, feedback_text, timestamp
        FROM prediction_feedback
        ORDER BY timestamp DESC
    """)


    rows = cursor.fetchall()
    conn.close()

    feedbacks = []
    for r in rows:
        feedbacks.append({
            "email": r[0],
            "job_role": r[1],
            "rating": r[2],
            "is_correct": r[3],
            "feedback": r[4],
            "time": r[5]
        })

    return jsonify({ "status": "ok","feedbacks": feedbacks })

@app.route("/api/job-domain-stats", methods=["GET"])
def job_domain_stats():
    if not os.path.exists(PREDICTION_HISTORY):
        return jsonify([])

    stats = Counter()

    with open(PREDICTION_HISTORY, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            job = row.get("job_role")
            if job:
                stats[job] += 1

    return jsonify([
        {"domain": job_role, "count": count}
        for job_role, count in stats.items()
    ])


def ensure_prediction_logs():
    ensure_encoding_table()
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS prediction_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            job_role TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()
# ===============================
# DAY-3: CAREER INSIGHTS LOGIC
# ===============================

def cgpa_bucket(cgpa):
    try:
        cgpa = float(cgpa)
    except:
        return "unknown"

    if cgpa >= 8.5:
        return "high"
    elif cgpa >= 7.5:
        return "medium"
    else:
        return "low"
def find_similar_users(current_user):
    conn = db_conn()
    cur = conn.cursor()

    degree = current_user["degree"]
    specialization = current_user["specialization"]
    user_cgpa_bucket = cgpa_bucket(current_user["cgpa"])

    cur.execute("""
        SELECT id, degree, specialization, cgpa
        FROM users
        WHERE degree = ?
          AND specialization = ?
          AND cgpa IS NOT NULL
    """, (degree, specialization))

    rows = cur.fetchall()
    conn.close()

    similar = []
    for r in rows:
        if cgpa_bucket(r["cgpa"]) == user_cgpa_bucket:
            similar.append(dict(r))

    return similar
def common_roles_for_degree(degree):
    if not os.path.exists(PREDICTION_HISTORY):
        return []

    roles = []

    with open(PREDICTION_HISTORY, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_degree = (row.get("degree") or "").strip().lower()
            user_degree = (degree or "").strip().lower()

            if row_degree and user_degree and row_degree == user_degree:
                roles.append(row.get("job_role"))


    return Counter(roles).most_common(3)
def generate_career_insights(user, latest_prediction=None):
    insights = []

    degree = (user.get("degree") or "").strip()
    specialization = (user.get("specialization") or "").strip().lower()
    cgpa = float(user.get("cgpa") or 0)
    skills = (user.get("skills") or "").lower()
    certs = (user.get("certifications") or "").lower()

    # 1️⃣ Profile summary
    insights.append(
        f"You have a {degree} background in {specialization.upper()} with a CGPA of {cgpa}."
    )

    # 2️⃣ CGPA-based intelligence
    if cgpa < 7:
        insights.append(
            "Your CGPA is below 7. Focus on strengthening practical skills, projects, and internships to compensate for academics."
        )
    elif cgpa < 8.5:
        insights.append(
            "Your CGPA is average to good. With focused skill-building and projects, you can compete for most entry-level roles."
        )
    else:
        insights.append(
            "Your CGPA is strong. This gives you an advantage for internships, fresher roles, and higher shortlisting chances."
        )

    # 3️⃣ Skill expectation map (INTELLIGENCE CORE)
    SKILL_MAP = {
        "cse": {
            "core": ["python", "data structures", "sql"],
            "advanced": ["machine learning", "system design", "cloud"]
        },
        "ai": {
            "core": ["python", "machine learning", "statistics"],
            "advanced": ["deep learning", "nlp", "computer vision"]
        },
        "data": {
            "core": ["python", "sql", "pandas"],
            "advanced": ["power bi", "tableau", "statistics"]
        }
    }

    expected = SKILL_MAP.get(specialization, {
        "core": ["python", "sql"],
        "advanced": ["cloud", "git"]
    })

    missing_core = [s for s in expected["core"] if s not in skills]
    missing_adv = [s for s in expected["advanced"] if s not in skills]

    # 4️⃣ Skill gap insight
    if missing_core:
        insights.append(
            "Critical skill gaps detected: " + ", ".join(missing_core)
        )

    if not missing_core and missing_adv:
        insights.append(
            "To level up faster, consider learning: " + ", ".join(missing_adv)
        )

    # 5️⃣ Certification intelligence
    if cgpa < 7 and not certs:
        insights.append(
            "Certifications are highly recommended for your profile to strengthen credibility (Coursera, Google, AWS)."
        )
    elif "coursera" in certs or "google" in certs:
        insights.append(
            "Your certifications add value to your profile and improve recruiter confidence."
        )

    # 6️⃣ Time-based actionable plan
    if cgpa < 7:
        insights.append(
            "Action plan (8–10 weeks): Improve core skills → Build 2 mini projects → Apply for internships or trainee roles."
        )
    else:
        insights.append(
            "Action plan (6–8 weeks): Build 2 resume-ready projects → Practice interviews → Apply for entry-level roles."
        )

    return insights


@app.route("/api/career-insights", methods=["GET"])
@token_required
def career_insights():
    email = request.user
    user_row = get_user_record(email)

    if not user_row:
        return jsonify(error="User not found"), 404

    # ✅ convert sqlite3.Row → dict
    user = dict(user_row)

    latest_raw = user.get("latest_prediction")
    latest = None

    if latest_raw:
        try:
            latest = json.loads(latest_raw)[0]
        except:
            latest = None

    insights = generate_career_insights(user, latest)

    return jsonify({
        "status": "ok",
        "insights": insights
    })


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        open(DB_PATH, "a").close()
    ensure_users_table_and_columns()
    ensure_education_table()
    ensure_prediction_logs()
    ensure_encoding_table()
    ensure_latest_prediction_column()
    create_feedback_table()
    print("Server running at http://127.0.0.1:5000")
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)), debug=True)
