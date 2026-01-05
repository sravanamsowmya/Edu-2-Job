import sqlite3
import json
from pprint import pprint

DB_PATH = "users.db"  # adjust path if needed

def query(sql, params=()):
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    con.close()
    return rows

print("=== latest education rows ===")
for r in query("SELECT * FROM education ORDER BY id DESC LIMIT 10"):
    pprint(dict(r))

print("\n=== latest encoding_store rows (parsed vector) ===")
for r in query("SELECT id, user_id, method, vector, created_at FROM encoding_store ORDER BY id DESC LIMIT 10"):
    row = dict(r)
    vec = row.get("vector")
    try:
        parsed = json.loads(vec) if vec else vec
    except Exception:
        parsed = vec  # maybe already string / not JSON
    row["vector_parsed"] = parsed
    pprint(row)

print("\n=== sample users ===")
for r in query("SELECT id, email, name, degree, specialization, cgpa, graduation_year FROM users LIMIT 10"):
    pprint(dict(r))
