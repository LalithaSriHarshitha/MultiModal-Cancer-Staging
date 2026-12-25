"""Create one Kaggle notebook folder that runs a list of jobs in sequence.
usage: python make_notebook.py OWNER NAME jobs.json OUTDIR [cpu]        (jobs.json = list of run_cfg keyword dicts)
The notebook reads the dataset OWNER/mmfl-data-v3 (data_pack.npz + mmfl_code/) and writes results.json. Token handling stays in the environment."""
import json, os, re, shutil, sys
owner, name, jobs_file, outdir = sys.argv[1:5]
gpu = not (len(sys.argv) > 5 and sys.argv[5] == "cpu")
jobs = json.load(open(jobs_file))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_jobs.py")).read()
d = os.path.join(outdir, f"kaggle_kernel_{name}_{owner}")
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
open(os.path.join(d, "run_jobs.py"), "w").write(re.sub(r"JOBS = \[.*\]\n", lambda m: "JOBS = " + json.dumps(jobs) + "\n", src, count=1))
json.dump({"id": f"{owner}/mmfl-{name}", "title": f"mmfl-{name}", "code_file": "run_jobs.py", "language": "python", "kernel_type": "script", "is_private": True,
           "enable_gpu": gpu, "enable_internet": False, "dataset_sources": [f"{owner}/mmfl-data-v3"]}, open(os.path.join(d, "kernel-metadata.json"), "w"))
print(d)
