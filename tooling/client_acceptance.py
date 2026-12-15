"""Does an official MCP client accept a tools/list whose schemas were emptied?

Installs one server release under present-day resolution, then lists its tools with several
versions of the official TypeScript and Python client SDKs. No model is called.

    python3 tooling/client_acceptance.py            # needs node, npm and uv
"""
from __future__ import annotations
import datetime as dt, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "..", "data", "client_acceptance.json")
EMPTIED, HEALTHY = "2025.8.21", "2.4.3"
TS = ["1.0.1", "1.12.0", "1.17.4", "1.20.0", "1.25.0", "1.29.0", "1.32.2"]
PY = [("1.12.4", ["pydantic<2.12"]), ("1.20.0", ["pydantic<2.12"]), ("1.26.0", []), ("1.30.0", []),
      ("2.0.0", []), ("2.3.0", [])]
NPM = ["npm", "i", "--silent", "--no-audit", "--no-fund", "--ignore-scripts"]

TS_CLIENT = """
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
const [bin, box] = process.argv.slice(2);
const t = new StdioClientTransport({ command: bin, args: [box], stderr: 'ignore' });
const c = new Client({ name: 'acceptance', version: '1' }, { capabilities: {} });
await c.connect(t);
try { const r = await c.listTools(); console.log(JSON.stringify({ accepted: true, tools: r.tools.length })); }
catch (e) { console.log(JSON.stringify({ accepted: false, error: String(e.message).replace(/\\s+/g, ' ').slice(0, 200) })); }
await c.close();
"""
PY_CLIENT = """
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
def root(e):
    while getattr(e, 'exceptions', None): e = e.exceptions[0]
    return e
async def main():
    p = StdioServerParameters(command=sys.argv[1], args=[sys.argv[2]])
    async with stdio_client(p) as (r, w), ClientSession(r, w) as s:
        await s.initialize(); t = await s.list_tools()
        print(json.dumps({'accepted': True, 'tools': len(t.tools)}))
try: asyncio.run(main())
except BaseException as e: print(json.dumps({'accepted': False, 'error': ' '.join(str(root(e)).split())[:200]}))
"""

def server(work, version):
    d = os.path.join(work, "server-" + version); os.makedirs(os.path.join(d, "sandbox"))
    json.dump({"name": "s", "private": True,
               "dependencies": {"@modelcontextprotocol/server-filesystem": version}}, open(os.path.join(d, "package.json"), "w"))
    subprocess.run(NPM, cwd=d, check=True, capture_output=True)
    return os.path.join(d, "node_modules", ".bin", "mcp-server-filesystem"), os.path.join(d, "sandbox")

def last_json(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
    for line in reversed(r.stdout.splitlines()):
        if line.startswith("{"): return json.loads(line)
    return {"accepted": None, "error": "client did not run: " + r.stderr[-160:]}

def main():
    rows = []
    with tempfile.TemporaryDirectory() as work:
        os.environ["npm_config_cache"] = os.path.join(work, "npm-cache")
        servers = {v: server(work, v) for v in (EMPTIED, HEALTHY)}
        for v in TS:
            d = os.path.join(work, "ts-" + v); os.makedirs(d)
            dep = {"@modelcontextprotocol/sdk": v}
            if v != TS[-1]: dep["zod"] = "3.25.76"
            json.dump({"name": "c", "private": True, "type": "module", "dependencies": dep}, open(os.path.join(d, "package.json"), "w"))
            open(os.path.join(d, "client.mjs"), "w").write(TS_CLIENT)
            subprocess.run(NPM, cwd=d, check=True, capture_output=True)
            for s, (b, box) in servers.items():
                rows.append({"client": "typescript", "version": v, "server": s, **last_json(["node", "client.mjs", b, box], d)})
        open(os.path.join(work, "client.py"), "w").write(PY_CLIENT)
        for v, extra in PY:
            withs = sum((["--with", x] for x in ["mcp==" + v] + extra), [])
            for s, (b, box) in servers.items():
                cmd = ["uv", "run", "-q", "--no-project", "-p", "3.12", *withs, "python", "client.py", b, box]
                rows.append({"client": "python", "version": v, "server": s, **last_json(cmd, work)})
    for r in rows: print(r["client"], r["version"], r["server"], r["accepted"], r.get("error", "")[:90], flush=True)
    json.dump({"measured": dt.date.today().isoformat(), "server": "@modelcontextprotocol/server-filesystem",
               "emptied_release": EMPTIED, "healthy_release": HEALTHY, "rows": rows}, open(OUT, "w"), indent=1)

if __name__ == "__main__": main()
