# sanity_test.py
import requests, sqlite3, time, uuid, os, json
from pprint import pprint

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000")
DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

def rand_email():
    uid = uuid.uuid4().hex[:8]
    return f"sanity_{uid}@example.com"

def signup(email, password="Testpass1!", name="Sanity Test"):
    url = f"{BASE_URL}/signup"
    body = {"email": email, "password": password, "name": name}
    r = requests.post(url, json=body)
    return r

def login(email, password="Testpass1!"):
    url = f"{BASE_URL}/login"
    r = requests.post(url, json={"email": email, "password": password})
    if r.ok:
        return r.json().get("token")
    else:
        return None, r

def add_education(token, payload):
    url = f"{BASE_URL}/education/add"
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.post(url, json=payload, headers=headers)
    return r

def predict_encode(token, payload):
    url = f"{BASE_URL}/predict/encode"
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.post(url, json=payload, headers=headers)
    return r

def admin_metrics(token):
    url = f"{BASE_URL}/admin/metrics"
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(url, headers=headers)
    return r

def read_db_latest_entries():
    if not os.path.exists(DB_PATH):
        print("DB not found at", DB_PATH)
        return
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    print("\n--- latest education rows (top 5) ---")
    try:
        cur.execute("SELECT id, user_id, degree, specialization, cgpa, graduation_year, certifications, form_time_seconds, processed, processed_at, created_at FROM education ORDER BY id DESC LIMIT 5")
        for r in cur.fetchall():
            print(dict(r))
    except Exception as e:
        print("education query failed:", e)

    print("\n--- latest encoding_store rows (top 5) ---")
    try:
        cur.execute("SELECT id, user_id, method, vector, meta, created_at FROM encoding_store ORDER BY id DESC LIMIT 5")
        for r in cur.fetchall():
            d = dict(r)
            # try to pretty parse JSON string columns
            try:
                d["vector"] = json.loads(d["vector"])
            except Exception:
                pass
            try:
                d["meta"] = json.loads(d["meta"])
            except Exception:
                pass
            print(d)
    except Exception as e:
        print("encoding_store query failed:", e)

    con.close()

def main():
    print("Sanity test starting. Ensure server is running at", BASE_URL)
    test_email = rand_email()
    pwd = "Testpass1!"

    print("\n1) Signup as test user:", test_email)
    r = signup(test_email, pwd)
    print("signup status:", r.status_code, r.text)

    time.sleep(0.4)

    print("\n2) Login")
    r = requests.post(f"{BASE_URL}/login", json={"email": test_email, "password": pwd})
    if r.ok:
        token = r.json().get("token")
        print("Login ok. Got token (len):", len(token or ""))
    else:
        print("Login failed:", r.status_code, r.text)
        return

    headers = {"Authorization": f"Bearer {token}"}

    print("\n3) Add education (form_time_seconds=3)")
    edu_payload = {
        "degree": "B.Tech",
        "specialization": "CSE",
        "cgpa": "8.4",
        "graduation_year": "2025",
        "certifications": "AWS, Azure",
        "form_time_seconds": 3
    }
    r = requests.post(f"{BASE_URL}/education/add", json=edu_payload, headers=headers)
    print("education/add status:", r.status_code, r.text)

    time.sleep(0.3)

    print("\n4) Call predict/encode with save=true")
    encode_payload = {
        "degree": "B.Tech",
        "specialization": "CSE",
        "certifications": "AWS, Azure",
        "cgpa": "8.4",
        "graduation_year": "2025",
        "method": "onehot",
        "save": True
    }
    r = requests.post(f"{BASE_URL}/predict/encode", json=encode_payload, headers=headers)
    print("predict/encode status:", r.status_code)
    try:
        pprint(r.json())
    except Exception:
        print("predict response text:", r.text)

    time.sleep(0.3)

    print("\n5) Optional: fetch admin metrics (if endpoint present)")
    r = requests.get(f"{BASE_URL}/admin/metrics", headers=headers)
    print("admin/metrics status:", r.status_code)
    try:
        pprint(r.json())
    except Exception:
        print("metrics text:", r.text)

    time.sleep(0.3)

    print("\n6) Read DB directly and print latest entries")
    read_db_latest_entries()

    print("\nSanity test complete.")

if __name__ == "__main__":
    main()
