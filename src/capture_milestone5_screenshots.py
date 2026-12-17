"""Capture the Milestone 5 report screenshots (docs/Milestone 5/gambar) from the running dashboard.

Drives a headless Chrome over the DevTools protocol against a live `python app.py`, runs real
conversations (SOP question, follow-up, fleet assignment that the operator rejects), visits every page,
and saves the figures used by src/generate_milestone5_docx.py.

    uv run python app.py                                   # terminal 1
    uv run python -m src.capture_milestone5_screenshots    # terminal 2

Optional: --url http://127.0.0.1:7861 --out <folder> --only g01-beranda,g05-jawaban-sitasi
Needs Google Chrome and a valid GEMINI_API_KEY in .env. The HITL step clicks "Tolak", so nothing is
written to the operational database.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import io
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
)
PORT = 9333

_args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
_args.add_argument("--url", default="http://127.0.0.1:7860/")
_args.add_argument("--out", default=str(ROOT / "docs" / "Milestone 5" / "gambar"))
_args.add_argument("--only", default="", help="comma-separated figure names to save")
ARGS = _args.parse_args()
APP = ARGS.url.rstrip("/") + "/"
OUT = Path(ARGS.out)
ONLY = set(ARGS.only.split(",")) if ARGS.only else None


def _chrome() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).exists() or shutil.which(c):
            return c
    raise SystemExit("Chrome / Edge tidak ditemukan.")

HELPERS = r"""
window.$q = s => document.querySelector(s);
window.$vis = s => { const e = typeof s === 'string' ? document.querySelector(s) : s; if (!e) return false;
  const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
  return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
window.$c = s => { const e = document.querySelector(s); if (!e) throw new Error('no ' + s); e.click(); return true; };
window.$ct = (scope, text, tag) => { const root = document.querySelector(scope) || document;
  const e = [...root.querySelectorAll(tag || 'button')].find(b => b.textContent.trim() === text && $vis(b));
  if (!e) throw new Error('no text ' + text); e.click(); return true; };
window.$set = (s, v) => { const e = document.querySelector(s);
  const proto = e.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(e, v);
  e.dispatchEvent(new Event('input', { bubbles: true })); return true; };
window.$strip = () => { const s = document.querySelector('.agent-status-strip');
  return s ? { run: s.classList.contains('is-running'), text: s.textContent.trim() } : { run: false, text: '' }; };
window.$rect = s => { const r = document.querySelector(s).getBoundingClientRect();
  return { x: r.left, y: r.top, width: r.width, height: r.height }; };
true
"""


class Page:
    def __init__(self, ws):
        self.ws = ws
        self.n = 0
        self.w, self.h, self.dsf, self.mobile = 1536, 864, 1.5, False

    async def call(self, method, **params):
        self.n += 1
        mid = self.n
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    async def js(self, expr):
        r = await self.call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if r.get("exceptionDetails"):
            raise RuntimeError(f"JS error in {expr[:80]}: {r['exceptionDetails'].get('exception', {}).get('description')}")
        return r.get("result", {}).get("value")

    async def until(self, expr, timeout=60.0, every=0.2, label=""):
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                if await self.js(f"!!({expr})"):
                    return True
            except RuntimeError:
                pass
            await asyncio.sleep(every)
        raise TimeoutError(label or expr)

    async def viewport(self, w=None, h=None, dsf=None, mobile=None):
        self.w, self.h = w or self.w, h or self.h
        self.dsf = dsf or self.dsf
        self.mobile = self.mobile if mobile is None else mobile
        await self.call("Emulation.setDeviceMetricsOverride", width=self.w, height=self.h,
                        deviceScaleFactor=self.dsf, mobile=self.mobile)
        if self.mobile:
            await self.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        else:
            await self.call("Emulation.setTouchEmulationEnabled", enabled=False)

    async def load(self):
        await self.call("Page.navigate", url=APP)
        await asyncio.sleep(1.0)
        await self.until("document.querySelector('#cmd-chat-input textarea')", 60, label="app boot")
        await self.js(HELPERS)
        await self.js("document.fonts.ready.then(() => true)")
        await asyncio.sleep(2.5)

    async def shot(self, name, clip=None, fmt="jpeg", keep=False):
        if not keep and ONLY and name.split(".")[0] not in ONLY:
            print("skip", name)
            return None
        await self.js("document.activeElement && document.activeElement.blur && document.activeElement.blur(); true")
        params = {"format": fmt, "captureBeyondViewport": False}
        if fmt == "jpeg":
            params["quality"] = 93
        if clip:
            pad = 14
            x = max(0, clip["x"] - pad)
            y = max(0, clip["y"] - pad)
            params["clip"] = {"x": x, "y": y, "width": min(self.w - x, clip["width"] + 2 * pad),
                              "height": min(self.h - y, clip["height"] + 2 * pad), "scale": 1}
        r = await self.call("Page.captureScreenshot", **params)
        data = base64.b64decode(r["data"])
        if keep:
            return data
        (OUT / name).write_bytes(data)
        print("saved", name, flush=True)
        return data

    async def tall_shot(self, name, min_h=864, max_h=1500):
        """Grow the viewport to the page's content height for one capture."""
        need = await self.js("Math.max(document.querySelector('#pd-main').scrollHeight, document.documentElement.scrollHeight)")
        h0 = self.h
        await self.viewport(h=int(min(max(min_h, need), max_h)))
        await asyncio.sleep(1.2)
        need2 = await self.js("Math.max(document.querySelector('#pd-main').scrollHeight, document.documentElement.scrollHeight)")
        if need2 > self.h and self.h < max_h:
            await self.viewport(h=int(min(need2, max_h)))
            await asyncio.sleep(1.0)
        await self.shot(name)
        await self.viewport(h=h0)
        await asyncio.sleep(0.6)

    async def send_and_wait(self, timeout=360.0, on_progress=None):
        await self.js("$c('#cmd-send-btn')")
        await self.until("$strip().run", 20, 0.1, "agent start")
        t0 = time.time()
        while time.time() - t0 < timeout:
            st = await self.js("$strip()")
            if on_progress:
                await on_progress(st)
            if not st["run"]:
                return st
            await asyncio.sleep(0.12)
        raise TimeoutError("agent finish")

    async def accordion(self, elem_id, want_open):
        await self.js(f"""(() => {{ const b = document.querySelector('#{elem_id} > .label-wrap, #{elem_id} button.label-wrap');
          if (!b) return false; const isOpen = b.classList.contains('open');
          if (isOpen !== {str(want_open).lower()}) b.click(); return true; }})()""")


def _side_by_side(phone_png: bytes, tablet_png: bytes, height: int = 1500, gap: int = 60) -> Image.Image:
    ims = []
    for raw in (phone_png, tablet_png):
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        ims.append(im.resize((int(im.width * height / im.height), height), Image.LANCZOS))
    out = Image.new("RGB", (ims[0].width + gap + ims[1].width, height), "white")
    out.paste(ims[0], (0, 0))
    out.paste(ims[1], (ims[0].width + gap, 0))
    return out


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="pd-capture-"))
    chrome = subprocess.Popen([
        _chrome(), "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--window-size=1536,864",
        "--enable-unsafe-swiftshader", "--lang=id-ID", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=2))
                page_t = next(t for t in targets if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise RuntimeError("chrome did not start")
        async with websockets.connect(page_t["webSocketDebuggerUrl"], max_size=None) as ws:
            p = Page(ws)
            await p.viewport(1536, 864, 1.5, False)
            await p.load()
            await p.until("/MCP terhubung/.test(document.querySelector('#pd-header').textContent)", 60, 0.5, "mcp")
            await asyncio.sleep(1.5)
            print("gl:", await p.js("document.querySelector('.pd-orb-wrap')?.className"))

            # 1. Home
            await p.shot("g01-beranda.jpg")

            # 3-4. Grounded question with live streaming
            state = {"tool": False, "stream": False}

            async def progress(st):
                txt = st["text"]
                if st["run"] and not state["tool"] and txt.startswith("Menjalankan alat"):
                    state["tool"] = True
                    await asyncio.sleep(0.6)
                    await p.shot("g03-agen-bekerja.jpg")
                if st["run"] and not state["stream"] and txt.startswith("Mengalirkan"):
                    state["stream"] = True
                    await asyncio.sleep(0.35)
                    await p.shot("g04-streaming.jpg")

            for attempt in range(3):
                state.update(tool=False, stream=False)
                await p.js("$c('#quick-0')")
                await p.until("document.querySelector('#cmd-chat-input textarea').value.length > 30", 20, label="prompt fill")
                st = await p.send_and_wait(on_progress=progress)
                print("turn1:", attempt, st, state, flush=True)
                if "Terverifikasi" in st["text"]:
                    break
                await p.js("$c('#btn-new-chat')")
                await p.until("$vis('#cmd-quick-row')", 20, label="home retry")
                await asyncio.sleep(1.5)
            await asyncio.sleep(2.0)
            await p.accordion("citation-accordion", True)
            await asyncio.sleep(0.8)
            await p.shot("g05-jawaban-sitasi.jpg")

            # 5. Inspector: ReAct trace + MCP tool status
            await p.accordion("citation-accordion", False)
            await p.accordion("reasoning-trace-accordion", True)
            await p.accordion("mcp-accordion", True)
            await asyncio.sleep(0.6)
            await p.js("document.querySelectorAll('#cmd-right-col details').forEach(d => d.open = true); true")
            await p.viewport(h=1500)
            await asyncio.sleep(1.2)
            r = await p.js("$rect('#cmd-right-col')")
            r["height"] = min(r["height"], 1500 - r["y"] - 16)
            await p.shot("g06-inspektor-react-mcp.jpg", clip=r)
            await p.viewport(h=864)
            await asyncio.sleep(0.6)
            await p.accordion("citation-accordion", True)

            # 6. Multi-turn follow-up
            await p.js("$set('#cmd-chat-input textarea', 'Ringkas jawaban tadi menjadi 2 poin saja dan sebutkan halaman sumbernya.')")
            await asyncio.sleep(0.4)
            st = await p.send_and_wait()
            print("turn2:", st)
            await asyncio.sleep(2.0)
            await p.shot("g07-multiturn.jpg")

            # 7. Human-in-the-Loop approval gate
            await p.js("$c('#btn-new-chat')")
            await p.until("$vis('#cmd-quick-row')", 20, label="home again")
            await asyncio.sleep(1.0)
            await p.js("$c('#quick-2')")
            await p.until("document.querySelector('#cmd-chat-input textarea').value.length > 30", 20, label="prompt fill 2")
            st = await p.send_and_wait()
            print("turn3:", st)
            await asyncio.sleep(1.5)
            if await p.js("$vis('#hitl-panel')"):
                await p.shot("g08-hitl.jpg")
                await p.js("$c('#reject-btn')")
                await asyncio.sleep(4.0)
                await p.until("!$strip().run", 120, 0.3, "after reject")
                await asyncio.sleep(1.0)
                await p.shot("g09-hitl-ditolak.jpg")
            else:
                print("WARN: HITL panel not shown")
                await p.shot("g08-hitl.jpg")

            # 8. Settings dialog
            await p.js("$c('#btn-rail-settings')")
            await p.until("$vis('#modal-agent')", 15, label="modal")
            await asyncio.sleep(0.9)
            await p.shot("g10-pengaturan-agen.jpg")
            await p.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            await p.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            await asyncio.sleep(0.6)
            if await p.js("$vis('#modal-agent')"):
                await p.js("$c('#btn-agent-save')")
                await asyncio.sleep(0.8)

            # 9. Map & routes: UCS vs A*
            await p.js("$c('#nav-map')")
            await p.until("$vis('#view-map')", 15, label="map view")
            await asyncio.sleep(1.0)
            await p.js("$c('#btn-run-astar')")
            await p.until("[...document.querySelectorAll('#view-map table tbody tr')].some(tr => /A\\*|UCS/.test(tr.textContent))", 120, 0.5, "astar")
            await asyncio.sleep(4.0)
            await p.tall_shot("g11-peta-ucs-astar.jpg")

            # 10. Fleet optimisation (GA)
            await p.js("$ct('#view-map', 'Optimasi armada', 'button[role=tab]')")
            await asyncio.sleep(1.0)
            await p.js("$c('#btn-run-ga')")
            await p.until("!/Tekan Optimalkan alokasi/.test(document.querySelector('#view-map').innerText)", 150, 0.5, "ga")
            await asyncio.sleep(4.0)
            await p.tall_shot("g12-optimasi-armada.jpg", max_h=1650)

            # 11. Knowledge base search with source quote
            await p.js("$c('#nav-kb')")
            await p.until("$vis('#view-kb')", 15, label="kb view")
            await asyncio.sleep(0.8)
            await p.js("$ct('#view-kb', 'Kriteria TES')")
            await asyncio.sleep(0.6)
            await p.js("$c('#rag-search-btn')")
            await p.until("!/Ketik pertanyaan/.test(document.querySelector('#kb-summary').textContent)", 90, 0.4, "kb search")
            await asyncio.sleep(1.5)
            await p.js("""(() => { const l = document.querySelector('#kb-result-picker label, #kb-result-picker input');
                if (l) l.click(); return !!l; })()""")
            await asyncio.sleep(2.0)
            await p.tall_shot("g13-basis-pengetahuan.jpg")

            # 12. Out-of-domain refusal
            await p.js("$ct('#view-kb', 'Uji luar domain')")
            await asyncio.sleep(0.6)
            await p.js("$c('#rag-search-btn')")
            await asyncio.sleep(6.0)
            await p.shot("g14-luar-domain.jpg")

            # 13. Operations & log
            await p.js("$c('#nav-ops')")
            await p.until("$vis('#view-ops')", 15, label="ops view")
            await asyncio.sleep(4.0)
            await p.tall_shot("g15-operasional.jpg")
            await p.js("$ct('#view-ops', 'Log aktivitas', 'button[role=tab]')")
            await asyncio.sleep(2.5)
            await p.tall_shot("g16-log-aktivitas.jpg")

            # 14. Responsive: phone and tablet
            await p.viewport(390, 844, 2.0, True)
            await p.load()
            await asyncio.sleep(1.5)
            phone = await p.shot("ponsel", fmt="png", keep=True)
            await p.viewport(768, 1024, 1.5, False)
            await p.load()
            await asyncio.sleep(1.5)
            tablet = await p.shot("tablet", fmt="png", keep=True)
            if not ONLY or "g17-responsif" in ONLY:
                _side_by_side(phone, tablet).save(OUT / "g17-responsif.jpg", quality=92)
                print("saved g17-responsif.jpg", flush=True)
    finally:
        chrome.terminate()
        try:
            chrome.wait(10)
        except Exception:
            chrome.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
