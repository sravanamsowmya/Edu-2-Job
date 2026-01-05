import sqlite3, os
DB = os.path.join(os.path.dirname(__file__), "users.db")
conn = sqlite3.connect(DB)
cur = conn.cursor()
cur.execute("PRAGMA table_info(users);")
rows = cur.fetchall()
print(rows)
conn.close()
