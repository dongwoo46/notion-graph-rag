"""Extended A/B comparison — fills gaps left by the two guides. Resilient:
each test is isolated; every request uses a fresh connection (no keep-alive
reuse) so one app crash/disconnect cannot abort the run.

Covers: contract divergence (naive/past time), naive<->aware mixing safety,
distributed-slot concurrency (no false 409), C3 (concurrent create+delete),
I2 referential integrity, wrong-method handling, sequential latency.
"""
import os, json, time, statistics, concurrent.futures as cf
import httpx

BASE = os.environ["BASE"]
NAME = os.environ.get("NAME", BASE)

def req(method, path, **kw):
    """One-shot request, fresh connection, never raises — returns (status, json|None)."""
    try:
        with httpx.Client(timeout=20) as c:
            r = c.request(method, f"{BASE}{path}", **kw)
            try: body = r.json()
            except Exception: body = None
            return r.status_code, body
    except Exception as e:
        return f"ERR:{type(e).__name__}", None

def post(p): return req("POST", "/bookings", json=p)
def naive(h): return f"2026-12-10T{h:02d}:00:00"
def aware(h): return f"2026-12-10T{h:02d}:00:00+00:00"

out = {"name": NAME, "base": BASE}

# ---------- X1: naive datetime accepted? ----------
s,b = post({"room_id":1,"title":"naive","organizer":"x","start_time":naive(10),"end_time":naive(11)})
out["X1_naive_datetime"] = {"status": s, "verdict": "accepts naive" if s==201 else f"rejects ({s})"}
if s==201 and b: req("DELETE", f"/bookings/{b['id']}")

# ---------- X2: past booking accepted? (try aware + naive) ----------
sa,ba = post({"room_id":1,"title":"past","organizer":"x","start_time":"2020-01-01T10:00:00+00:00","end_time":"2020-01-01T11:00:00+00:00"})
if sa==201 and ba: req("DELETE", f"/bookings/{ba['id']}")
sn,bn = post({"room_id":1,"title":"past","organizer":"x","start_time":"2020-01-01T10:00:00","end_time":"2020-01-01T11:00:00"})
if sn==201 and bn: req("DELETE", f"/bookings/{bn['id']}")
accepts_past = (sa==201 or sn==201)
out["X2_past_booking"] = {"aware":sa,"naive":sn,"verdict":"accepts past booking" if accepts_past else f"rejects past (a={sa},n={sn})"}

# ---------- X1b: naive<->aware MIXING safety (room 4? use room1, clean) ----------
# create AWARE booking, then post overlapping NAIVE booking -> does conflict-compare survive?
s1,b1 = post({"room_id":1,"title":"aw","organizer":"x","start_time":aware(15),"end_time":aware(16)})
s2,_  = post({"room_id":1,"title":"nv","organizer":"x","start_time":naive(15),"end_time":naive(16)})
out["X1b_mix_naive_aware"] = {"aware_create":s1,"then_naive_overlap":s2,
    "verdict": ("rejects naive up front (no mixing)" if s2==422
                else "5xx — naive/aware compare crash" if (isinstance(s2,int) and s2>=500) or str(s2).startswith("ERR")
                else f"handled ({s2})")}
if s1==201 and b1: req("DELETE", f"/bookings/{b1['id']}")
# drain room1
_,lst = req("GET","/bookings",params={"room_id":1})
for x in (lst or []): req("DELETE", f"/bookings/{x['id']}")

# choose a safe time format for the rest
USE_AWARE = (out["X1_naive_datetime"]["status"] != 201)
def t(h): return aware(h) if USE_AWARE else naive(h)
def bk(room,h1,h2,title="m"): return {"room_id":room,"title":title,"organizer":"x","start_time":t(h1),"end_time":t(h2)}

# ---------- X3: distributed-slot concurrency — 12 distinct slots must ALL 201 ----------
slots = [(h,h+1) for h in range(6,18)]
def make(slot):
    s,_ = post(bk(2,slot[0],slot[1])); return s
with cf.ThreadPoolExecutor(max_workers=12) as ex:
    codes = list(ex.map(make, slots))
out["X3_distinct_slots_concurrent"] = {"n":len(slots),"201":codes.count(201),
    "non201":[c for c in codes if c!=201],
    "verdict":"all created (no false conflict)" if codes.count(201)==len(slots) else "FALSE CONFLICT/ERR"}

# ---------- X4: concurrent create + delete consistency (no 5xx) ----------
rounds=20; errs=0
for i in range(rounds):
    s,b = post(bk(3,9,10,title=f"seed{i}"))
    if s!=201 or not b: continue
    bid=b["id"]
    def d(): return req("DELETE", f"/bookings/{bid}")[0]
    def p(): return post(bk(3,9,10,title=f"race{i}"))[0]
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        rd=ex.submit(d); rp=ex.submit(p); a,c=rd.result(),rp.result()
    for code in (a,c):
        if (isinstance(code,int) and code>=500) or str(code).startswith("ERR"): errs+=1
    _,l = req("GET","/bookings",params={"room_id":3})
    for x in (l or []): req("DELETE", f"/bookings/{x['id']}")
out["X4_create_delete_race"] = {"rounds":rounds,"5xx_or_err":errs,
    "verdict":"no server errors" if errs==0 else f"{errs} errors"}

# ---------- X5: referential integrity ----------
for h in (12,13,14): post(bk(1,h,h+1,title=f"ri{h}"))
_,rj = req("GET","/rooms"); rooms={r["id"] for r in (rj or [])}
_,bj = req("GET","/bookings"); bks=bj or []
orphans=[b["id"] for b in bks if b["room_id"] not in rooms]
out["X5_referential_integrity"]={"bookings":len(bks),"rooms":sorted(rooms),"orphans":orphans,
    "verdict":"all valid" if not orphans else f"{len(orphans)} orphans"}

# ---------- X6: wrong-method / unknown route ----------
out["X6_method_route"]={
    "PUT /bookings": req("PUT","/bookings",json=bk(1,22,23))[0],
    "PATCH /rooms/1": req("PATCH","/rooms/1")[0],
    "GET /bookings/1": req("GET","/bookings/1")[0],
    "DELETE /rooms/1": req("DELETE","/rooms/1")[0],
}

# ---------- X7: sequential latency (100 distinct-slot POSTs) ----------
def tm(i):
    mm=i%60; hh=(i//60)%24; dd=(i//1440)%27+1
    return f"2027-02-{dd:02d}T{hh:02d}:{mm:02d}:00" + ("+00:00" if USE_AWARE else "")
lat=[]; created=0; N=100
for i in range(N):
    p={"room_id":1,"title":"bench","organizer":"x","start_time":tm(i*2),"end_time":tm(i*2+1)}
    t0=time.perf_counter(); s,_=post(p); lat.append((time.perf_counter()-t0)*1000)
    if s==201: created+=1
lat.sort()
out["X7_latency_ms"]={"n":N,"created":created,"p50":round(statistics.median(lat),2),
    "p95":round(lat[int(0.95*N)-1],2),"mean":round(statistics.mean(lat),2)}

print(json.dumps(out, ensure_ascii=False, indent=2))
