#!/usr/bin/env python3
"""EKSA EM500 Mouse RGB GUI - browser interface over Python's stdlib http.server.

Run:  python3 mouse_gui.py
Open: http://localhost:8765  (port arg optional, e.g. python3 mouse_gui.py 9090)

Functions: pick a lighting mode, pick a color (picker or presets), apply,
custom RGB + mode byte, and Off. Uses the same libusb mouse driver as
"mouse rgb mods" — claiming the interface needs root
(sudo python3 mouse_gui.py) and the usbhid interfaces unbound.
"""

import importlib.util
import importlib.machinery
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from urllib.parse import urlparse

# --- load the mouse driver from the CLI module (file name has spaces) ---
_gui_dir = os.path.dirname(os.path.abspath(__file__))
_loader = importlib.machinery.SourceFileLoader("ml", os.path.join(_gui_dir, "mouse rgb mods"))
_spec = importlib.util.spec_from_loader("ml", _loader)
_mouse_mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(_mouse_mod)

Mouse = _mouse_mod.Mouse
MODES = _mouse_mod.MODES
COLORS = _mouse_mod.COLORS

DEFAULT_PORT = 8765
HOST = "127.0.0.1"


class MouseController:
    """One shared mouse connection, created lazily on first command."""

    def __init__(self):
        self.mouse = None
        self.lock = threading.Lock()
        self.last_error = None

    def _connect(self):
        if self.mouse is not None:
            return self.mouse
        try:
            self.mouse = Mouse()
            self.last_error = None
            return self.mouse
        except Exception as exc:  # noqa: BLE001 - surface any connect failure
            self.last_error = str(exc)
            self.mouse = None
            raise

    def set(self, mode, r, g, b):
        with self.lock:
            m = self._connect()
            m.set_mode_color(int(mode), 0xFF, 0x00, int(r), int(g), int(b))
            return True

    def off(self):
        return self.set(0x00, 0, 0, 0)

    def close(self):
        with self.lock:
            if self.mouse is not None:
                try:
                    self.mouse.close()
                except Exception:
                    pass
                self.mouse = None

    def status(self):
        with self.lock:
            return {"connected": self.mouse is not None, "error": self.last_error}


