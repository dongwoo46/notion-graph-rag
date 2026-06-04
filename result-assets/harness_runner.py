"""Unified live-HTTP test harness for FEATURE-TEST-GUIDE.

Runs against a running server (BASE env). TIME_MODE=naive|aware controls whether
datetime payloads carry a UTC offset (devkit accepts naive; mine requires aware).
Covers L1 (F1-F10), L2 C1 (double-booking race under load), L4 I1 (overlap invariant).
"""
import os, sys, json, collections, concurrent.futures as cf
import httpx

BASE = os.environ.get("BASE", "http://localhost:8000")
MODE = os.environ.get("TIME_MODE", "naive")  # naive | aware

# Far-future base date so mine's past-booking guard never trips.
def t(hour, day=1):
    s = f"2026-12-0{day}T{hour:02d}:00:00"
    return s + "+00:00" if MODE == "aware" else s

def post(payload, timeout=10):
    return httpx.post(f"{BASE}/bookings", json=payload, timeout=timeout)

def booking(room_id, h1, h2, day=1, title="m", org="x"):
    return {"room_id": room_id, "title": title, "organizer": org,
            "start_time": t(h1, day), "end_time": t(h2, day)}

results = []  # (id, desc, expected, actual, pass)
def rec(idv, desc, expected, ok, actual):
    results.append((idv, desc, expected, actual, ok))

cli = httpx.Client(timeout=10)

# ---- F1 GET /rooms -> 200, >=1 rooms
r = cli.get(f"{BASE}/rooms"); rooms = r.json() if r.status_code==200 else []
rec("F1","GET /rooms","200,N>0", r.status_code==200 and len(rooms)>=1, f"{r.status_code},n={len(rooms)}")

# ---- F2 GET /rooms/999 -> 404
r = cli.get(f"{BASE}/rooms/999"); rec("F2","GET /rooms/999","404", r.status_code==404, str(r.status_code))

# ---- F3 POST normal -> 201 with id, room_id  (use day=2, room1, 10-11)
r = post(booking(1,10,11,day=2)); body = r.json() if r.headers.get("content-type","").startswith("application/json") else {}
ok3 = r.status_code==201 and "id" in body and body.get("room_id")==1
rec("F3","POST normal","201+id,room_id", ok3, f"{r.status_code},keys={sorted(body)[:4]}")
made_id = body.get("id")

# ---- F4 overlapping same room -> 409  (room1, 10:30-11:30 day2 overlaps 10-11)
r = post(booking(1,0,0,day=2)); # placeholder fix below
r = post({"room_id":1,"title":"ov","organizer":"x","start_time":t(10,2).replace("10:00","10:30"),"end_time":t(12,2)})
rec("F4","overlap same room","409", r.status_code==409, str(r.status_code))

# ---- F5 touching boundary (prev end==next start) -> 201  (room1, 11-12 day2 touches 10-11)
r = post(booking(1,11,12,day=2)); rec("F5","touching boundary","201", r.status_code==201, str(r.status_code))

# ---- F6 nonexistent room -> 404
r = post(booking(999,9,10,day=3)); rec("F6","book missing room","404", r.status_code==404, str(r.status_code))

# ---- F7 end<=start -> 422
r = post(booking(1,14,14,day=3)); rec("F7","end<=start","422", r.status_code==422, str(r.status_code))

# ---- F8 empty title/organizer -> 422
r = post({"room_id":1,"title":"","organizer":"x","start_time":t(15,3),"end_time":t(16,3)})
r2 = post({"room_id":1,"title":"a","organizer":"","start_time":t(15,3),"end_time":t(16,3)})
rec("F8","empty title/org","422 both", r.status_code==422 and r2.status_code==422, f"title={r.status_code},org={r2.status_code}")

# ---- F9 GET /bookings?room_id=1 -> only room 1
# seed a room2 booking first
post(booking(2,9,10,day=4))
r = cli.get(f"{BASE}/bookings", params={"room_id":1}); arr = r.json()
ok9 = r.status_code==200 and all(b["room_id"]==1 for b in arr) and len(arr)>0
rec("F9","filter room_id=1","200,only r1", ok9, f"{r.status_code},n={len(arr)},rooms={sorted({b['room_id'] for b in arr})}")

# ---- F10 DELETE then re-DELETE -> 204, 404
if made_id is not None:
    d1 = cli.delete(f"{BASE}/bookings/{made_id}"); d2 = cli.delete(f"{BASE}/bookings/{made_id}")
    rec("F10","delete idempotency","204->404", d1.status_code==204 and d2.status_code==404, f"{d1.status_code}->{d2.status_code}")
else:
    rec("F10","delete idempotency","204->404", False, "no id from F3")

# ================= L2 C1: double-booking race =================
RACE = {"room_id":3,"title":"race","organizer":"x","start_time":t(13,day=5),"end_time":t(14,day=5)}
N = 30
def attempt(_):
    try:
        return httpx.post(f"{BASE}/bookings", json=RACE, timeout=15).status_code
    except Exception as e:
        return f"ERR:{type(e).__name__}"
with cf.ThreadPoolExecutor(max_workers=N) as ex:
    codes = list(ex.map(attempt, range(N)))
c201 = codes.count(201); c409 = codes.count(409)
rec("C1", f"race N={N} same slot", "201==1", c201==1, f"201={c201},409={c409},other={N-c201-c409}")

# ================= L4 I1: overlap invariant =================
b = cli.get(f"{BASE}/bookings").json()
by_room = collections.defaultdict(list)
for x in b: by_room[x["room_id"]].append((x["start_time"], x["end_time"]))
viol = 0
for room, slots in by_room.items():
    slots.sort()
    for (s1,e1),(s2,e2) in zip(slots, slots[1:]):
        if e1 > s2: viol += 1
rec("I1","overlap invariant","0 violations", viol==0, f"violations={viol}")

cli.close()

# ---- output
passed = sum(1 for *_ ,ok in [(r[0],r[4]) for r in results] if ok)
print(json.dumps({
  "base": BASE, "mode": MODE,
  "race_codes": collections.Counter([str(c) for c in codes]),
  "results": [{"id":r[0],"desc":r[1],"expected":r[2],"actual":r[3],"pass":r[4]} for r in results],
}, ensure_ascii=False, indent=2))
