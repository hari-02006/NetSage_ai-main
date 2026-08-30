"""Step-4 re-test + intake happy path over real HTTP."""
import json
import urllib.request

B = "http://127.0.0.1:8000"


def raw(method, path, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(B + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def load_token():
    s, b = raw("POST", "/api/auth/login", {"email": "reviewer@netsage.local", "password": "DemoPass123"})
    if s == 200:
        print("session: existing reviewer")
        return json.loads(b)["token"]
    s, b = raw("POST", "/api/auth/signup", {"email": "reviewer@netsage.local", "password": "DemoPass123", "name": "Reviewer"})
    print("session: signed up reviewer")
    return json.loads(b)["token"]


TOKEN = load_token()
H = {"Authorization": f"Bearer {TOKEN}"}


def call(method, path, body=None):
    return raw(method, path, body, H)


def send(cid, t):
    _, b = call("POST", f"/api/intake/{cid}/messages", {"content": t})
    return json.loads(b)


s, b = call("POST", "/api/intake/start")
cid = json.loads(b)["case_id"]

print("=== STEP 4: the exact garbage case ===")
for t in ("bhjkl", "kljs[gksJgjpja"):
    r = send(cid, t)
    print(f"  {t!r} -> blocked:", not r["done"], "|", r["messages"][-1]["content"][:72])
r = send(cid, "just fix it for me")
print("  off-flow -> blocked:", not r["done"], "|", r["messages"][-1]["content"][:60])
r = send(cid, "PC can ping the gateway but cannot reach the file server on subnet 192.168.20.0.")
print("  symptom   ->", "accepted" if not r["done"] else "done")
r = send(cid, "Single core router R1 with two access switches, all hosts inside VLAN 20.")
print("  topology  ->", "accepted" if not r["done"] else "done")
r = send(cid, "R1# show ip route\n192.168.20.0/24 is absent from the routing table; only 192.168.10.0/24 shown.")
print("  show      -> done:", r["done"])

print("\n=== never an AI diagnosis on garbage ===")
_, b = call("GET", f"/api/cases/{cid}")
d = json.loads(b)
print("  diagnoses for intake case:", len(d["diagnoses"]), "(correct: 0 until console runs it)")
print("  symptom stored:", d["symptom"][:44])
print("  title:", d["title"])
print("  transcript role order:", [m["role"] for m in d.get("intake", [])] if False else "(messages live in /intake GET)")

_, b = call("GET", f"/api/intake/{cid}/messages")
msgs = json.loads(b)["messages"]
print("  persisted transcript:", [m["role"] for m in msgs[-8:]])