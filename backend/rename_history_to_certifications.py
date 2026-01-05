import sqlite3
import os

# You are running this script from the backend folder,
# so the DB file is in the same folder:
DB_PATH = "users.db"

print("Using DB at:", os.path.abspath(DB_PATH))

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# See current columns
cur.execute("PRAGMA table_info(users)")
cols = [row[1] for row in cur.fetchall()]
print("Current columns:", cols)

if "certifications" in cols:
    print("✅ Column already renamed to 'certifications'. Nothing to do.")
    conn.close()
    exit()

if "history" not in cols:
    print("❌ No 'history' column found. Nothing to rename.")
    conn.close()
    exit()

print("➡ Renaming 'history' column to 'certifications'...")

# 1. Create new table with certifications instead of history
cur.execute("""
CREATE TABLE users_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE,
    password TEXT,
    name TEXT,
    degree TEXT,
    specialization TEXT,
    cgpa TEXT,
    certifications TEXT,
    picture TEXT,
    graduation_year TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# 2. Copy data from old table mapping history -> certifications
cur.execute("""
INSERT INTO users_new (
    id, email, password, name, degree, specialization,
    cgpa, certifications, picture, graduation_year, created_at
)
SELECT
    id, email, password, name, degree, specialization,
    cgpa, history, picture, graduation_year, created_at
FROM users;
""")

# 3. Drop old table and rename new one
cur.execute("DROP TABLE users;")
cur.execute("ALTER TABLE users_new RENAME TO users;")

conn.commit()
conn.close()

print("✅ Migration completed. 'history' -> 'certifications'.")
