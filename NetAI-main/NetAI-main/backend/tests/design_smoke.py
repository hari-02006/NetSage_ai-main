"""Design-system smoke: full intake -> diagnose -> review on the live server, then page checks."""
import json
import urllib.request

B = "http://127.0.0.1:8000/api"


def call(method, path, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(B + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())
    except Exception as ex:
        return "EXC", str(ex)


def login():
    st, b = call("POST", "/auth/login", {"email": "reviewer@netsage.local", "password": "DemoPass123"})
    if st != 200:
        return None
    return b


tok = login()
if not tok:
    st, b = call("POST", "/auth/signup", {"email": "reviewer@netsage.local", "password": "DemoPass123", "name": "Reviewer"})
    tok = b
print("auth token:", bool(tok))
H = {"Authorization": f"Bearer {tok['token']}"}

st, s = call("POST", "/intake/start", headers=H)
cid = s["case_id"]
print("intake start ->", st, cid[:8])
for q in (
    "Switch SW1 loses its trunk link to SW2 every few minutes during high traffic, dropping inter-VLAN traffic for users on VLAN 20.",
    "SW1 Gig0/1 connects to SW2 Gig0/1 as an 802.1Q trunk; both switches run default STP with rapid PVST.",
    "SW1# show interfaces trunk\\tPort Mode Encapsulation Status\\tGig0/1 on trunking; SW1# show spanning-tree summary reports port cost changes and role flaps.",
):
    st, r = call("POST", f"/intake/{cid}/messages", {"content": q}, headers=H)
print("intake complete -> done:", r.get("done"))

st, r = call("POST", f"/cases/{cid}/diagnose", headers=H)
print("diagnose ->", st, "| root_cause:", r.get("diagnosis", {}).get("root_cause", "")[:48])

s, d = call("GET", f"/cases/{cid}", headers=H)
diag = d["diagnoses"][0]
st, rv = call("POST", f"/diagnoses/{diag['id']}/review",
              {"decision": "accept", "reviewer_comment": "smoke review"}, headers=H)
print("review ->", st)

import urllib.parse
pages = ["/login", "/signup", "/", "/dashboard", f"/cases/{cid}", f"/intake/{cid}"]
for p in pages:
    try:
        with urllib.request.urlopen("http://127.0.0.1:3000" + p, timeout=20) as resp:
            print(f"GET {p:34} -> {resp.status}")
    except urllib.error.HTTPError as e:
        print(f"GET {p:34} -> {e.code}")
    except Exception as ex:
        print(f"GET {p:34} -> EXC {ex}")