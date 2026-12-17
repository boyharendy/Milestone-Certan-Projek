"""Pusdalops dark design tokens, Gradio 6 theme, and layout styles for BPBD Banda Aceh.

Design reference: docs/Milestone 5/Desain-UI (Desain-Pusdalops.pdf, referensi.css). The frame is a
full-bleed dark console with a 92px icon rail, a centred home composer, a two-thirds / one-third
conversation + AI Inspector split, and a bottom navigation bar below 901px.
"""

from __future__ import annotations

import gradio as gr

from src.ui.chat_styles import CHAT_AND_TYPE_CSS
from src.ui.icons import icon_mask_rule
from src.ui.motion import MOTION_CSS, MOTION_JS
from src.ui.glass import GLASS_CSS
from src.ui.liquid import FONT_LINKS, LIQUID_CSS, LIQUID_JS
from src.ui.polish import POLISH_CSS

# Plus Jakarta Sans first (loaded with display=swap in HEAD_HTML); Segoe UI Variable is the offline fallback.
FONT_STACK = '"Plus Jakarta Sans", "Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif'
DISPLAY_STACK = '"Plus Jakarta Sans", "Segoe UI Variable Display", "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif'

# Small client helpers: accessible rail tooltips, Escape-to-close dialogs with focus handling, and
# citation links inside chat answers that open the matching source in the AI Inspector.
HEAD_HTML = FONT_LINKS + """
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#070b16">
<script>
(function () {
  if (window.__pdBooted) return; window.__pdBooted = true;
  var lastOpener = null;
  function labelRail() {
    document.querySelectorAll('#pd-rail button, #cmd-send-btn, #cmd-stop-btn, #btn-close-inspector, .pd-dialog-close, #btn-composer-menu').forEach(function (b) {
      var t = (b.textContent || '').trim();
      if (t && b.getAttribute('aria-label') !== t) { b.setAttribute('aria-label', t); b.setAttribute('data-tip', t); }
    });
  }
  function openModal() {
    var m = document.querySelectorAll('.pd-modal');
    for (var i = 0; i < m.length; i++) { if (!m[i].classList.contains('hide') && m[i].getClientRects().length > 0) return m[i]; }
    return null;
  }
  var wasOpen = null;
  function watchModals() {
    var m = openModal();
    if (m && m !== wasOpen) {
      m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true');
      var tries = 0;
      (function focusIn() {
        var first = m.querySelector('.pd-dialog button, .pd-dialog input, .pd-dialog textarea');
        if (first) first.focus();
        if (!m.contains(document.activeElement) && ++tries < 12) setTimeout(focusIn, 60);
      })();
    } else if (!m && wasOpen && lastOpener && document.body.contains(lastOpener)) {
      lastOpener.focus();
    }
    wasOpen = m;
  }
  var mo = new MutationObserver(function () { labelRail(); watchModals(); });
  function boot() {
    labelRail();
    mo.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'style'] });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  // Composer tools dropdown: open/close is purely client-side; its items keep their Gradio events.
  function menuWrap() { return document.getElementById('composer-menu-wrap'); }
  function setMenu(open) {
    var w = menuWrap(); if (!w) return;
    w.classList.toggle('is-open', open);
    var t = document.getElementById('btn-composer-menu');
    if (t) t.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) { var first = w.querySelector('#composer-menu button'); if (first) first.focus(); }
  }
  document.addEventListener('click', function (e) {
    var w = menuWrap();
    if (w && e.target.closest) {
      if (e.target.closest('#btn-composer-menu')) { setMenu(!w.classList.contains('is-open')); }
      else if (e.target.closest('#composer-menu button')) { setTimeout(function () { setMenu(false); }, 0); }
      else if (w.classList.contains('is-open') && !w.contains(e.target)) { setMenu(false); }
    }
  }, true);
  document.addEventListener('keydown', function (e) {
    var w = menuWrap();
    if (e.key === 'Escape' && w && w.classList.contains('is-open')) {
      e.stopPropagation(); setMenu(false); var t = document.getElementById('btn-composer-menu'); if (t) t.focus();
    }
  }, true);
  document.addEventListener('click', function (e) {
    var opener = e.target.closest && e.target.closest('[data-opens-modal], #btn-scenarios, #btn-agent-settings, #btn-rail-settings, #btn-rail-help');
    if (opener) lastOpener = opener;
    var modal = e.target.classList && e.target.classList.contains('pd-modal') ? e.target : null;
    if (modal) { var x = modal.querySelector('.pd-dialog-close'); if (x) x.click(); return; }
    var cite = e.target.closest && e.target.closest('a[href^="#sumber-"]');
    if (!cite) return;
    e.preventDefault();
    var n = (cite.getAttribute('href') || '').replace('#sumber-', '');
    var box = document.querySelector('#cite-jump-input textarea, #cite-jump-input input');
    var btn = document.querySelector('#cite-jump-btn');
    if (!box || !btn) return;
    box.value = n + '|' + Date.now();
    box.dispatchEvent(new Event('input', { bubbles: true }));
    setTimeout(function () {
      btn.click();
      setTimeout(function () {
        var panel = document.querySelector('#citation-panel');
        if (panel) { panel.setAttribute('tabindex', '-1'); panel.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); panel.focus({ preventScroll: true }); }
      }, 450);
    }, 60);
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var m = openModal();
    if (!m) return;
    var close = m.querySelector('.pd-dialog-close');
    if (close) { e.preventDefault(); close.click(); }
  });
})();
</script>
""".strip() + "\n" + MOTION_JS + "\n" + LIQUID_JS

