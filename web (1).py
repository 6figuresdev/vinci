#!/usr/bin/env python3
"""Vinci web page. Run: BOX_FOLDER=<id> python3 web.py   then: sprite proxy -s vinci 8080"""
import base64, datetime, hmac, json, os, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import vinci

FOLDER = os.getenv("BOX_FOLDER", "0")
PASSWORD = os.getenv("VINCI_PASSWORD", "")

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Vinci</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#1d3b4a;color:#17242b;font:16px/1.5 system-ui,sans-serif;padding:32px 16px}
main{max-width:640px;margin:auto}h1{color:#fff;font:700 52px/1 Georgia,serif;margin:0}
header p{color:#c8dbe2;margin:8px 0 24px}.sheet{background:#fbfcfa;padding:24px;border-radius:4px;border-top:14px solid #d9b56c}
label{font-weight:600;display:block;margin-bottom:8px}textarea{width:100%;height:150px;padding:12px;font:inherit;border:1px solid #aab8bd}
button{font:600 16px system-ui;background:#1d3b4a;color:#fff;border:0;padding:12px 20px;margin-top:12px;cursor:pointer}
button:disabled{opacity:.4;cursor:default}:focus-visible{outline:3px solid #d9b56c}
ul{list-style:none;padding:0;margin:20px 0 0}li{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid #dde3e2}
small{display:block;color:#5b6b72;overflow-wrap:anywhere}
.stamp{font:700 15px Georgia,serif;border:3px double;padding:3px 10px;transform:rotate(-4deg)}
.Ready{color:#17663f}.Expired{color:#a8321f}.Missing{color:#8a6100}#msg{margin:16px 0 0;font-weight:600}
</style><main><header><h1>Vinci</h1><p>Gets your job, scholarship or visa documents ready to send.</p></header>
<div class="sheet"><label for="needs">What does the application ask for? One document per line.</label>
<textarea id="needs"></textarea><button id="check">Check my documents</button>
<ul id="list"></ul><button id="build" hidden>Build my pack</button><p id="msg" role="status"></p></div></main>
<script>
const $=id=>document.getElementById(id);let ids=[];
async function call(path,body){const r=await fetch(path,body&&{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
const d=await r.json();if(!r.ok)throw Error(d.error);return d}
async function run(btn,wait,fn){btn.disabled=true;$("msg").textContent=wait;try{await fn()}catch(e){$("msg").textContent=e.message}btn.disabled=false}
call("/needs").then(d=>$("needs").value=d.needs.join("\\n"));
$("needs").oninput=()=>{$("build").hidden=true;$("list").replaceChildren();ids=[]};
$("check").onclick=e=>run(e.target,"Checking your Box folder…",async()=>{
 $("build").hidden=true;$("list").replaceChildren();
 const d=await call("/check",{needs:$("needs").value.split("\\n").map(s=>s.trim()).filter(Boolean)});
 ids=[];for(const row of d.rows){const li=document.createElement("li"),t=document.createElement("div"),s=document.createElement("small"),b=document.createElement("span");
 t.textContent=row.need;s.textContent=row.file||"No matching file";t.append(s);b.className="stamp "+row.status;b.textContent=row.status;li.append(t,b);$("list").append(li);
 if(row.status==="Ready")ids.push(row.id)}
 $("build").hidden=!ids.length;$("build").disabled=false;
 $("msg").textContent=ids.length+" of "+d.rows.length+" ready. Matched by "+d.matcher+"."});
$("build").onclick=e=>{if(!confirm("Copy the ready files into a new Box folder?"))return;
 run(e.target,"Building your pack…",async()=>{const d=await call("/build",{ids});$("msg").textContent="Pack ready in Box: "+d.name;e.target.hidden=true})};
</script></html>"""

def check(needs):
    found = {f["name"]: f["id"] for f in vinci.files(FOLDER)}
    matches = vinci.agent_match(needs, list(found))
    matcher = "Claude" if matches else "simple word matching"
    matches = matches or vinci.keyword_match(needs, list(found))
    rows = [{"need": n, "file": f, "id": found.get(f),
             "status": "Missing" if not f else "Expired" if vinci.expired(f) else "Ready"}
            for n, f in matches.items()]
    return {"rows": rows, "matcher": matcher}

def build(ids):
    good = {f["id"]: f["name"] for f in vinci.files(FOLDER) if not vinci.expired(f["name"])}
    ids = [i for i in dict.fromkeys(ids) if i in good]
    if not ids:
        raise ValueError("No ready files to copy. Check your documents again.")
    name = "Pack " + datetime.datetime.now().strftime("%Y-%m-%d %H%M%S")
    pack = vinci.box("POST", "/folders", {"name": name, "parent": {"id": FOLDER}})
    for i in ids:
        vinci.copy(i, good[i], pack["id"])
    return {"name": name}

class App(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json"):
        body = data.encode() if isinstance(data, str) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        # With a password, the public Sprite URL works. Without one, only localhost does.
        if not PASSWORD:
            return self.headers.get("Host", "").split(":")[0] in ("localhost", "127.0.0.1")
        try:
            given = base64.b64decode(self.headers.get("Authorization", "")[6:]).split(b":", 1)[1]
        except (ValueError, IndexError):
            given = b""
        return hmac.compare_digest(given, PASSWORD.encode())

    def ask_password(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Vinci"')
        self.end_headers()

    def do_GET(self):
        if not self.allowed():
            return self.ask_password()
        if self.path == "/":
            return self.send(200, PAGE, "text/html")
        if self.path == "/needs":
            return self.send(200, {"needs": vinci.checklist()})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        if not self.allowed() or self.headers.get("Content-Type") != "application/json":
            return self.send(403, {"error": "Request refused."})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if self.path == "/check":
                return self.send(200, check(data["needs"]))
            if self.path == "/build":
                return self.send(200, build(data["ids"]))
            self.send(404, {"error": "Not found"})
        except (Exception, SystemExit) as e:  # vinci.py exits on Box errors
            self.send(500, {"error": str(e)})

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print("Vinci is running on port 8080. Press Ctrl+C to stop.")
    ThreadingHTTPServer.address_family = socket.AF_INET6  # accepts IPv6 and IPv4, for sprite proxy
    ThreadingHTTPServer(("::", 8080), App).serve_forever()
