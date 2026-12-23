"""Local-only OMEGA integrated preview. No model calls, external services or private fixtures."""
import argparse
import hashlib
import json
import os
import secrets
import tempfile
import threading
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from hippocampus_smoke import connect, recall
from sentinel_smoke import Sentinel, PROJECTS


class Runtime:
    def __init__(self, path, credentials):
        self.path = path
        self.credentials = dict(credentials)

    def execute(self, project, token, action, value=""):
        with closing(connect(self.path)) as db:
            sentinel = Sentinel(db, self.credentials)
            sentinel.authorize(project, token)
            if action not in ("remember", "recall", "status"):
                raise ValueError("Unknown specialist")
            if not isinstance(value, str) or len(value) > 2000 or (action != "status" and not value.strip()):
                raise ValueError("Enter 1–2000 characters")
            task = secrets.token_hex(12)
            specialist = {"remember": "HIPPOCAMPUS", "recall": "HIPPOCAMPUS", "status": "CORTEX"}[action]
            # One transaction: execution result and events succeed or roll back together.
            with db:
                db.execute("INSERT INTO events VALUES(?,?,?)", (project, task, "started:" + specialist))
                if action == "remember":
                    db.execute("INSERT INTO memory VALUES(?,?,?)", (project, task, value))
                    result = {"saved": task}
                elif action == "recall":
                    result = {"matches": recall(db, project, value)}
                else:
                    result = {"memory_count": db.execute("SELECT count(*) FROM memory WHERE project=?", (project,)).fetchone()[0]}
                db.execute("INSERT INTO events VALUES(?,?,?)", (project, task, "completed:" + specialist))
            return {"task": task, "specialist": specialist, "result": result,
                    "events": sentinel.events(project, token)[-20:]}


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>OMEGA | Sherbet Cosmos</title><style>
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 20% 10%,#472353,#100a19 60%);color:#ffe4a3;font:16px system-ui,sans-serif;min-height:100vh}main{max-width:900px;margin:auto;padding:24px}header{display:flex;justify-content:space-between;align-items:center}h1{letter-spacing:.14em;font-size:1.5rem}h2{margin:0;color:#ffad76}p,small{color:#e3c9f5}section{background:#20132f;border:1px solid #684b83;border-radius:22px;padding:22px;margin:16px 0}.hero{display:flex;align-items:center;gap:24px}.sprout{flex:none;width:108px;height:96px;border-radius:50% 50% 45% 45%;background:radial-gradient(circle at 35% 30%,#c8f5a5,#45885f 70%);box-shadow:0 0 30px #c89aff80;position:relative}.sprout:before{content:"";position:absolute;width:44px;height:32px;background:#91d99c;border-radius:100% 0;left:48px;top:-19px;transform:rotate(-25deg)}.sprout:after{content:"•  •";position:absolute;inset:27px 0;text-align:center;font-size:37px;color:#20132f}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.node{border:1px solid #8d69a8;padding:14px;border-radius:14px;color:#c89aff}.node b{display:block;color:#ffad76}label{display:block;margin:8px 0 4px}input,select,textarea,button{font:inherit;width:100%;padding:12px;border:1px solid #8d69a8;border-radius:10px;background:#100a19;color:#fff}button{background:#ffad76;color:#100a19;border:0;font-weight:bold;cursor:pointer;margin-top:12px}button:disabled{opacity:.5}textarea{resize:vertical}pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#e3c9f5}a{color:#ff799b}@media(max-width:420px){main{padding:14px}.hero{gap:14px}.sprout{width:80px;height:80px}}
</style><main><header><h1>OMEGA</h1><small>Local recovery preview</small></header>
<section class="hero"><div class="sprout" role="img" aria-label="Original green botanical companion"></div><div><h2>SPROUT</h2><p>Let's get something done. Select a specialist and see its actual result.</p><small>Rule-based tools; no live AI conversation or simulated activity.</small></div></section>
<div class="grid"><div class="node"><b>SENTINEL</b>Project token authorization</div><div class="node"><b>HIPPOCAMPUS</b>Persistent memory</div><div class="node"><b>CORTEX → SYNAPSE</b>Specialist execution and events</div></div>
<section><h2>Command center</h2><form id="run"><label for="project">Project</label><select id="project"><option value="omega">OMEGA</option><option value="muse">MUSE</option><option value="academy">PHLOWERZ Academy</option></select><label for="token">Project token (not stored by browser)</label><input id="token" type="password" autocomplete="off" required><label for="action">Specialist action</label><select id="action"><option value="remember">Remember</option><option value="recall">Recall</option><option value="status">Status</option></select><label for="value">Memory or search text (synthetic only)</label><textarea id="value" maxlength="2000" rows="3"></textarea><button id="submit">Execute</button></form></section>
<section aria-live="polite"><h2>Execution evidence</h2><pre id="result">No task executed in this session.</pre></section></main><script>
const el=id=>document.getElementById(id);
el('run').addEventListener('submit',async e=>{e.preventDefault();el('submit').disabled=true;el('result').textContent='Executing…';try{const r=await fetch('/execute',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+el('token').value},body:JSON.stringify({project:el('project').value,action:el('action').value,value:el('value').value})});el('result').textContent=JSON.stringify(await r.json(),null,2)}catch(e){el('result').textContent='Request failed'}finally{el('submit').disabled=false}});
</script></html>"""


def server(runtime, port=0):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, code, data, content_type="application/json"):
            body = data.encode() if isinstance(data, str) else json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.respond(200, PAGE, "text/html")
            else:
                self.respond(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/execute":
                return self.respond(404, {"error": "Not found"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 12000 or self.headers.get_content_type() != "application/json":
                    raise ValueError("Invalid request")
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("Invalid request")
                project, action = data.get("project"), data.get("action")
                if not isinstance(project, str) or not isinstance(action, str):
                    raise ValueError("Invalid request")
                auth = self.headers.get("Authorization", "")
                token = auth[7:] if auth.startswith("Bearer ") else None
                self.respond(200, runtime.execute(project, token, action, data.get("value", "")))
            except PermissionError:
                self.respond(403, {"error": "Access denied"})
            except (ValueError, TypeError):
                self.respond(400, {"error": "Invalid request"})
            except Exception:
                self.respond(500, {"error": "Execution failed"})

        def log_message(self, *args):
            pass  # Never log request credentials or contents.

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        self.tokens = {p: secrets.token_hex(32) for p in PROJECTS}
        self.credentials = {p: hashlib.sha256(t.encode()).digest() for p,t in self.tokens.items()}
        self.runtime = Runtime(self.path, self.credentials)

    def run_action(self, p, action, value=""):
        return self.runtime.execute(p, self.tokens[p], action, value)

    def test_restart_and_isolation(self):
        result = self.run_action("omega", "remember", "alpha decision")
        self.runtime = Runtime(self.path, self.credentials)
        self.assertEqual(self.run_action("omega", "recall", "alpha")["result"]["matches"], [(result["task"], "alpha decision")])
        for p in ("muse", "academy"):
            self.assertEqual(self.run_action(p, "recall", "alpha")["result"]["matches"], [])
            self.assertEqual(self.run_action(p, "status")["result"]["memory_count"], 0)

    def test_denied_all_actions(self):
        for action in ("remember", "recall", "status"):
            for project, token in (("muse", self.tokens["omega"]), ("omega", None), ("omega", "bad"), ("unknown", self.tokens["omega"])):
                with self.subTest(action=action, project=project), self.assertRaises(PermissionError):
                    self.runtime.execute(project, token, action, "alpha")
        self.assertEqual(self.run_action("omega", "status")["result"]["memory_count"], 0)

    def test_events_and_routing(self):
        task = self.run_action("omega", "remember", "alpha")
        self.assertEqual(task["specialist"], "HIPPOCAMPUS")
        self.assertEqual(task["events"], [(task["task"], "started:HIPPOCAMPUS"), (task["task"], "completed:HIPPOCAMPUS")])
        with self.assertRaises(ValueError):
            self.run_action("omega", "shell", "whoami")
        self.assertEqual(self.run_action("muse", "status")["specialist"], "CORTEX")

    def test_http_end_to_end(self):
        http = server(self.runtime)
        worker = threading.Thread(target=http.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        root = "http://127.0.0.1:" + str(http.server_port)
        with urlopen(root, timeout=3) as response:
            self.assertIn(b"SPROUT", response.read())
        def call(p, token, action, value=""):
            request = Request(root+"/execute", data=json.dumps(dict(project=p, action=action, value=value)).encode(),
                              headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
            with urlopen(request, timeout=3) as response:
                return json.load(response)
        result = call("omega", self.tokens["omega"], "remember", "cosmos")
        self.assertIn("completed:HIPPOCAMPUS", str(result["events"]))
        self.assertEqual(call("omega", self.tokens["omega"], "recall", "cosmos")["result"]["matches"][0][1], "cosmos")
        with self.assertRaises(HTTPError) as err:
            call("academy", self.tokens["omega"], "status")
        self.assertEqual(err.exception.code, 403)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--db", default="omega-local.db")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["omega_recovery", "-v"])
    else:
        tokens = {p: os.environ.get("OMEGA_TOKEN_" + p.upper(), "") for p in PROJECTS}
        if any(len(t) < 32 for t in tokens.values()) or len(set(tokens.values())) != len(PROJECTS):
            parser.error("Set three distinct OMEGA_TOKEN_OMEGA/MUSE/ACADEMY secret values (at least 32 characters)")
        credentials = {p: hashlib.sha256(t.encode()).digest() for p,t in tokens.items()}
        os.umask(0o077)
        http = server(Runtime(args.db, credentials), args.port)
        print(f"Local preview: http://127.0.0.1:{http.server_port}", flush=True)
        try:
            http.serve_forever()
        finally:
            http.server_close()