_ICON_RULES = "\n".join(
    icon_mask_rule(sel, name, size)
    for sel, name, size in (
        ("#nav-cmd", "home", 20),
        ("#nav-map", "map", 20),
        ("#nav-kb", "book", 20),
        ("#nav-ops", "pulse", 20),
        ("#btn-rail-help", "help", 20),
        ("#btn-rail-settings", "sliders", 20),
        ("#btn-toggle-inspector", "panel", 16),
        ("#btn-composer-menu", "dots", 20),
        ("#btn-new-chat", "plus", 17),
        ("#btn-scenarios", "grid", 16),
        ("#btn-agent-settings", "sliders", 16),
        ("#btn-reasoning-settings", "sparkle", 16),
        ("#cmd-send-btn", "arrow-up", 19),
        ("#cmd-stop-btn", "stop", 15),
        ("#btn-close-inspector", "close", 18),
        (".pd-dialog-close", "close", 17),
        ("#quick-0", "file", 18),
        ("#quick-1", "route", 18),
        ("#quick-2", "truck", 18),
        ("#scn-0", "file", 17),
        ("#scn-1", "pulse", 17),
        ("#scn-2", "route", 17),
        ("#scn-3", "truck", 17),
        ("#scn-4", "help", 17),
        ("#approve-btn", "check", 16),
        ("#reject-btn", "close", 15),
        ("#btn-geo-astar", "crosshair", 16),
        ("#btn-geo-osm", "crosshair", 16),
        ("#btn-run-astar", "route", 16),
        ("#btn-run-osm", "route", 16),
        ("#btn-run-ga", "truck", 16),
        ("#btn-sync-fleet", "truck", 16),
        ("#btn-ops-refresh", "pulse", 16),
        ("#btn-reconnect", "refresh", 16),
        ("#btn-open-kb", "book", 16),
        ("#rag-search-btn", "search", 16),
    )
)

