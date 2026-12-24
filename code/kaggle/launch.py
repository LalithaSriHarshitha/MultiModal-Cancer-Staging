"""Build and push one job-list notebook.  usage: TOKEN=... python launch.py NAME OWNER DATASET_SLUG
NAME  = jobs_<NAME>.json (e.g. v4T_dgb-binary);  DATASET_SLUG = e.g. mmfl-data-v3 (must already exist under OWNER).
The kernel is named mmfl-<NAME with '_' -> '-'>; the token is read from the TOKEN environment variable only."""
import json, os, subprocess, sys
name, owner, ds = sys.argv[1:4]
kn = name.replace("_", "-")
subprocess.run([sys.executable, "make_kernel.py", kn, f"jobs_{name}.json", owner], check=True, stdout=subprocess.DEVNULL)
p = f"kaggle_kernel_{kn}_{owner}/kernel-metadata.json"
m = json.load(open(p)); m["dataset_sources"] = [f"{owner}/{ds}"]; json.dump(m, open(p, "w"))
env = dict(os.environ, KAGGLE_API_TOKEN=os.environ["TOKEN"])
r = subprocess.run([".venv/bin/kaggle", "kernels", "push", "-p", f"kaggle_kernel_{kn}_{owner}"], env=env, capture_output=True, text=True)
print((r.stdout + r.stderr).strip().splitlines()[-1][:120])