CTL = MouseController()

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>EKSA EM500 Mouse RGB</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root{--bg:#0f172a;--card:#1e293b;--accent:#38bdf8;--text:#f1f5f9;--muted:#94a3b8;}
  *{box-sizing:border-box} body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;
   background:var(--bg);color:var(--text);padding:24px;}
  .wrap{max-width:640px;margin:0 auto;}
  h1{font-size:1.25rem;margin:0 0 8px;}
  .sub{color:var(--muted);font-size:0.9rem;margin-bottom:20px;}
  .card{background:var(--card);border-radius:12px;padding:20px;box-shadow:0 10px 25px -5px rgba(0,0,0,0.3);}
  .row{display:flex;gap:12px;align-items:center;margin-bottom:14px;flex-wrap:wrap;}
  label{font-size:0.85rem;color:var(--muted);min-width:150px;}
  select,input[type=number],input[type=color]{background:#0f172a;border:1px solid #334155;
   color:var(--text);border-radius:8px;padding:8px 10px;font-size:1rem;}
  input[type=number]{width:90px;}
  input[type=color]{width:44px;height:44px;padding:0;border:none;cursor:pointer;}
  button{border:none;border-radius:8px;padding:9px 16px;font-size:0.95rem;cursor:pointer;
   font-weight:600;color:#fff;background:var(--accent);}
  button.secondary{background:#475569;}
  button.danger{background:#ef4444;}
  button:disabled{opacity:.5;cursor:not-allowed;}
  .row-btns{display:flex;gap:8px;flex-wrap:wrap;}
  .preset{font-size:0.8rem;padding:6px 10px;background:#334155;border:1px solid #475569;
   border-radius:6px;cursor:pointer;color:var(--muted);}
  .preset.active{background:var(--accent);color:#000;border-color:var(--accent);}
  #status{font-size:0.85rem;margin-bottom:12px;padding:8px 12px;border-radius:8px;
   background:#334155;color:var(--muted);display:inline-block;}
  #status.ok{color:#22c55e;background:#064e3b;border:1px solid #14532d;}
  #status.err{color:#f87171;background:#450a0a;border:1px solid #7f1d1d;}
  #log{margin-top:14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
   font-size:0.8rem;color:var(--muted);max-height:180px;overflow:auto;
   background:#0b1120;border:1px solid #1e293b;border-radius:8px;padding:10px;}
  .logline{margin:2px 0;white-space:pre-wrap;}
  .accent{color:var(--accent)}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>EKSA EM500 Mouse RGB</h1>
    <div class="sub">Lighting mode + color control &bull; <span id="ver">loading&hellip;</span></div>

    <div id="status">connecting&hellip;</div>

    <div class="row">
      <label>Mode</label>
      <select id="mode"></select>
      <button id="btnApply">Apply</button>
      <button class="secondary" id="btnOff">Off</button>
    </div>

    <div class="row">
      <label>Color</label>
      <input type="color" id="color" value="#00ff00">
      <span class="accent" id="hex">#00ff00</span>
    </div>

    <div class="row row-btns">
      <span style="font-size:0.8rem;color:var(--muted);">Presets:</span>
      <button class="preset" data-rgb="255,0,0">Red</button>
      <button class="preset" data-rgb="0,255,0">Green</button>
      <button class="preset" data-rgb="0,0,255">Blue</button>
      <button class="preset" data-rgb="255,255,0">Yellow</button>
      <button class="preset" data-rgb="255,0,255">Magenta</button>
      <button class="preset" data-rgb="0,255,255">Cyan</button>
      <button class="preset" data-rgb="255,255,255">White</button>
      <button class="preset" data-rgb="255,128,0">Orange</button>
      <button class="preset" data-rgb="128,0,255">Purple</button>
      <button class="preset danger" data-rgb="0,0,0" data-mode="0">Off</button>
    </div>

    <div class="row" style="margin-top:10px;">
      <label style="min-width:160px;">Custom RGB + mode byte</label>
      <input type="number" id="cr" min="0" max="255" value="0">
      <input type="number" id="cg" min="0" max="255" value="0">
      <input type="number" id="cb" min="0" max="255" value="0">
      <input type="number" id="cm" min="0" max="31" value="0" style="width:70px;">
      <button class="secondary" id="btnCustom">Apply Custom</button>
    </div>

    <div id="log"></div>
  </div>
</div>
<script>
const MODES = __MODES__;
const sel = document.getElementById("mode");
Object.entries(MODES).sort((a,b)=>Number(a[0])-Number(b[0])).forEach(([v,n])=>{
  const o=document.createElement("option"); o.value=v; o.textContent=v+" - "+n; sel.appendChild(o);
});
const $=id=>document.getElementById(id);
const status=$("status"); const hex=$("hex"); const log=$("log");
let colorPicker=$("color");

function addLog(msg,cls=""){const d=document.createElement("div");d.className="logline"+(cls?" "+cls:"");
 d.textContent=new Date().toLocaleTimeString()+"  "+msg; log.prepend(d);}
function setStatus(ok,msg){status.textContent=msg;status.className=ok?"ok":"err";}

async function api(path,body){
  const res=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});
  const json=await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(json.error||("HTTP "+res.status));
  return json;
}
async function refresh(){try{const s=await api("/status");
  setStatus(s.connected,s.connected?"Mouse connected":"Not connected"+(s.error?": "+s.error:""));
  $("ver").textContent=s.connected?"driver loaded":"driver not loaded";}catch(e){setStatus(false,e.message);}}
refresh();
setInterval(refresh,4000);

function readRgb(){return{mode:Number(sel.value),r:Number($("cr").value)||0,g:Number($("cg").value)||0,b:Number($("cb").value)||0};}

async function apply(mode,r,g,b,label){
  try{await api("/set",{mode:mode,r:r,g:g,b:b});
    addLog("applied "+label+" mode=0x"+Number(mode).toString(16).padStart(2,'0')+" rgb("+r+","+g+","+b+")","accent");
    setStatus(true,"applied");refresh();
  }catch(e){addLog("ERROR "+e.message,"");setStatus(false,e.message);}}
$("btnApply").onclick=()=>{const c=hex.textContent.match(/\d{2}/g).map(x=>parseInt(x,16));
 apply(Number(sel.value),c[0],c[1],c[2],sel.options[sel.selectedIndex].text);};
$("btnOff").onclick=()=>{api("/set",{off:true}).then(()=>{addLog("Off");setStatus(true,"off");refresh();})
  .catch(e=>{addLog("ERROR "+e.message);setStatus(false,e.message);});};
$("btnCustom").onclick=()=>{const x=readRgb();apply(x.mode,x.r,x.g,x.b,"custom");};

colorPicker.oninput=()=>{hex.textContent=colorPicker.value;};
let pickerTimer;
colorPicker.onchange=()=>{clearTimeout(pickerTimer);pickerTimer=setTimeout(()=>{
  const c=hex.textContent.match(/\d{2}/g).map(x=>parseInt(x,16));
  apply(Number(sel.value),c[0],c[1],c[2],"colorpicker");},200);};

document.querySelectorAll(".preset").forEach(btn=>{
  btn.onclick=()=>{
    const [r,g,b]=btn.dataset.rgb.split(",").map(Number);
    colorPicker.value="#"+[r,g,b].map(x=>x.toString(16).padStart(2,'0')).join("");hex.textContent=colorPicker.value;
    if(btn.dataset.mode!==undefined){sel.value=btn.dataset.mode;}
    apply(Number(sel.value),r,g,b,btn.textContent);
    document.querySelectorAll(".preset").forEach(b2=>b2.classList.remove("active"));
    btn.classList.add("active");
  };
});
</script>
</body>
</html>"""

# inject MODES into the page as a JS literal
MODES_JS = json.dumps({str(k): v for k, v in MODES.items()})
HTML = HTML.replace("__MODES__", MODES_JS)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # silence default stderr logging
        pass

    def _send(self, code, ctype, body):
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if urlparse(self.path).path in ("/", ""):
            self._send(200, "text/html; charset=utf-8", HTML)
        elif urlparse(self.path).path == "/status":
            self._send(200, "application/json", json.dumps(CTL.status()))
        else:
            self._send(404, "text/plain", "not found")

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            self._send(400, "application/json", json.dumps({"error": "invalid json"}))
            return
        try:
            if data.get("off"):
                CTL.off()
            else:
                CTL.set(data["mode"], data["r"], data["g"], data["b"])
            self._send(200, "application/json", json.dumps({"ok": True}))
        except KeyError as e:
            self._send(400, "application/json", json.dumps({"error": "missing field " + str(e)}))
        except Exception as e:  # noqa: BLE001
            self._send(500, "application/json", json.dumps({"error": str(e)}))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    server = ThreadingHTTPServer((HOST, port), Handler)
    print("EKSA EM500 Mouse RGB GUI")
    print("  Open: http://%s:%d/" % (HOST, port))
    print("  Note: controlling the mouse needs root -> sudo python3 mouse_gui.py [port]")
    print("  Unbind usbhid first (as root):")
    print("  Ctrl-C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        CTL.close()
        server.server_close()
        print("stopped")


if __name__ == "__main__":
    main()