CUSTOM_CSS = (
    """
:root, .dark, body, gradio-app {
  color-scheme: dark;
  --bg: #0b0c12; --panel: #111822; --surface: #111822e8; --raise: #141d28;
  --fg: #f3f7fc; --muted: #9faec1; --dim: #7891ab; --soft: #c6d2e2;
  --accent: #58d9ff; --accent-strong: #4ed6ff; --ok: #63e5c2; --warn: #ffca7b; --danger: #ffacaa;
  --line: #c4deff21; --line-strong: #c4deff38; --field: #0b1018; --ink: #0b0e15;
  --pad: clamp(24px, 4vw, 78px);
  --font-ui: """
    + FONT_STACK
    + """;
  --font-display: """
    + DISPLAY_STACK
    + """;
  --ease-ui: cubic-bezier(0.22, 1, 0.36, 1);
}

/* ---------- Frame ---------- */
html, body {
  background: radial-gradient(ellipse at 55% 130%, #0b90a7 0, transparent 56%), linear-gradient(#24252a, #182125 70%, #134754) !important;
  background-attachment: fixed !important; color: var(--fg) !important; min-height: 100dvh;
}
body, gradio-app, .gradio-container {
  font-family: var(--font-ui) !important; font-size: 15px; line-height: 1.5; font-variant-numeric: tabular-nums;
  -webkit-font-smoothing: antialiased; color: var(--fg);
}
gradio-app, .gradio-container, .gradio-container > .main, .gradio-container .contain, .main > .wrap {
  background: transparent !important; max-width: 100% !important; width: 100% !important; margin: 0 !important; padding: 0 !important;
}
.gradio-container { --frame-pad: 0px; padding: 0 !important; min-height: 100dvh; overflow-x: hidden; }
.gradio-container .hide { display: none !important; }
#cite-jump-input, #cite-jump-btn { position: absolute !important; width: 1px !important; height: 1px !important; padding: 0 !important; margin: -1px !important; overflow: hidden !important; clip: rect(0 0 0 0) !important; white-space: nowrap !important; border: 0 !important; }
footer { display: none !important; }
:focus-visible { outline: 2px solid var(--accent) !important; outline-offset: 3px; }
*:focus:not(:focus-visible) { outline: none; }
::selection { background: #28d1ff40; }

#pd-app {
  min-height: 100dvh; position: relative; flex-wrap: nowrap !important; gap: 0 !important; align-items: stretch !important;
  background: radial-gradient(ellipse 70% 45% at 70% -8%, #1b5cff14, transparent 70%), #080a10;
  border-radius: 0; box-shadow: none; overflow: visible;
}
#pd-app.is-active { background: radial-gradient(ellipse 70% 45% at 70% -8%, #1b5cff14, transparent 70%), #080a10; }

/* Desktop: the frame fills the viewport and only the main column scrolls, so the rail never moves. */
@media (min-width: 901px) {
  .gradio-container { height: 100dvh; min-height: 0 !important; overflow: hidden !important; box-sizing: border-box; }
  #pd-app { height: calc(100dvh - 2 * var(--frame-pad)); min-height: 0 !important; overflow: hidden !important; }
  #pd-rail { position: relative !important; top: 0 !important; height: 100%; max-height: none !important; overflow: visible; }
  #pd-main {
    height: 100%; overflow-y: auto !important; overflow-x: hidden !important; overscroll-behavior: contain; flex-wrap: nowrap !important;
    scrollbar-width: thin; scrollbar-color: #c4deff30 transparent; scroll-padding-top: 16px;
  }
  #pd-main > * { flex-shrink: 0 !important; }
  #pd-rail { flex-wrap: nowrap !important; }
  #pd-main::-webkit-scrollbar { width: 9px; }
  #pd-main::-webkit-scrollbar-thumb { background: #c4deff2e; border-radius: 9px; border: 2px solid transparent; background-clip: padding-box; }
  #pd-main::-webkit-scrollbar-track { background: transparent; margin: 26px 0; }
}

/* ---------- 92px icon rail ---------- */
#pd-rail {
  flex: 0 0 92px !important; width: 92px !important; min-width: 92px !important; max-width: 92px !important;
  align-items: center !important; gap: 12px !important; padding: 25px 0 !important;
  border-right: 1px solid #cee5ff0c; background: transparent !important; position: sticky; top: 20px;
  max-height: calc(100dvh - 40px); z-index: 6;
}
#pd-rail > * { flex: none !important; min-width: 0 !important; width: auto !important; }
#pd-rail .pd-rail-gap { flex: 1 1 auto !important; }
.pd-logo { color: #fff; margin-bottom: 24px; display: grid; place-items: center; }
.pd-avatar {
  width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; margin-top: 6px;
  background: linear-gradient(140deg, #1e485e, #193040); border: 1px solid #ffffff31; font-size: 13px; font-weight: 650; color: var(--fg);
}
#pd-rail button {
  position: relative; width: 45px !important; height: 45px !important; min-width: 45px !important; max-width: 45px !important;
  min-height: 45px !important; padding: 0 !important; border-radius: 50% !important; border: none !important;
  background: transparent !important; box-shadow: none !important; color: #c6d2e2 !important;
  font-size: 0 !important; line-height: 0 !important; display: inline-flex !important; align-items: center; justify-content: center;
  transition: background-color .16s var(--ease-ui), color .16s var(--ease-ui), transform .16s var(--ease-ui) !important;
}
#pd-rail button:hover, #pd-rail button:focus-visible { background: #ffffff10 !important; color: #fff !important; }
#pd-rail button:active { transform: scale(.96); }
#pd-rail button.nav-active {
  background: linear-gradient(145deg, #16c5ee, #008ac5) !important; color: #fff !important;
  box-shadow: 0 4px 24px #00b5ff25, inset 0 0 0 1px #ffffff2b !important;
}
#pd-rail button::after {
  content: attr(data-tip); position: absolute; left: 55px; top: 50%; transform: translateY(-50%); white-space: nowrap;
  font-size: 13px; line-height: 1.3; font-weight: 500; color: var(--fg); background: #202936; border: 1px solid var(--line);
  padding: 9px 13px; border-radius: 9px; pointer-events: none; opacity: 0; box-shadow: 0 6px 24px #0004; z-index: 20;
}
#pd-rail button:is(:hover, :focus-visible)::after { opacity: 1; transition: opacity .14s .18s; }

/* ---------- Main column & header ---------- */
#pd-main { flex: 1 1 0% !important; min-width: 0 !important; gap: 0 !important; background: transparent !important; }
#pd-header { padding: 27px 36px 20px 25px !important; min-height: 87px; }
.pd-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.pd-crumbs { display: flex; align-items: center; gap: 15px; min-width: 0; }
.pd-brand { font-family: var(--font-display); font-weight: 620; font-size: 17px; letter-spacing: -.02em; white-space: nowrap; }
.pd-sep { color: #525e70; }
.pd-crumb { color: var(--soft); font-size: 14px; white-space: nowrap; }
.pd-head-right { display: flex; align-items: center; gap: 12px; }
.pd-conn { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; white-space: nowrap; }
.pd-pill {
  display: inline-flex; align-items: center; gap: 8px; border-radius: 99px; font-size: 13px; white-space: nowrap;
  background: #ffffff06; border: 1px solid var(--line); padding: 7px 12px; color: #c0cbd8;
}
.dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex: none; background: currentColor; }
.good { color: var(--ok) !important; } .warn { color: var(--warn) !important; } .accent { color: var(--accent) !important; }
.muted { color: var(--muted) !important; } .bad { color: var(--danger) !important; }
.pd-sr { position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

.pd-view { width: 100%; max-width: 1500px; margin: 0 auto !important; padding: 12px var(--pad) 46px !important; gap: 22px !important; background: transparent !important; }
.pd-view > * { min-width: 0; }

/* ---------- Generic Gradio chrome ---------- */
.block, .form, .gr-group, .gradio-group, .styler { background: transparent !important; border-color: var(--line) !important; box-shadow: none !important; }
.gradio-html, .html-container, .prose { color: var(--fg); }
.no-progress-curtain .pending, .no-progress-curtain .wrap.generating, .no-progress-curtain .eta-bar,
.no-progress-curtain .progress-text, .no-progress-curtain .progress-level { display: none !important; }
.no-progress-curtain > .wrap { opacity: 1 !important; filter: none !important; }
h1, h2, h3 { font-family: var(--font-display); color: var(--fg); letter-spacing: -.035em; line-height: 1.2; margin: 0; font-weight: 620; }
.pd-title { font-size: 34px; }
.pd-sub { color: var(--muted); margin: 7px 0 0; font-size: 15px; }
.pd-viewhead { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; }

.pd-panel { background: var(--surface) !important; border: 1px solid var(--line) !important; border-radius: 22px !important; padding: 23px !important; gap: 17px !important; min-width: 0 !important; }
.pd-panel-tight { padding: 18px 20px !important; }
.pd-panel h2, .pd-panel h3 { font-size: 21px; }
.pd-card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.pd-card-head h2 { font-size: 21px; margin: 0; }
.pd-note { font-size: 13px; color: var(--muted); line-height: 1.5; }
.pd-viewtitle { display: flex; flex-direction: column; gap: 0; }
.pd-viewhead { align-items: flex-end !important; }
.pd-card-ic { display: inline-flex; align-items: center; gap: 8px; color: var(--accent); }
.pd-feedback, .pd-feedback p { font-size: 14px; color: #d9e3ee; }
.pd-feedback:empty { display: none; }
.chip-row { gap: 8px !important; flex-wrap: wrap !important; }
.chip-row > button { flex: 0 0 auto !important; min-width: 0 !important; }

label, .block-title, span[data-testid="block-info"], .label-wrap span { color: #cedaea !important; font-size: 14px !important; font-weight: 500 !important; }
.block-info, .info { color: var(--muted) !important; font-size: 13px !important; }
input:not([type=checkbox]):not([type=radio]):not([type=range]), textarea, select, .wrap-inner, .secondary-wrap {
  background: var(--field) !important; color: var(--fg) !important; border-color: var(--line) !important; border-radius: 11px !important; font-size: 15px !important;
}
input::placeholder, textarea::placeholder { color: #8996a9 !important; opacity: 1 !important; }
input:not([type=checkbox]):not([type=radio]):not([type=range]):focus, textarea:focus { border-color: #6ddcfc9c !important; box-shadow: none !important; }
input[type=range] { accent-color: var(--accent); }
input[type=checkbox] { accent-color: var(--accent); width: 17px !important; height: 17px !important; border-color: var(--line-strong) !important; background-color: var(--field) !important; }
input[type=checkbox]:checked { background-color: var(--accent) !important; border-color: var(--accent) !important; }
.gradio-slider input[type="number"], input[type="number"].svelte-1cm2tfc { min-height: 28px !important; height: 28px !important; padding: 2px 8px !important; width: 64px !important; text-align: right; color: var(--accent) !important; background: transparent !important; border: none !important; font-variant-numeric: tabular-nums; }
.gradio-slider .head, .slider_input_container { gap: 8px; }
button.reset-button { color: var(--muted) !important; }

/* Dropdown lists (portal) keep contrast in both browser schemes */
ul.options, .options, div[role="listbox"], .dropdown-menu {
  background: #101722 !important; color: var(--fg) !important; border: 1px solid var(--line-strong) !important;
  border-radius: 12px !important; box-shadow: 0 12px 36px #0008 !important; font-size: 15px !important;
}
ul.options li, .options .item { color: var(--fg) !important; }
ul.options li:hover, ul.options li.active, ul.options li[aria-selected="true"], .options .item:hover { background: #13c9ff1a !important; color: #fff !important; }
.token, .token-remove { background: #13c9ff14 !important; color: var(--fg) !important; border-color: #3ed6ff40 !important; }

/* Buttons */
button.primary, button.secondary, button.stop, button.cancel {
  font-family: var(--font-ui) !important; font-size: 14px !important; font-weight: 600 !important; border-radius: 12px !important;
  min-height: 42px; padding: 10px 15px !important; box-shadow: none !important; gap: 9px !important;
  transition: background-color .16s var(--ease-ui), color .16s var(--ease-ui), border-color .16s var(--ease-ui), transform .16s var(--ease-ui) !important;
}
button.primary { background: var(--accent-strong) !important; color: #06151c !important; border: 1px solid transparent !important; font-weight: 650 !important; }
button.primary:hover { background: #16b8ed !important; color: #06101a !important; }
button.secondary { background: #d3eaff07 !important; color: #d9e3ee !important; border: 1px solid var(--line) !important; }
button.secondary:hover { background: #ffffff10 !important; color: #fff !important; border-color: var(--line-strong) !important; }
button.stop { background: #ff88700e !important; color: var(--danger) !important; border: 1px solid #ff998337 !important; }
button.stop:hover { background: #ff887022 !important; color: #ffd0cd !important; }
button:active:not(:disabled) { transform: scale(.98); }
button:disabled, button[disabled] { opacity: .55 !important; cursor: not-allowed !important; }
button.chip-btn { min-height: 34px !important; padding: 7px 11px !important; border-radius: 10px !important; font-size: 13px !important; font-weight: 550 !important; }
.chip-row { gap: 8px !important; flex-wrap: wrap !important; }
.chip-row > * { flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; }

/* Tabs as underline navigation */
.tabs { background: transparent !important; border: none !important; gap: 0 !important; }
div[role="tablist"], .tab-wrapper {
  display: flex !important; gap: 24px !important; background: transparent !important; border: none !important;
  border-bottom: 1px solid var(--line) !important; border-radius: 0 !important; padding: 0 !important; margin-bottom: 23px; overflow: visible !important; position: relative; z-index: 5;
}
div[role="tablist"] button[role="tab"] {
  border: none !important; border-bottom: 2px solid transparent !important; border-radius: 0 !important; background: transparent !important;
  color: var(--muted) !important; font-size: 15px !important; font-weight: 550 !important; padding: 4px 3px 14px !important; white-space: nowrap !important; margin-bottom: -1px;
}
div[role="tablist"] button[role="tab"]:hover { color: #fff !important; }
div[role="tablist"] button[role="tab"][aria-selected="true"], div[role="tablist"] button.selected { color: var(--accent) !important; border-bottom-color: var(--accent) !important; }
div[role="tablist"]::after, .tab-container::after { display: none !important; }
.tab-wrapper, .tab-container, div[role="tablist"] { height: auto !important; min-height: 0 !important; overflow: visible !important; }
.overflow-menu > button { color: var(--fg) !important; background: #d3eaff0a !important; border: 1px solid var(--line) !important; border-radius: 10px !important; padding: 6px 9px !important; }
.overflow-dropdown { z-index: 60 !important; border: 1px solid var(--line-strong) !important; border-radius: 13px !important; padding: 6px !important; box-shadow: 0 14px 40px #000a !important; }
.overflow-dropdown button { color: var(--fg) !important; background: transparent !important; border-radius: 9px !important; padding: 9px 12px !important; text-align: left !important; font-size: 14px !important; }
.overflow-dropdown button:hover, .overflow-dropdown button:focus-visible { background: #ffffff12 !important; }
.overflow-dropdown button.selected, .overflow-dropdown button[aria-selected="true"] { color: var(--accent) !important; }
.tab-container { border-bottom: none !important; margin-bottom: 0 !important; gap: 24px !important; }
div[role="tablist"] button[role="tab"] { height: auto !important; line-height: 1.4 !important; padding: 10px 3px 13px !important; }
.pd-filters { gap: 22px !important; }
.pd-filters > * { min-width: 170px !important; }
#cmd-chatbot button[aria-label="Clear"], #cmd-chatbot .icon-button-wrapper button[title="Clear"] { display: none !important; }
.tabitem { background: transparent !important; border: none !important; padding: 0 !important; }
.overflow-menu, .overflow-dropdown { background: #101722 !important; border-color: var(--line-strong) !important; }

/* Accordions */
.gr-accordion, .accordion { background: transparent !important; border: none !important; }
button.label-wrap { color: var(--fg) !important; font-weight: 600 !important; font-size: 15px !important; padding: 0 !important; }
button.label-wrap:hover { color: #fff !important; }
button.label-wrap .icon { color: var(--muted) !important; }

/* Radio as chips */
fieldset .wrap, .radio-group { display: flex !important; flex-wrap: wrap !important; gap: 8px !important; }
fieldset label, .radio-group label {
  background: #d3eaff07 !important; color: #cad5e1 !important; border: 1px solid var(--line) !important; border-radius: 10px !important;
  padding: 7px 11px !important; font-size: 13px !important; font-weight: 550 !important; white-space: nowrap !important; min-height: 0 !important;
}
fieldset label:hover { border-color: var(--line-strong) !important; color: #fff !important; }
fieldset label:has(input:checked), fieldset label.selected { color: var(--accent) !important; background: #13c9ff12 !important; border-color: #3ed6ff40 !important; }
fieldset label input[type=radio] { display: none !important; }

/* Tables (gr.Dataframe + HTML tables): scroll inside the panel, never the page */
.table-wrap, .table-container, .pd-tablewrap { overflow: auto !important; max-width: 100%; border: none !important; border-radius: 0 !important; background: transparent !important; }
table { background: transparent !important; color: var(--fg) !important; font-size: 14px !important; font-variant-numeric: tabular-nums !important; border-collapse: collapse; }
th, thead th, .table th { background: transparent !important; color: var(--muted) !important; font-weight: 500 !important; font-size: 13px !important; border-color: var(--line) !important; }
td, .table td { background: transparent !important; color: var(--fg) !important; border-color: var(--line) !important; }
tr:nth-child(even) td, tr:nth-child(odd) td { background: transparent !important; }
.cell-wrap, .cell-wrap span { color: inherit !important; }
.pd-table { width: 100%; white-space: nowrap; text-align: left; }
.pd-table th, .pd-table td { padding: 13px 11px; border-bottom: 1px solid var(--line); }
.pd-table th:first-child, .pd-table td:first-child { padding-left: 0; }
.pd-table th:last-child, .pd-table td:last-child { padding-right: 0; text-align: right; }
.pd-table tr:last-child td { border-bottom: 0; }

/* Markdown summaries */
.prose, .md, .markdown-text { color: #d1dce9 !important; font-size: 15px !important; }
.prose strong, .md strong { color: #fff !important; font-weight: 620 !important; }
.prose h3, .md h3 { font-size: 17px; margin: 0 0 8px; }
.prose code, .md code { background: #55ccff19 !important; color: var(--accent) !important; border: none !important; border-radius: 6px; padding: 1px 6px; }
.prose a, .md a { color: var(--accent) !important; }

/* Plots */
.gradio-plot, .js-plotly-plot, .plot-container { background: transparent !important; }

/* Pills, badges, status dots shared by renderers */
.badge, .badge-sky, .badge-ok, .badge-warn, .badge-err {
  display: inline-flex; align-items: center; gap: 7px; padding: 4px 10px; border-radius: 99px; font-size: 12.5px; font-weight: 550; white-space: nowrap;
  border: 1px solid var(--line); background: #ffffff06;
}
.badge-sky { color: var(--accent); border-color: #3ed6ff40; background: #13c9ff10; }
.badge-ok { color: var(--ok); border-color: #63e5c240; background: #63e5c20f; }
.badge-warn { color: var(--warn); border-color: #ffca7b45; background: #ffca7b0f; }
.badge-err { color: var(--danger); border-color: #ff998345; background: #ff88700e; }
.dot-ok, .dot-sky, .dot-warn, .dot-err, .dot-muted { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex: none; }
.dot-ok { background: var(--ok); } .dot-sky { background: var(--accent); } .dot-warn { background: var(--warn); }
.dot-err { background: var(--danger); } .dot-muted { background: #6b7a8e; }
.mono-metric { font-variant-numeric: tabular-nums; }

/* ---------- Modal dialogs ---------- */
.pd-modal {
  position: fixed !important; inset: 0; z-index: 60; display: flex; align-items: center; justify-content: center;
  background: #020510a8 !important; backdrop-filter: blur(7px); -webkit-backdrop-filter: blur(7px); padding: 16px !important;
}
.pd-dialog {
  width: min(510px, 92vw) !important; max-height: 86dvh; overflow: auto; flex: none !important;
  background: #101722 !important; border: 1px solid var(--line) !important; border-radius: 22px !important; padding: 25px !important; gap: 18px !important;
  box-shadow: 0 30px 90px #000a;
}
.pd-dialog-head { align-items: center !important; justify-content: space-between !important; flex-wrap: nowrap !important; gap: 12px !important; padding-bottom: 17px; border-bottom: 1px solid var(--line); }
.pd-dialog-head h2 { font-size: 21px; }
.pd-dialog-head > * { flex: 0 1 auto !important; min-width: 0 !important; width: auto !important; }
button.pd-dialog-close {
  width: 42px !important; min-width: 42px !important; max-width: 42px !important; height: 42px !important; min-height: 42px !important; padding: 0 !important;
  border-radius: 50% !important; font-size: 0 !important; color: var(--fg) !important; background: #ffffff08 !important; border: 1px solid var(--line) !important;
}
button.pd-dialog-close:hover { background: #ffffff14 !important; }
button.pd-scenario {
  display: block !important; text-align: left !important;
  padding: 12px 12px 12px 46px !important; position: relative; border-radius: 12px !important; width: 100% !important; white-space: pre-line !important;
  background: transparent !important; border: none !important; color: var(--muted) !important; font-size: 13px !important; font-weight: 400 !important; line-height: 1.45 !important;
}
button.pd-scenario::first-line { color: var(--fg); font-size: 14.5px; font-weight: 620; line-height: 1.9; }
button.pd-scenario:hover, button.pd-scenario:focus-visible { background: #ffffff0d !important; }
button.pd-scenario::before { position: absolute; left: 14px; top: 16px; color: var(--soft); }
.pd-dialog .gradio-checkbox label, .pd-dialog .checkbox-container { color: var(--fg) !important; }

@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; } }
"""
    + _ICON_RULES
    + "\n"
    + CHAT_AND_TYPE_CSS
    + MOTION_CSS
    + POLISH_CSS
    + GLASS_CSS
    + LIQUID_CSS
)


