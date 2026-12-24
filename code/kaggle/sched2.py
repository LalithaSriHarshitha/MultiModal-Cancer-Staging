"""Generic Kaggle runner. usage: TA=.. TC=.. TE=.. python sched2.py spec.json OUTDIR
spec: {"your_kaggle_username": {"tok": "TA", "active": ["swp1"], "queue": ["x"]}, ...}
On COMPLETE: download output to OUTDIR/mmfl-<name>-<owner>, start next queued; ERROR: retry once then skip. Tokens only from env."""
import json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(ROOT, ".venv", "bin", "kaggle")
spec = json.load(open(sys.argv[1])); OUT = os.path.join(ROOT, sys.argv[2]); LOG = os.path.join(ROOT, f"sched_{sys.argv[2]}.log")
def log(m):
    l = time.strftime("%H:%M:%S ") + m; print(l, flush=True); open(LOG, "a").write(l + "\n")
def kg(o, *a):
    e = dict(os.environ, KAGGLE_API_TOKEN=os.environ[spec[o]["tok"]])
    return (lambda r: (r.stdout + r.stderr).strip())(subprocess.run([K, *a], capture_output=True, text=True, env=e, timeout=300, cwd=ROOT))
def status(o, n):
    t = kg(o, "kernels", "status", f"{o}/mmfl-{n}").split("status")[-1]
    return next((s for s in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED") if s in t), "UNKNOWN")
def push(o, n):
    ok = "successfully pushed" in kg(o, "kernels", "push", "-p", os.path.join(ROOT, f"kaggle_kernel_{n}_{o}")); log(f"push {o}/{n} {'ok' if ok else 'FAILED'}"); return ok
def collect(o, n):
    d = os.path.join(OUT, f"mmfl-{n}-{o}"); os.makedirs(d, exist_ok=True); kg(o, "kernels", "output", f"{o}/mmfl-{n}", "-p", d)
st = {o: dict(active={n: 0 for n in v["active"]}, queue=list(v.get("queue", []))) for o, v in spec.items()}
t0 = time.time(); log("start " + json.dumps({o: list(s["active"]) for o, s in st.items()}))
while time.time() - t0 < 11 * 3600:
    for o, s in st.items():
        for n in list(s["active"]):
            r = status(o, n)
            if r == "COMPLETE":
                collect(o, n); log(f"COMPLETE {o}/{n}"); del s["active"][n]
            elif r in ("ERROR", "CANCEL"):
                if s["active"][n] < 1 and push(o, n): s["active"][n] += 1; log(f"ERROR {o}/{n} -> retried")
                else: collect(o, n); log(f"FAILED {o}/{n}"); del s["active"][n]
        while len(s["active"]) < 2 and s["queue"]:
            n = s["queue"][0]
            if push(o, n): s["queue"].pop(0); s["active"][n] = 0
            else: break
    if not any(s["active"] or s["queue"] for s in st.values()): log("ALL DONE"); break
    time.sleep(120)
