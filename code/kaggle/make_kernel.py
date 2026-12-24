"""Generate a self-contained Kaggle GPU kernel that runs a list of FL jobs.  usage: make_kernel.py NAME jobs.json"""
import json, sys, os
name, jobs = sys.argv[1], json.load(open(sys.argv[2]))
owner = sys.argv[3] if len(sys.argv) > 3 else "YOUR_KAGGLE_USERNAME"
d = f"kaggle_kernel_{name}_{owner}"; os.makedirs(d, exist_ok=True)
src = open("kaggle_kernel_fl/run_jobs.py").read().replace(
    'JOBS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.json")))', f"JOBS = {json.dumps(jobs)}")
open(f"{d}/run_jobs.py", "w").write(src)
meta = json.load(open("kaggle_kernel_fl/kernel-metadata.json"))
meta["id"] = f"{owner}/mmfl-{name}"; meta["title"] = f"mmfl-{name}"; meta["dataset_sources"] = [f"{owner}/mmfl-data-code"]
json.dump(meta, open(f"{d}/kernel-metadata.json", "w"))
print(d, len(jobs), "jobs")
