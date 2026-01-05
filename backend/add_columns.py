# add_columns.py
import sqlite3, os, json

DB = "users.db"

def column_exists(cur, table, column):
    cur.execute("PRAGMA table_info(%s)" % table)
    cols = [r[1] for r in cur.fetchall()]  # second field is column name
    return column in cols

def main():
    if not os.path.exists(DB):
        print("DB not found:", DB)
        return

    con = sqlite3.connect(DB)
    cur = con.cursor()

    # columns we want to ensure exist
    to_add = [
        ("education", "processed", "INTEGER DEFAULT 0"),
        ("education", "processed_at", "TEXT DEFAULT NULL"),
        ("education", "form_time_seconds", "REAL DEFAULT NULL")
    ]

    for table, col, definition in to_add:
        if column_exists(cur, table, col):
            print(f"Column {table}.{col} already exists — skipping")
        else:
            sql = f"ALTER TABLE {table} ADD COLUMN {col} {definition};"
            try:
                cur.execute(sql)
                print(f"Added column {table}.{col}")
            except Exception as e:
                print(f"Failed to add {table}.{col}: {e}")

    con.commit()

    # show final schema for education
    cur.execute("PRAGMA table_info(education)")
    rows = cur.fetchall()
    print("\neducation table schema:")
    for r in rows:
        print(r)
    con.close()

if __name__ == "__main__":
    main()
