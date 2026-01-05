# run_query.py
import sqlite3, sys, csv, argparse, json, os
print(">>> run_query.py is running")

parser = argparse.ArgumentParser()
parser.add_argument("sql", help="SQL query string (wrap with quotes)")
parser.add_argument("--db", default="users.db", help="Path to sqlite DB")
parser.add_argument("--csv", help="Optional output CSV filename")
args = parser.parse_args()

db_path = args.db
if not os.path.exists(db_path):
    print("DB not found:", db_path)
    sys.exit(2)

con = sqlite3.connect(db_path)
con.row_factory = sqlite3.Row
cur = con.cursor()
try:
    cur.execute(args.sql)
    rows = cur.fetchall()
    if not rows:
        print("No rows returned.")
    else:
        cols = rows[0].keys()
        print("Columns:", ", ".join(cols))
        for r in rows:
            d = dict(r)
            # pretty print JSON-like columns if possible
            for k,v in d.items():
                if isinstance(v, str) and (v.startswith("[") or v.startswith("{")):
                    try:
                        d[k] = json.loads(v)
                    except Exception:
                        pass
            print(d)
    if args.csv and rows:
        with open(args.csv,"w",newline="",encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            writer.writeheader()
            for r in rows:
                writer.writerow(dict(r))
        print("Saved CSV:", args.csv)
except Exception as e:
    print("SQL error:", e)
finally:
    con.close()
