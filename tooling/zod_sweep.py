"""Which zod release changes the required set of server-sequential-thinking@2026.7.4?
Also: what happens to the latest GitHub server if its declared zod 3 is raised to zod 4?

    python3 tooling/zod_sweep.py    # ~1 min, writes data/zod_sweep.json
"""
from __future__ import annotations
import datetime as dt, json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
from probe import probe
PKG, VER = "@modelcontextprotocol/server-sequential-thinking", "2026.7.4"
ZOD = ["4.3.6", "4.4.0", "4.4.1", "4.4.2", "4.4.3", "4.5.0", "4.5.4", "4.6.7"]

def main():
    rows = []
    with tempfile.TemporaryDirectory() as work:
        os.environ["npm_config_cache"] = os.path.join(work, "npm-cache")
        os.environ.setdefault("GITHUB_PERSONAL_ACCESS_TOKEN", "placeholder")
        def tools(pkg, ver, z, binary):
            d = tempfile.mkdtemp(dir=work)
            json.dump({"name": "s", "private": True, "dependencies": {pkg: ver, "zod": z},
                       "overrides": {"zod": "$zod"}}, open(os.path.join(d, "package.json"), "w"))
            subprocess.run(["npm", "i", "--silent", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=d, check=True, capture_output=True)
            v = lambda p: json.load(open(os.path.join(d, "node_modules", p, "package.json")))["version"]
            return v, probe([os.path.join(d, "node_modules", ".bin", binary)], cwd=d, timeout=60)["tools"]
        github = []
        for z in ("3.25.76", "4.6.7"):
            v, t = tools("@modelcontextprotocol/server-github", "2025.4.8", z, "mcp-server-github")
            github.append({"zod": v("zod"), "tools": len(t), "without_parameters": sum(not x["inputSchema"].get("properties") for x in t)})
            print("github", github[-1], flush=True)
        for z in ZOD:
            v, t = tools(PKG, VER, z, "mcp-server-sequential-thinking")
            rows.append({"zod": v("zod"), "sdk": v("@modelcontextprotocol/sdk"), "required": sorted(t[0]["inputSchema"].get("required", []))})
            print(rows[-1], flush=True)
    json.dump({"measured": dt.date.today().isoformat(), "server": f"{PKG}@{VER}", "rows": rows, "github_2025_4_8": github},
              open(os.path.join(ROOT, "..", "data", "zod_sweep.json"), "w"), indent=1)

if __name__ == "__main__": main()
