# backend/remove_history_column.py
import sqlite3
import os
import shutil
import time

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, "users.db")

def backup_db(db_path):
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup_path = db_path + f".backup_{ts}"
    shutil.copy2(db_path, backup_path)
    return backup_path

def column_exists(conn, table, column):
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table});")
    cols = [r[1] for r in cur.fetchall()]
    return column in cols

def run_migration():
    if not os.path.exists(DB_PATH):
        print("Database not found at", DB_PATH)
        return

    conn = sqlite3.connect(DB_PATH)
    try:
        if not column_exists(conn, "users", "history"):
            print("No 'history' column found — nothing to do.")
            return

        # Backup original DB
        backup = backup_db(DB_PATH)
        print("Backup created at:", backup)

        # Create new table without 'history' column
        cur = conn.cursor()

        # gather current columns and print for info
        cur.execute("PRAGMA table_info(users);")
        cols = cur.fetchall()
        print("Existing columns:", [c[1] for c in cols])

        # create new users_new table with desired columns (no 'history')
        cur.execute("""CREATE TABLE IF NOT EXISTS users_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            password TEXT,
            name TEXT,
            degree TEXT,
            specialization TEXT,
            cgpa TEXT,
            certifications TEXT,
            graduation_year TEXT,
            picture TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );""")

        # copy data: use certifications if present, otherwise take history -> certifications
        # build select list using existing schema (if certifications absent, it will be NULL so we fallback to history)
        # We'll attempt to read both columns from original
        select_sql = """
        SELECT
            id, email, password, name, degree, specialization, cgpa,
            COALESCE(certifications, history) as certifications,
            graduation_year, picture, created_at
        FROM users;
        """
        cur.execute(select_sql)
        rows = cur.fetchall()

        insert_sql = """
        INSERT INTO users_new (id, email, password, name, degree, specialization, cgpa, certifications, graduation_year, picture, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        for r in rows:
            cur.execute(insert_sql, r)

        conn.commit()

        # drop old table and rename new
        cur.execute("DROP TABLE users;")
        cur.execute("ALTER TABLE users_new RENAME TO users;")
        conn.commit()

        print("Migration complete: 'history' column removed and data merged into 'certifications'.")
    finally:
        conn.close()

if __name__ == "__main__":
    run_migration()
