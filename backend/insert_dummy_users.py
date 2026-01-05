import sqlite3
import os

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "users.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

dummy_users = [
    (
        "dummy1@mail.com",
        "B.Tech",
        "CSE",
        "8.1",
        "Python, SQL, Pandas, NumPy",
        "Google Data Analytics"
    ),
    (
        "dummy2@mail.com",
        "B.Tech",
        "CSE",
        "8.3",
        "Python, Machine Learning, Pandas",
        "AWS Cloud Practitioner"
    ),
    (
        "dummy3@mail.com",
        "B.Tech",
        "CSE",
        "7.9",
        "SQL, Excel, Power BI",
        "IBM Data Analyst"
    )
]

for u in dummy_users:
    cur.execute("""
        INSERT OR IGNORE INTO users
        (email, degree, specialization, cgpa, skills, certifications)
        VALUES (?, ?, ?, ?, ?, ?)
    """, u)

conn.commit()
conn.close()

print("✅ Dummy users inserted successfully")