def _both(**values: str) -> dict:
    """Mirror every theme value onto its *_dark twin so browser light/dark mode renders identically."""
    import inspect

    known = set(inspect.signature(gr.themes.Base.set).parameters)
    out = {}
    for key, val in values.items():
        out[key] = val
        if f"{key}_dark" in known:
            out[f"{key}_dark"] = val
    return out


def build_gradio_theme() -> gr.themes.Base:
    """Build the Gradio 6 Pusdalops dark theme (identical in browser light and dark modes)."""
    tide = gr.themes.Color(
        c50="#e9f9ff", c100="#c9f1ff", c200="#9fe6ff", c300="#78dfff",
        c400="#58d9ff", c500="#4ed6ff", c600="#16b8ed", c700="#008ac5",
        c800="#0a2a3d", c900="#0b1018", c950="#0b0c12", name="pusdalops_tide",
    )
    slate = gr.themes.Color(
        c50="#f3f7fc", c100="#dce5ef", c200="#c6d2e2", c300="#9faec1",
        c400="#7891ab", c500="#526276", c600="#2a3647", c700="#1b2533",
        c800="#141d28", c900="#111822", c950="#0b0c12", name="pusdalops_slate",
    )
    return gr.themes.Base(
        primary_hue=tide, secondary_hue=tide, neutral_hue=slate, radius_size=gr.themes.sizes.radius_lg,
        font=[gr.themes.Font(f) for f in ("Plus Jakarta Sans", "Segoe UI Variable Text", "Segoe UI", "system-ui", "sans-serif")],
        font_mono=[gr.themes.Font(f) for f in ("Cascadia Mono", "Consolas", "monospace")],
    ).set(
        **_both(
            body_background_fill="#070b16",
            body_text_color="#f3f7fc",
            body_text_color_subdued="#9faec1",
            background_fill_primary="#111822",
            background_fill_secondary="#0b1018",
            border_color_primary="#c4deff21",
            border_color_accent="#58d9ff",
            color_accent="#58d9ff",
            color_accent_soft="#13c9ff1a",
            link_text_color="#58d9ff",
            link_text_color_hover="#9fe6ff",
            link_text_color_visited="#58d9ff",
            link_text_color_active="#58d9ff",
            code_background_fill="#0b1018",
            block_background_fill="transparent",
            block_border_color="#c4deff21",
            block_border_width="0px",
            block_label_text_color="#cedaea",
            block_label_background_fill="transparent",
            block_title_text_color="#cedaea",
            block_info_text_color="#9faec1",
            block_shadow="none",
            block_padding="0px",
            panel_background_fill="transparent",
            panel_border_color="#c4deff21",
            accordion_text_color="#f3f7fc",
            table_text_color="#f3f7fc",
            table_border_color="#c4deff21",
            table_even_background_fill="transparent",
            table_odd_background_fill="transparent",
            table_row_focus="#13c9ff14",
            input_background_fill="#0b1018",
            input_background_fill_focus="#0b1018",
            input_background_fill_hover="#0b1018",
            input_border_color="#c4deff21",
            input_border_color_focus="#6ddcfc9c",
            input_border_color_hover="#c4deff38",
            input_placeholder_color="#8996a9",
            input_shadow="none",
            input_shadow_focus="none",
            checkbox_background_color="#0b1018",
            checkbox_background_color_selected="#58d9ff",
            checkbox_border_color="#c4deff38",
            checkbox_border_color_selected="#58d9ff",
            checkbox_label_background_fill="transparent",
            checkbox_label_background_fill_hover="transparent",
            checkbox_label_background_fill_selected="transparent",
            checkbox_label_text_color="#f3f7fc",
            checkbox_label_text_color_selected="#f3f7fc",
            checkbox_label_border_color="transparent",
            slider_color="#58d9ff",
            loader_color="#58d9ff",
            stat_background_fill="#58d9ff",
            error_background_fill="#ff88700e",
            error_border_color="#ff998337",
            error_text_color="#ffacaa",
            button_primary_background_fill="#4ed6ff",
            button_primary_background_fill_hover="#16b8ed",
            button_primary_text_color="#06151c",
            button_primary_text_color_hover="#06101a",
            button_primary_border_color="transparent",
            button_secondary_background_fill="#d3eaff07",
            button_secondary_background_fill_hover="#ffffff10",
            button_secondary_text_color="#d9e3ee",
            button_secondary_text_color_hover="#ffffff",
            button_secondary_border_color="#c4deff21",
            button_cancel_background_fill="#ff88700e",
            button_cancel_background_fill_hover="#ff887022",
            button_cancel_text_color="#ffacaa",
            button_cancel_border_color="#ff998337",
            shadow_drop="none",
            shadow_drop_lg="0 12px 36px #0008",
        ),
        layout_gap="16px",
        form_gap_width="0px",
    )
