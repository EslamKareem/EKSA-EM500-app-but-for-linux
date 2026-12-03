#!/usr/bin/env python3
"""EKSA EM500 Mouse RGB - macOS-style menu bar app feel in the browser.

Run:  sudo python3 mouse_gui.py [port]
Open: http://localhost:8765

Controls the EKSA EM500 (Holtek 04d9:a09f) mouse RGB via libusb.
Needs root to write to the USB device; no usbhid unbind required.
"""

import importlib.util
import importlib.machinery
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
        except Exception as exc:  # noqa: BLE001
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

# --- Apple-style single-page app ---
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKSA EM500 Mouse RGB</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#0b0c10;
    --card:rgba(20,22,30,0.72);
    --card-border:rgba(255,255,255,0.08);
    --accent:#0a84ff;
    --accent-hover:#2f9cff;
    --text:#ffffff;
    --muted:#8e8e93;
    --ok:#34c759;
    --danger:#ff3b30;
  }
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent;}
  html,body{height:100%;}
  body{
    margin:0;
    font-family:'Inter',-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    background:var(--bg);
    color:var(--text);
    -webkit-font-smoothing:antialiased;
  }
  .app{
    max-width:520px;
    margin:48px auto 0;
    padding:0 20px;
  }
  .header{
    display:flex;align-items:center;gap:12px;margin-bottom:6px;
  }
  .dot{
    width:10px;height:10px;border-radius:50%;background:#34c759;
    box-shadow:0 0 10px #34c759;
  }
  .dot.off{background:#8e8e93;box-shadow:none;}
  h1{
    font-size:17px;font-weight:600;margin:0;letter-spacing:-0.2px;
  }
  .sub{
    color:var(--muted);font-size:13px;margin-bottom:24px;
  }
  .card{
    background:var(--card);
    border:1px solid var(--card-border);
    border-radius:20px;
    padding:22px 20px;
    backdrop-filter:blur(20px);
    -webkit-backdrop-filter:blur(20px);
    box-shadow:0 24px 48px rgba(0,0,0,0.35);
  }
  .section{margin-bottom:22px;}
  .section:last-child{margin-bottom:0;}
  .label{
    font-size:11px;font-weight:600;color:var(--muted);letter-spacing:0.4px;
    text-transform:uppercase;margin-bottom:10px;display:block;
  }
  .row{
    display:flex;gap:10px;align-items:center;margin-bottom:12px;flex-wrap:wrap;
  }
  .row:last-child{margin-bottom:0;}
  select,input[type=number]{
    background:rgba(0,0,0,0.35);
    border:1px solid rgba(255,255,255,0.10);
    color:var(--text);
    border-radius:10px;
    padding:9px 12px;
    font-size:14px;
    -webkit-appearance:none;
    outline:none;
  }
  select:focus,input[type=number]:focus{
    border-color:var(--accent);
  }
  select{flex:1;min-width:140px;cursor:pointer;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%238e8e93' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'%3E%3C/polyline%3E%3C/svg%3E');background-repeat:no-repeat;background-position:right 10px center;background-size:14px;padding-right:32px;}
  input[type=number]{width:78px;}
  input[type=color]{
    border:none;width:40px;height:40px;border-radius:10px;padding:0;cursor:pointer;
    background:none;outline:none;
  }
  input[type=color]::-webkit-color-swatch-wrapper{padding:0;}
  input[type=color]::-webkit-color-swatch{border:none;border-radius:8px;}
  button{
    border:none;border-radius:10px;padding:9px 16px;font-size:14px;font-weight:600;
    cursor:pointer;outline:none;transition:transform .06s,opacity .2s,filter .2s;
  }
  button:active{transform:scale(0.97);}
  button:disabled{opacity:.55;cursor:default;transform:none;}
  .btn-primary{
    background:var(--accent);color:#fff;
  }
  .btn-primary:hover{filter:brightness(1.1);}
  .btn-secondary{
    background:rgba(255,255,255,0.08);color:var(--text);border:1px solid rgba(255,255,255,0.10);
  }
  .btn-secondary:hover{background:rgba(255,255,255,0.14);}
  .btn-danger{
    background:var(--danger);color:#fff;
  }
  .row-actions{display:flex;gap:8px;}
  .btn-off{flex:1;}
  .presets{
    display:flex;gap:8px;flex-wrap:wrap;
  }
  .preset{
    flex:0 0 auto;
    background:rgba(255,255,255,0.06);
    border:1px solid rgba(255,255,255,0.08);
    color:var(--muted);
    font-size:12px;font-weight:600;
    padding:7px 11px;border-radius:10px;cursor:pointer;outline:none;
    transition:border .2s,background .2s,color .2s;
  }
  .preset:hover{border-color:rgba(255,255,255,0.2);color:var(--text);}
  .preset.active{
    background:var(--accent);color:#000;border-color:var(--accent);
  }
  .preset.danger{color:var(--danger);}
  .preset.danger.active{color:#000;}
  .colorbar{
    display:flex;align-items:center;gap:10px;
  }
  .swatch{
    width:32px;height:32px;border-radius:8px;border:1px solid rgba(255,255,255,0.2);
  }
  .hex{
    font-size:13px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
    color:var(--muted);min-width:56px;
  }
  .custom{
    display:grid;grid-template-columns:44px 44px 44px 56px auto;gap:8px;align-items:center;
  }
  .statusbar{
    margin-top:16px;padding:10px 14px;border-radius:10px;
    background:rgba(0,0,0,0.25);border:1px solid rgba(255,255,255,0.06);
    font-size:12px;color:var(--muted);display:flex;align-items:center;gap:10px;
  }
  .statusbar .dot{width:7px;height:7px;box-shadow:none;}
  .statusbar .dot.connected{background:var(--ok);box-shadow:0 0 8px var(--ok);}
  .statusbar .dot.disconnected{background:var(--muted);box-shadow:none;}
  .toast{
    position:fixed;bottom:20px;left:50%;transform:translateX(-50%);
    background:rgba(10,10,10,0.85);color:#fff;border:1px solid rgba(255,255,255,0.1);
    border-radius:12px;padding:10px 16px;font-size:13px;opacity:0;
    transition:opacity .25s;pointer-events:none;z-index:50;backdrop-filter:blur(12px);
  }
  .toast.show{opacity:1;}
  .log{
    margin-top:16px;border-radius:10px;background:rgba(0,0,0,0.25);
    border:1px solid rgba(255,255,255,0.06);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
    font-size:11px;color:var(--muted);max-height:120px;overflow:auto;padding:10px 12px;
  }
  .logline{margin:3px 0;white-space:pre-wrap;}
</style>
</head>
<body>
<div class="app">
  <div class="header">
    <div class="dot off" id="dot"></div>
    <h1>EKSA EM500 Mouse RGB</h1>
  </div>
  <div class="sub">Lighting mode &amp; color &bull; <span id="ver">loading&hellip;</span></div>

  <div class="card">
    <div class="section">
      <span class="label">Mode</span>
      <div class="row">
        <select id="mode"></select>
        <div class="row-actions">
          <button class="btn-secondary btn-off" id="btnOff">Off</button>
          <button class="btn-primary" id="btnApply">Apply</button>
        </div>
      </div>
    </div>

    <div class="section">
      <span class="label">Color</span>
      <div class="row colorbar">
        <input type="color" id="color" value="#00ff00">
        <div class="swatch" id="swatch" style="background:#00ff00;"></div>
        <span class="hex" id="hex">#00ff00</span>
      </div>
    </div>

    <div class="section">
      <span class="label">Presets</span>
      <div class="presets" id="presets"></div>
    </div>

    <div class="section">
      <span class="label">Custom RGB + mode byte</span>
      <div class="row custom">
        <input type="number" id="cr" min="0" max="255" value="0">
        <input type="number" id="cg" min="0" max="255" value="0">
        <input type="number" id="cb" min="0" max="255" value="0">
        <input type="number" id="cm" min="0" max="31" value="0">
        <button class="btn-secondary" id="btnCustom">Apply Custom</button>
      </div>
    </div>

    <div class="statusbar" id="statusbar">
      <div class="dot disconnected" id="statusdot"></div>
      <span id="statustxt">connecting&hellip;</span>
    </div>
    <div class="log" id="log"></div>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
const MODES = __MODES__;
const sel = document.getElementById("mode");
Object.entries(MODES).sort((a,b)=>Number(a[0])-Number(b[0])).forEach(([v,n])=>{
  const o=document.createElement("option"); o.value=v; o.textContent=n; sel.appendChild(o);
});
const $=id=>document.getElementById(id);
const dot=$("dot"); const statusbar=$("statusbar"); const statusdot=$("statusdot");
const statustxt=$("statustxt"); const log=$("log"); const hex=$("hex");
const swatch=$("swatch"); const colorPicker=$("color");
let presetActive=null;

function addLog(msg,cls=""){const d=document.createElement("div");d.className="logline"+(cls?" "+cls:"");
 d.textContent=new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'})+"  "+msg;
 log.prepend(d);}
function showToast(msg){const t=$("toast");t.textContent=msg;t.classList.add("show");
 setTimeout(()=>t.classList.remove("show"),1600);}
function setStatus(ok,msg){
  statustxt.textContent=msg;
  statusdot.className="dot "+(ok?"connected":"disconnected");
  dot.className="dot "+(ok?"":"off");
  statusbar.style.borderColor=ok?"rgba(52,199,89,0.35)":"rgba(255,255,255,0.06)";
}
async function api(path,body){
  const res=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});
  const json=await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(json.error||("HTTP "+res.status));
  return json;
}
async function refresh(){
  try{const s=await api("/status");
    setStatus(s.connected,s.connected?"Mouse connected":"Not connected"+(s.error?": "+s.error:""));
    $("ver").textContent=s.connected?"driver loaded":"driver not loaded";
  }catch(e){setStatus(false,e.message);}}
refresh();setInterval(refresh,4000);

function hexToRgb(h){const m=h.match(/\d{2}/g);return m?m.map(x=>parseInt(x,16)):[0,255,0];}

async function apply(mode,r,g,b,label){
  try{await api("/set",{mode:mode,r:r,g:g,b:b});
    addLog("applied "+label+" mode=0x"+Number(mode).toString(16).padStart(2,'0')+" rgb("+r+","+g+","+b+")","ok");
    showToast("applied "+label);
    setStatus(true,"applied");refresh();
  }catch(e){addLog("ERROR "+e.message);setStatus(false,e.message);showToast("error: "+e.message);}}
$("btnApply").onclick=()=>{
  const [r,g,b]=hexToRgb(hex.textContent);
  apply(Number(sel.value),r,g,b,sel.options[sel.selectedIndex].text);
};
$("btnOff").onclick=()=>{
  api("/set",{off:true}).then(()=>{
    addLog("Off");showToast("Off");setStatus(true,"off");refresh();
  }).catch(e=>{addLog("ERROR "+e.message);setStatus(false,e.message);showToast("error: "+e.message);});
};
$("btnCustom").onclick=()=>{
  const mode=Number($("cm").value)||0;
  const r=Number($("cr").value)||0;
  const g=Number($("cg").value)||0;
  const b=Number($("cb").value)||0;
  apply(mode,r,g,b,"custom");
};
colorPicker.oninput=()=>{hex.textContent=colorPicker.value;swatch.style.background=colorPicker.value;};
let pickerTimer;
colorPicker.onchange=()=>{clearTimeout(pickerTimer);pickerTimer=setTimeout(()=>{
  const [r,g,b]=hexToRgb(hex.textContent);
  apply(Number(sel.value),r,g,b,"colorpicker");},250);};

function buildPresets(){
  const container=$("presets");
  const list=[
    ["Red","255,0,0",false],["Green","0,255,0",false],["Blue","0,0,255",false],
    ["Yellow","255,255,0",false],["Magenta","255,0,255",false],["Cyan","0,255,255",false],
    ["White","255,255,255",false],["Orange","255,128,0",false],["Purple","128,0,255",false],
    ["Off","0,0,0","danger"],
  ];
  list.forEach(([name,rgb,kind])=>{
    const btn=document.createElement("button");
    btn.className="preset"+(kind?" danger":"");
    btn.textContent=name;
    btn.dataset.rgb=rgb;
    if(kind==="danger")btn.dataset.mode="0";
    btn.onclick=()=>{
      const [r,g,b]=rgb.split(",").map(Number);
      colorPicker.value="#"+[r,g,b].map(x=>x.toString(16).padStart(2,'0')).join("");
      hex.textContent=colorPicker.value;swatch.style.background=colorPicker.value;
      if(btn.dataset.mode!==undefined)sel.value=btn.dataset.mode;
      apply(Number(sel.value),r,g,b,name);
      document.querySelectorAll(".preset").forEach(b2=>b2.classList.remove("active"));
      btn.classList.add("active");presetActive=btn;
    };
    container.appendChild(btn);
  });
}
buildPresets();
</script>
</body>
</html>"""

MODES_JS = json.dumps({str(k): v for k, v in MODES.items()})
HTML = HTML.replace("__MODES__", MODES_JS)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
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
        path = urlparse(self.path).path
        if path in ("/", ""):
            self._send(200, "text/html; charset=utf-8", HTML)
        elif path == "/status":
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
