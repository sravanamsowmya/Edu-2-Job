# fix_users_db.py
import sqlite3
import os
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

def get_columns(conn):
    cur = conn.execute("PRAGMA table_info(users);")
    return [row[1] for row in cur.fetchall()]  # row[1] is column name

def add_column(conn, col_def):
    # col_def should be like "certifications TEXT"
    cur = conn.cursor()
    print(f"Adding column: {col_def}")
    cur.execute(f"ALTER TABLE users ADD COLUMN {col_def};")
    conn.commit()

def copy_history_to_certifications(conn):
    cur = conn.cursor()
    # Only copy where certifications is NULL or empty
    print("Copying data from 'history' -> 'certifications' where needed ...")
    cur.execute("""
        UPDATE users
        SET certifications = history
        WHERE (certifications IS NULL OR TRIM(certifications) = '')
          AND (history IS NOT NULL AND TRIM(history) <> '');
    """)
    affected = cur.rowcount
    conn.commit()
    print(f"Rows updated: {affected}")

def print_schema(conn):
    print("\nFinal table schema (PRAGMA table_info(users)):")
    cur = conn.execute("PRAGMA table_info(users);")
    for row in cur.fetchall():
        cid, name, coltype, notnull, dflt_value, pk = row
        print(f"  - {name} ({coltype})  notnull={notnull}  pk={pk}  default={dflt_value}")

def main():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: DB file not found at: {DB_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH, timeout=10)
    try:
        cols = get_columns(conn)
        print("Existing columns:", cols)

        # Add certifications if missing
        if "certifications" not in cols:
            try:
                add_column(conn, "certifications TEXT")
            except sqlite3.OperationalError as e:
                print("Failed to add 'certifications' column:", e)
        else:
            print("'certifications' column already exists")

        # Add graduation_year if missing
        if "graduation_year" not in cols:
            try:
                # store as TEXT to be flexible (you may prefer INTEGER)
                add_column(conn, "graduation_year TEXT")
            except sqlite3.OperationalError as e:
                print("Failed to add 'graduation_year' column:", e)
        else:
            print("'graduation_year' column already exists")

        # Re-fetch columns after potential ALTERs
        cols = get_columns(conn)
        print("Columns after ALTER (re-check):", cols)

        # If history exists and certifications exists, copy data
        if "history" in cols and "certifications" in cols:
            copy_history_to_certifications(conn)
        else:
            print("Skipping copy: 'history' or 'certifications' column missing")

        print_schema(conn)
        print("\nDone. Restart your Flask app and try updating profile from the frontend.")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
