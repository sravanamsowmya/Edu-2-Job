# backend/create_education_table.py
import sqlite3, os
BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, "users.db")

sql = """
CREATE TABLE IF NOT EXISTS education (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  degree TEXT NOT NULL,
  specialization TEXT NOT NULL,
  cgpa REAL,
  graduation_year INTEGER,
  certifications TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(user_id) REFERENCES users(id)
);
"""

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.executescript(sql)
conn.commit()
conn.close()
print("education table ensured")
