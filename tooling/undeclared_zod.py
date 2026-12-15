"""Static check: does a release import zod without declaring it, and does it call the converter?

Reads the published tarball of every usable official release and compares the answer with the
controlled comparison in data/resolution_full.json. No install, no server start.

    python3 tooling/undeclared_zod.py    # ~2 min, writes data/undeclared_zod.json
"""
from __future__ import annotations
import collections, io, json, os, re, tarfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
IMPORT = lambda m: re.compile(r"""(?:from\s*|import\s*|require\(\s*)['"]%s['"]""" % re.escape(m))
ZOD, CONV = IMPORT("zod"), IMPORT("zod-to-json-schema")

def look(row):
    p, v = row["package"], row["version"]
    raw = urllib.request.urlopen(f"https://registry.npmjs.org/@modelcontextprotocol/{p}/-/{p}-{v}.tgz", timeout=60).read()
    code, manifest = "", {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for m in t.getmembers():
            rel = m.name.split("/", 1)[-1]
            if not m.isfile() or "node_modules/" in rel: continue
            if rel == "package.json": manifest = json.load(t.extractfile(m))
            elif rel.endswith((".js", ".mjs", ".cjs")): code += t.extractfile(m).read().decode("utf-8", "replace") + "\n"
    declared = any("zod" in (manifest.get(k) or {}) for k in ("dependencies", "peerDependencies", "optionalDependencies"))
    n = row["naive"]; emptied = not row["identical"] and n["empty_schemas"] == n["n"]
    return {"release": f"{p}@{v}", "imports_zod": bool(ZOD.search(code)), "declares_zod": declared,
            "calls_converter": bool(CONV.search(code)), "outcome": "emptied" if emptied else "changed" if not row["identical"] else "same"}

def main():
    src = json.load(open(os.path.join(DATA, "resolution_full.json")))
    use = [v for v in src.values() if (v.get("naive") or {}).get("n") and (v.get("era") or {}).get("n")]
    with ThreadPoolExecutor(6) as ex: rows = list(ex.map(look, use))
    c = collections.Counter((r["imports_zod"] and not r["declares_zod"], r["calls_converter"], r["outcome"]) for r in rows)
    for k, n in sorted(c.items(), key=str): print("undeclared zod=%s converter=%s outcome=%s: %d" % (*k, n))
    json.dump(rows, open(os.path.join(DATA, "undeclared_zod.json"), "w"), indent=1)

if __name__ == "__main__": main()
