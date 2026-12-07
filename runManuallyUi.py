#!/usr/bin/env python3
"""Local, display-only web UI for the complete AI manual catalog."""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from sdkaiintelligence.manual_catalog import manual_families

TITLE = "AI and Robotics Manual"

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI and Robotics Manual</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--panel:#121c2e;--line:#2b3b55;--text:#e7edf7;--muted:#9fb0ca;--accent:#65b8ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif}
header{position:sticky;top:0;z-index:2;background:#0b1220eF;border-bottom:1px solid var(--line);padding:.8rem max(1rem,4vw)}
.bar,.actions,.labels{display:flex;gap:.65rem;align-items:center;flex-wrap:wrap}.bar{justify-content:space-between}
button,input,select{font:inherit;border:1px solid var(--line);border-radius:.45rem;background:var(--panel);color:var(--text);padding:.5rem .7rem}
button{cursor:pointer}button:hover,button:focus{border-color:var(--accent)}main{max-width:1180px;margin:auto;padding:1.5rem}
.notice{color:var(--muted);margin:.25rem 0 1.25rem}.controls{display:grid;grid-template-columns:minmax(15rem,1fr) minmax(12rem,18rem);gap:.75rem;margin-bottom:1rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1rem}.card{border:1px solid var(--line);background:var(--panel);border-radius:.7rem;padding:1rem}
.card h2,.card h3{margin:.1rem 0 .45rem}.card button{margin-top:.7rem}.topic{cursor:pointer}.muted{color:var(--muted)}.pill{border:1px solid var(--line);border-radius:999px;padding:.12rem .5rem;font-size:.82rem;color:var(--muted)}
.detail{max-width:900px}.field{margin:1rem 0}.field h3{margin:0 0 .3rem;font-size:1rem;color:var(--accent)}.field p{margin:0;white-space:pre-wrap}
pre{overflow:auto;background:#080d17;border:1px solid var(--line);border-radius:.55rem;padding:1rem;white-space:pre}.code-head{display:flex;justify-content:space-between;align-items:center;gap:1rem}
a{color:var(--accent)}#status{min-height:1.5rem;color:var(--muted)}.hidden{display:none}
</style>
</head>
<body>
<header><div class="bar">
  <strong id="page-title">AI and Robotics Manual</strong>
  <div class="actions"><button id="back">← Back</button><button id="home">Home</button><button id="quit">Quit server</button></div>
</div></header>
<main>
  <p class="notice">Display only. This UI reads the local catalog and never executes examples, calls providers, or changes repository data.</p>
  <div id="catalog-view">
    <div class="controls"><input id="search" type="search" placeholder="Search every topic field…"><select id="filter" aria-label="Filter by family"><option value="">All families</option></select></div>
    <div id="results" class="grid"></div>
  </div>
  <section id="detail-view" class="hidden detail"></section>
  <div id="status" role="status"></div>
</main>
<script>
let catalog={families:[]};
const esc=value=>String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const norm=value=>String(value??"").toLowerCase();
const fieldLabels={description:"What it is",api:"API / key concepts",architecture:"Architecture",usage:"How to use it",integration:"Integration steps",scenario:"When / scenario",expected:"Expected result",requirements:"Requirements",cautions:"Safety / cautions",source:"Source",checked_at:"Catalog checked",example_language:"Language",example:"Example (display only)"};
function topicHash(family,topic){return `#family=${encodeURIComponent(family)}&topic=${encodeURIComponent(topic)}`}
function renderHome(){
  document.title="AI and Robotics Manual"; document.querySelector("#page-title").textContent="AI and Robotics Manual";
  document.querySelector("#catalog-view").classList.remove("hidden"); document.querySelector("#detail-view").classList.add("hidden");
  const q=norm(document.querySelector("#search").value), family=document.querySelector("#filter").value;
  const matches=[];
  for(const f of catalog.families){
    if(family&&family!==f.family_id)continue;
    for(const t of f.topics) if(!q||norm(JSON.stringify({family:f.family_id,title:f.title,summary:f.summary,topic:t})).includes(q)) matches.push({f,t});
  }
  document.querySelector("#results").innerHTML=matches.length?matches.map(({f,t})=>
    `<article class="card topic" data-family="${esc(f.family_id)}" data-topic="${esc(t.key)}" tabindex="0"><div class="labels"><span class="pill">${esc(f.title)}</span></div><h3>${esc(t.title)}</h3><p class="muted">${esc(t.description)}</p><button>Open complete topic</button></article>`).join(""):"<p>No topics match this search.</p>";
  document.querySelectorAll(".topic").forEach(el=>{
    const open=()=>location.hash=topicHash(el.dataset.family,el.dataset.topic).slice(1);
    el.addEventListener("click",open); el.addEventListener("keydown",e=>{if(e.key==="Enter")open()});
  });
}
function findTopic(){
  const p=new URLSearchParams(location.hash.slice(1));
  const f=catalog.families.find(x=>x.family_id===p.get("family"));
  const t=f?.topics.find(x=>x.key===p.get("topic"));
  return {f,t};
}
async function copy(text,button){
  try{await navigator.clipboard.writeText(text);button.textContent="Copied"}catch(_){button.textContent="Copy unavailable"}
  setTimeout(()=>button.textContent="Copy snippet",1200);
}
function renderDetail(f,t){
  document.querySelector("#catalog-view").classList.add("hidden");const out=document.querySelector("#detail-view");out.classList.remove("hidden");
  document.title=`${t.title} — AI Manual`;document.querySelector("#page-title").textContent=t.title;
  const fields=Object.keys(fieldLabels).filter(k=>k!=="example").map(k=>`<div class="field"><h3>${esc(fieldLabels[k])}</h3><p>${esc(t[k])}</p></div>`).join("");
  out.innerHTML=`<a href="#" id="family-home">All topics</a><div class="labels"><span class="pill">${esc(f.title)}</span><span class="pill">${esc(t.group)}</span></div><h1>${esc(t.title)}</h1><p class="muted">${esc(f.summary)}</p><div class="field"><h3>Stable identifiers</h3><p>Family: ${esc(f.family_id)}\nTopic: ${esc(t.key)}</p></div><div class="field"><h3>Source tracks</h3><p>${esc(f.source_tracks.join("\n"))}</p></div>${fields}<div class="field"><div class="code-head"><h3>${esc(fieldLabels.example)} · ${esc(t.example_language)}</h3><button id="copy">Copy snippet</button></div><pre><code>${esc(t.example)}</code></pre></div>`;
  document.querySelector("#copy").addEventListener("click",e=>copy(t.example,e.currentTarget));
}
function route(){const {f,t}=findTopic();if(f&&t)renderDetail(f,t);else{history.replaceState(null,"",location.pathname);renderHome()}}
document.querySelector("#search").addEventListener("input",renderHome);
document.querySelector("#filter").addEventListener("change",renderHome);
document.querySelector("#home").addEventListener("click",()=>{location.hash=""});
document.querySelector("#back").addEventListener("click",()=>history.length>1?history.back():location.hash="");
document.querySelector("#quit").addEventListener("click",async()=>{const r=await fetch("/quit",{method:"POST"});document.querySelector("#status").textContent=r.ok?"Server stopping. You can close this tab.":"Could not stop the server."});
window.addEventListener("hashchange",route);
fetch("/api/catalog").then(r=>{if(!r.ok)throw Error("catalog unavailable");return r.json()}).then(data=>{
  catalog=data; const select=document.querySelector("#filter");
  select.insertAdjacentHTML("beforeend",catalog.families.map(f=>`<option value="${esc(f.family_id)}">${esc(f.title)} (${f.topics.length})</option>`).join(""));
  route();
}).catch(e=>document.querySelector("#status").textContent=e.message);
</script>
</body></html>"""


def build_catalog() -> dict[str, Any]:
    families = []
    for family in manual_families():
        topics = []
        for key, topic in family.topics:
            topics.append({"key": key, **asdict(topic)})
        families.append(
            {
                "family_id": family.family_id,
                "title": family.title,
                "summary": family.summary,
                "source_tracks": list(family.source_tracks),
                "topics": topics,
            }
        )
    return {"title": TITLE, "families": families}


class ManualUiHandler(BaseHTTPRequestHandler):
    server: "ManualUiServer"

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._send(200, "text/html; charset=utf-8", PAGE.encode())
        elif path == "/api/catalog":
            body = json.dumps(self.server.catalog, ensure_ascii=False).encode()
            self._send(200, "application/json; charset=utf-8", body)
        else:
            self._send(404, "application/json; charset=utf-8", b'{"error":"not found"}')

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        if urlparse(self.path).path != "/quit":
            self._send(404, "application/json; charset=utf-8", b'{"error":"not found"}')
            return
        self._send(200, "application/json; charset=utf-8", b'{"status":"stopping"}')
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def log_message(self, format: str, *args: object) -> None:
        return


class ManualUiServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], catalog: dict[str, Any]) -> None:
        super().__init__(address, ManualUiHandler)
        self.catalog = catalog


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ManualUiServer:
    return ManualUiServer((host, port), build_catalog())


BROWSER_CANDIDATES = {
    "firefox": ("firefox", "firefox-esr"),
    "edge": ("microsoft-edge", "msedge", "windows-default"),
    "chrome": ("google-chrome", "chrome", "chromium", "chromium-browser"),
}


def browser_controller(name: str) -> webbrowser.BaseBrowser | None:
    if name == "default":
        try:
            return webbrowser.get()
        except webbrowser.Error:
            return None
    for candidate in BROWSER_CANDIDATES[name]:
        try:
            return webbrowser.get(candidate)
        except webbrowser.Error:
            continue
    if os.name == "nt":
        windows_paths = {
            "edge": (
                r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
                r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
                r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe",
            ),
            "firefox": (
                r"%ProgramFiles%\Mozilla Firefox\firefox.exe",
                r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe",
                r"%LocalAppData%\Mozilla Firefox\firefox.exe",
            ),
            "chrome": (
                r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
                r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
                r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
            ),
        }[name]
        for raw in windows_paths:
            executable = Path(os.path.expandvars(raw))
            if executable.is_file():
                return webbrowser.BackgroundBrowser(f'"{executable}" %s')
    return None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--browser",
        choices=("default", "firefox", "edge", "chrome"),
        default="default",
        help="Browser to open. Use firefox on Ubuntu or edge on Windows.",
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    server = create_server(args.host, args.port)
    host, port = server.server_address[:2]
    url = f"http://{host}:{port}/"
    print(f"{TITLE}: {url}")
    print("Display only; press Ctrl+C to stop, or use Quit server.")
    if not args.no_browser:
        controller = browser_controller(args.browser)
        if controller:
            if not controller.open(url, new=1, autoraise=True):
                print(f"{args.browser.title()} could not open; open {url} manually.")
        else:
            print(f"{args.browser.title()} browser not found; open {url} manually.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
