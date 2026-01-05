import sqlite3

DB_PATH = "users.db"

dummy_users = [
    ("user1@test.com", "User One", "BTech", "CSE", "8.2", "python, machine learning, sql", "AWS"),
    ("user2@test.com", "User Two", "BTech", "ECE", "7.8", "java, spring, backend", "Oracle"),
    ("user3@test.com", "User Three", "MTech", "AI", "8.9", "deep learning, python, data analysis", "IBM"),
    ("user4@test.com", "User Four", "BSc", "Data Science", "7.5", "pandas, numpy, data visualization", "Google Cloud"),
    ("user5@test.com", "User Five", "BTech", "IT", "8.0", "aws, devops, docker, cloud", "AWS")
]

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

for u in dummy_users:
    cur.execute("""
        INSERT OR IGNORE INTO users
        (email, name, degree, specialization, cgpa, skills, certifications)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, u)

conn.commit()
conn.close()

print("✅ Dummy users inserted successfully")
