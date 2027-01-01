#!/usr/bin/env python3
"""Vinci web page. Run: BOX_FOLDER=<id> python3 web.py   then: sprite proxy -s vinci 8080"""
import base64, datetime, hmac, json, os, re, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ai, vinci

FOLDER = os.getenv("BOX_FOLDER", "0")
PASSWORD = os.getenv("VINCI_PASSWORD", "")

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Vinci</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#1d3b4a;color:#17242b;font:16px/1.5 system-ui,sans-serif;padding:32px 16px}
main{max-width:660px;margin:auto}h1{color:#fff;font:700 52px/1 Georgia,serif;margin:0}
header p,footer{color:#c8dbe2}header p{margin:8px 0 24px}.sheet{background:#fbfcfa;padding:24px;border-radius:4px;border-top:14px solid #d9b56c}
h2{font-size:17px;margin:0 0 8px}textarea{width:100%;padding:12px;font:inherit;border:1px solid #aab8bd}
button{font:600 15px system-ui;background:#1d3b4a;color:#fff;border:2px solid #1d3b4a;padding:10px 16px;margin:8px 8px 0 0;cursor:pointer}
button.alt{background:none;color:#1d3b4a}button:disabled{opacity:.4}:focus-visible{outline:3px solid #d9b56c}
ul{list-style:none;padding:0;margin:12px 0}li{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid #dde3e2}
small{display:block;color:#5b6b72;overflow-wrap:anywhere}progress{width:100%;height:14px;accent-color:#17663f}
.stamp{font:700 14px Georgia,serif;border:3px double;padding:3px 10px;transform:rotate(-4deg);white-space:nowrap}
.Ready{color:#17663f}.Expired{color:#a8321f}.Missing,.Soon{color:#8a6100}details{margin:16px 0}#msg{font-weight:600}
</style><main><header><h1>Vinci</h1><p>Gets your job, scholarship or visa documents ready to send.</p></header>
<div class="sheet"><h2>What are you applying for?</h2><div id="presets"></div>
<details><summary>Or paste the advert and let Vinci pick out the documents</summary>
<textarea id="advert" rows="4" aria-label="Application advert"></textarea><button class="alt" id="read">Read the advert</button></details>
<h2>Documents needed, one per line</h2><textarea id="needs" rows="6" aria-label="Documents needed"></textarea>
<button id="check">Check my documents</button>
<div id="score" hidden><p id="total"></p><progress id="bar"></progress></div>
<ul id="list"></ul><button id="build" hidden>Build my pack</button><button class="alt" id="todo" hidden>Copy my to-do list</button>
<p id="msg" role="status"></p></div>
<footer><p>Vinci runs on a Fly.io Sprite and reaches Box through a connector, so no Box token is stored here.
To read your documents it sends them to Google’s Gemini; if that is unavailable it uses file names. Nothing is created until you approve it, and your originals are never changed.</p></footer></main>
<script>
const $=id=>document.getElementById(id);let rows=[];
const presets={"Job":["Resume CV","Cover letter","Degree certificate","Reference letter"],
"Scholarship":["Passport","Academic transcript","Degree certificate","Reference letter","Personal statement"],
"Visa":["Passport","Bank statement","Proof of address","Passport photograph"]};
const known={"Passport":/passport(?! ?photo)/i,"Passport photograph":/photo/i,"Resume CV":/\\bcv\\b|resume|résumé/i,"Cover letter":/cover(ing)? letter/i,
"Degree certificate":/degree|bachelor|b\\.?sc/i,"Academic transcript":/transcript/i,"Reference letter":/reference|recommendation/i,
"Personal statement":/personal statement|motivation/i,"Bank statement":/bank statement|proof of funds/i,"Proof of address":/proof of (address|residence)|utility bill/i,"Birth certificate":/birth certificate/i};
function reset(){rows=[];$("list").replaceChildren();$("score").hidden=$("build").hidden=$("todo").hidden=true;$("msg").textContent=""}
function fill(list){$("needs").value=list.join("\\n");reset()}
for(const name in presets){const b=document.createElement("button");b.className="alt";b.textContent=name;b.onclick=()=>fill(presets[name]);$("presets").append(b)}
$("read").onclick=()=>{const found=Object.keys(known).filter(k=>known[k].test($("advert").value));
 if(found.length)fill(found);else $("msg").textContent="No document names found. Type them in the list."};
async function call(path,body){const r=await fetch(path,body&&{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
 const d=await r.json();if(!r.ok)throw Error(d.error);return d}
async function run(btn,wait,fn){btn.disabled=true;$("msg").textContent=wait;try{await fn()}catch(e){$("msg").textContent=e.message}btn.disabled=false}
call("/needs").then(d=>fill(d.needs));$("needs").oninput=reset;
const usable=()=>rows.filter(r=>r.status==="Ready"||r.status==="Soon");
const todos=()=>rows.filter(r=>r.status!=="Ready").map(r=>(r.status==="Missing"?"Get: ":r.status==="Soon"?"Renew soon: ":"Replace: ")+r.need);
$("check").onclick=e=>run(e.target,"Checking your Box folder…",async()=>{reset();$("msg").textContent="Checking your Box folder…";
 const d=await call("/check",{needs:$("needs").value.split("\\n").map(s=>s.trim()).filter(Boolean)});rows=d.rows;
 for(const row of rows){const li=document.createElement("li"),t=document.createElement("div"),s=document.createElement("small"),b=document.createElement("span");
  t.textContent=row.need;s.textContent=row.file?row.file+(row.days===null?"":row.days<0?" (expired "+-row.days+" days ago)":" ("+row.days+" days left)"):"No matching file";
  t.append(s);b.className="stamp "+row.status;b.textContent=row.status==="Soon"?"Expires soon":row.status;li.append(t,b);$("list").append(li)}
 const n=usable().length;$("score").hidden=false;$("bar").max=rows.length;$("bar").value=n;
 $("total").textContent=n+" of "+rows.length+" documents can be sent today";
 $("build").hidden=!n;$("todo").hidden=!todos().length;$("msg").textContent="Matched by "+d.matcher+"."});
$("todo").onclick=()=>navigator.clipboard.writeText(todos().join("\\n")).then(()=>$("msg").textContent="To-do list copied.");
$("build").onclick=e=>{if(!confirm("Create a new Box folder with the usable files?"))return;
 run(e.target,"Building your pack…",async()=>{const d=await call("/build",{ids:usable().map(r=>r.id),todo:todos()});
 $("msg").textContent="Pack ready in Box: "+d.name+" ("+d.count+" files and a summary)";e.target.hidden=true})};
</script></html>"""

def days_left(name):
    m = re.search(r"exp[-_ ]?(\d{4}-\d{2}-\d{2})", name or "", re.I)
    try:
        return (datetime.date.fromisoformat(m[1]) - datetime.date.today()).days if m else None
    except ValueError:
        return None

EXPIRED = set()  # ids found expired by the last check

def check(needs):
    found = {f["name"]: f["id"] for f in vinci.files(FOLDER)}
    read = ai.match(needs, found)
    matches = read or {n: (f, None) for n, f in vinci.keyword_match(needs, list(found)).items()}
    matcher = "Gemini reading your documents" if read else "file names only (AI unavailable)"
    rows = []
    for need, (name, expiry) in matches.items():
        days = days_left(f"exp-{expiry}" if expiry else name)
        status = ("Missing" if not name else "Expired" if days is not None and days < 0
                  else "Soon" if days is not None and days <= 180 else "Ready")
        if status == "Expired":
            EXPIRED.add(found[name])
        rows.append({"need": need, "file": name, "id": found.get(name), "status": status, "days": days})
    return {"rows": rows, "matcher": matcher}

def build(ids, todo=()):
    good = {f["id"]: f["name"] for f in vinci.files(FOLDER) if not vinci.expired(f["name"]) and f["id"] not in EXPIRED}
    ids = [i for i in dict.fromkeys(ids) if i in good]
    if not ids:
        raise ValueError("No usable files. Check your documents again.")
    name = "Pack " + datetime.datetime.now().strftime("%Y-%m-%d %H%M%S")
    pack = vinci.box("POST", "/folders", {"name": name, "parent": {"id": FOLDER}})
    for i in ids:
        vinci.copy(i, good[i], pack["id"])
    lines = [name, "", "Included:"] + ["- " + good[i] for i in ids] + ["", "Still to do:"]
    lines += ["- " + str(t) for t in todo] or ["- Nothing"]
    vinci.upload("Pack summary.txt", "\n".join(lines).encode(), pack["id"])
    return {"name": name, "count": len(ids)}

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
        if self.path == "/":  # public landing page; the app and its data need the password
            with open("landing.html", encoding="utf-8") as f:
                return self.send(200, f.read(), "text/html")
        if not self.allowed():
            return self.ask_password()
        if self.path == "/app":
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
                return self.send(200, build(data["ids"], data.get("todo", [])))
            self.send(404, {"error": "Not found"})
        except (Exception, SystemExit) as e:  # vinci.py exits on Box errors
            self.send(500, {"error": str(e)})

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print("Vinci is running on port 8080. Press Ctrl+C to stop.")
    ThreadingHTTPServer.address_family = socket.AF_INET6  # accepts IPv6 and IPv4, for sprite proxy
    ThreadingHTTPServer(("::", 8080), App).serve_forever()
