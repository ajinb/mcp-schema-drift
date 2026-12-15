"""Re-run the controlled comparison on the releases that differed in September 2026, plus the
latest release of each official server, against whatever the registry resolves today.

    python3 tooling/recheck.py      # ~5 min, writes data/recheck_<date>.json
"""
from __future__ import annotations
import datetime as dt, json, os, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import resolution_study2 as R

def main():
    DATA = os.path.join(ROOT, "..", "data")
    src = json.load(open(os.path.join(DATA, "resolution_full.json")))
    ok = lambda v, k: (v.get(k) or {}).get("n")
    todo = [(v["package"], v["version"], v["published"]) for v in src.values()
            if ok(v, "naive") and ok(v, "era") and not v.get("identical")]
    for p in R.SERVERS:
        latest = (p, *R.npm_versions(p)[-1])
        if latest not in todo: todo.append(latest)
    out = {}
    with tempfile.TemporaryDirectory() as work:
        os.environ["npm_config_cache"] = os.path.join(work, "npm-cache"); R.WORK = work
        with ThreadPoolExecutor(3) as ex:
            for row in ex.map(lambda t: R.job(*t), todo):
                out[f"{row['package']}@{row['version']}"] = row
                started = ok(row, "naive") and ok(row, "era")
                print(row["package"], row["version"], "did not start" if not started else
                      "same" if row["identical"] else "DIFFERS", flush=True)
    json.dump(out, open(os.path.join(DATA, f"recheck_{dt.date.today().isoformat()}.json"), "w"), indent=1)

if __name__ == "__main__": main()
