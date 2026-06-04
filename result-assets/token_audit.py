"""개발 토큰 + 소요시간 감사 (정직한 집계).

- 입력 합계는 raw_input + cache_creation 만(=실제 신규 처리분). cache_read 는 별도 표기(재읽기, 1/10 단가, 합산 시 과대계상).
- 출력 토큰 = 가장 정직한 생성비용 신호.
- 소요시간 = 세션별 (마지막-처음). 세션 내 활성시간 합으로 'active dev time' 근사(세션 간 idle 제외).
- 앱 귀속 = 메인 트랜스크립트의 편집 경로 신호(서브에이전트 위임분은 sidechain 이라 약함 → 근사).
"""
import os, json, glob, collections, datetime as dt

HOME=os.path.expanduser("~")
DIRS=[f"{HOME}/.claude/projects/-Users-dongwoo-Desktop-notion-graph-rag",
      f"{HOME}/.claude/projects/-Users-dongwoo-Desktop-notion-graph-rag-test-harness-devkit",
      f"{HOME}/.claude/projects/-Users-dongwoo-Desktop-paper-trading"]

def parse(ts):
    try: return dt.datetime.fromisoformat(ts.replace("Z","+00:00"))
    except: return None

def paths_in(x,acc):
    if isinstance(x,dict):
        for k,v in x.items():
            if k in ("file_path","path","command","notebook_path") and isinstance(v,str): acc.append(v)
            else: paths_in(v,acc)
    elif isinstance(x,list):
        for v in x: paths_in(v,acc)

S=[]
for D in DIRS:
    for f in glob.glob(f"{D}/*.jsonl"):
        inp=out=cre=red=turns=mine=dev=0; ts0=ts1=None
        with open(f) as fh:
            for line in fh:
                try: d=json.loads(line)
                except: continue
                t=parse(d.get("timestamp",""))
                if t: ts0=ts0 or t; ts1=t
                m=d.get("message",{})
                if isinstance(m,dict) and m.get("usage"):
                    u=m["usage"]; turns+=1
                    inp+=u.get("input_tokens",0); out+=u.get("output_tokens",0)
                    cre+=u.get("cache_creation_input_tokens",0); red+=u.get("cache_read_input_tokens",0)
                    acc=[]; paths_in(m,acc)
                    for p in acc:
                        if "test-harness/mine" in p: mine+=1
                        elif "test-harness/devkit" in p: dev+=1
        dur=(ts1-ts0).total_seconds()/60 if ts0 and ts1 else 0
        S.append(dict(f=os.path.basename(f)[:8],dir=os.path.basename(D),turns=turns,
            new_input=inp+cre, cache_read=red, out=out, mine=mine, dev=dev,
            t0=ts0,t1=ts1,dur=dur))
S.sort(key=lambda s:s["t0"] or dt.datetime.min.replace(tzinfo=dt.timezone.utc))

def era(s):
    return "harness-B(paper-trading 06-02)" if "paper-trading" in s["dir"] else "06-04 (apps+devkit적응+비교)"

print(f"{'sess':9}{'dir':14}{'turns':>6}{'new_in':>11}{'cache_rd':>12}{'out':>9}{'dur(m)':>8}  span  attrib")
for s in S:
    tag="mine" if s["mine"]>s["dev"] else ("devkit" if s["dev"]>s["mine"] else "·")
    sp=f'{s["t0"].strftime("%m-%d %H:%M")}→{s["t1"].strftime("%H:%M")}' if s["t0"] else "?"
    print(f'{s["f"]:9}{s["dir"][-14:]:14}{s["turns"]:6}{s["new_input"]:11,}{s["cache_read"]:12,}{s["out"]:9,}{s["dur"]:8.0f}  {sp}  [{tag}]')

print("\n=== ERA 합계 ===")
by=collections.defaultdict(lambda:collections.Counter())
for s in S:
    e=era(s)
    by[e]["turns"]+=s["turns"]; by[e]["new_input"]+=s["new_input"]; by[e]["cache_read"]+=s["cache_read"]
    by[e]["out"]+=s["out"]; by[e]["dur"]+=s["dur"]
for e,c in by.items():
    print(f'{e}: turns={c["turns"]:,}  new_input={c["new_input"]:,}  cache_read={c["cache_read"]:,}  out={c["out"]:,}  active≈{c["dur"]:.0f}분({c["dur"]/60:.1f}h)')

tot=collections.Counter()
for s in S:
    for k in ("turns","new_input","cache_read","out","dur"): tot[k]+=s[k]
print(f'\n전체: turns={tot["turns"]:,}  new_input={tot["new_input"]:,}  cache_read={tot["cache_read"]:,}  out={tot["out"]:,}  active≈{tot["dur"]:.0f}분({tot["dur"]/60:.1f}h)')
