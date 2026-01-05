import requests, csv, os, json, time

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:5000")
LOGIN = BASE + "/login"
ENCODE = BASE + "/predict/encode"
INPUTV = BASE + "/predict/input-vector"

# change to your test user
CREDS = {"email":"you@example.com", "password":"yourpassword"}

profiles = [
  {"name":"A","payload":{"degree":"B.Tech","specialization":"CSE","certifications":"AWS, Azure","cgpa":"8.6","graduation_year":"2025","method":"onehot","save":True}},
  {"name":"B","payload":{"degree":"btech","specialization":"ai","certifications":"","cgpa":"","graduation_year":"2024","method":"label","save":True}},
  {"name":"C","payload":{"degree":"M.Sc","specialization":"quantum","certifications":"Kaggle","cgpa":"7.2","graduation_year":"2022","method":"onehot","save":True}},
  {"name":"D","payload":{"degree":"B.Tech","specialization":"CSE","certifications":"ML","cgpa":"8.4/10","graduation_year":"2023","method":"onehot","save":True}}
]

def login():
    r = requests.post(LOGIN, json=CREDS, timeout=10)
    r.raise_for_status()
    tok = r.json().get("token")
    if not tok:
        raise SystemExit("Login failed: no token")
    return tok

def run():
    token = login()
    headers = {"Authorization": f"Bearer {token}", "Content-Type":"application/json"}
    rows = []
    for p in profiles:
        name = p["name"]
        payload = p["payload"]
        t0 = time.time()
        # call /predict/input-vector (no auth) to compare
        iv = requests.post(INPUTV, json={k:v for k,v in payload.items() if k not in ("method","save")}).json()
        # call encode (auth) and save
        resp = requests.post(ENCODE, json=payload, headers=headers, timeout=15)
        d = resp.json()
        duration = round(time.time() - t0, 3)
        saved = bool(d.get("saved_id"))
        vector = d.get("vector")
        meta = d.get("meta")
        # basic checks
        ok_vector = isinstance(vector, list) and len(vector) > 0
        # check cgpa normalization inside vector (last two entries typically cgpa_norm, grad_year) depending on method
        cgpa_norm = None
        grad = None
        if ok_vector:
            cgpa_norm = vector[-2]
            grad = vector[-1]
        rows.append({
            "profile": name,
            "status_code": resp.status_code,
            "saved": saved,
            "vector_len": len(vector) if vector else 0,
            "cgpa_norm": cgpa_norm,
            "grad": grad,
            "duration_s": duration,
            "meta_keys_deg": ";".join(meta.get("degree_keys",[])) if meta else "",
            "meta_keys_spec": ";".join(meta.get("spec_keys",[])) if meta else "",
            "raw_payload": json.dumps(payload)
        })
        print(f"[{name}] status={resp.status_code} saved={saved} vec_len={len(vector) if vector else 0} cgpa_norm={cgpa_norm}")
    # write CSV
    with open("pipeline_test_report.csv","w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("Saved pipeline_test_report.csv")

if __name__ == "__main__":
    run()
