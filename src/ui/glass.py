"""Subtle dark liquid glass and reading typography for the Pusdalops dashboard.

Loaded after polish.py, so it is the final word on surfaces and text. One visual language for every
page: a single continuous dark-navy backdrop with a dim cyan/blue/teal ambient glow, and on top of it
quiet glass that lets that backdrop through.

* Glass: 4-7% white fill, 20-30px backdrop blur, a 6-10% white hairline, a barely-there top edge light
  and a soft low shadow. No corner sheen, bevel, emboss or metallic gloss.
* Fields sit one step darker than the glass they are on, with the same hairline.
* Bright cyan is reserved for primary actions (solid) and active or important states (tinted).
* Text keeps full opacity, so only the surfaces are see-through.
"""

from __future__ import annotations

GLASS_CSS = """
/* ======================================================================
   Tokens
   ====================================================================== */
:root, .dark, body, gradio-app {
  --muted: #b1bfcf; --soft: #d6e0eb; --dim: #8ea2b8;
  --lg-fill: rgba(255, 255, 255, .05);
  --lg-fill-hover: rgba(255, 255, 255, .07);
  --lg-fill-soft: rgba(255, 255, 255, .03);
  --lg-line: rgba(255, 255, 255, .08);
  --lg-line-hover: rgba(255, 255, 255, .14);
  --lg-edge: inset 0 1px 0 rgba(255, 255, 255, .04);
  --lg-shadow: 0 10px 30px -18px rgba(0, 0, 0, .55);
  --lg-blur: blur(24px) saturate(135%);
  --lg-field: rgba(4, 8, 16, .34);
  --lg-field-focus: rgba(4, 8, 16, .46);
  --lg-float: rgba(16, 22, 32, .9);
  --lg-active: rgba(88, 217, 255, .14);
  --lg-active-line: rgba(88, 217, 255, .42);
  --lg-active-text: #bff1ff;
}

/* ======================================================================
   Glass surfaces: panels, inspector, stats, results, dialogs, cards
   ====================================================================== */
#cmd-right-col, .pd-panel, .pd-stat, .pd-result, #hitl-panel, .pd-alert, .pd-ood,
#ops-top > #btn-ops-refresh, #kb-searchbar, #cmd-quick-row button {
  background: var(--lg-fill) !important;
  border: 1px solid var(--lg-line) !important;
  box-shadow: var(--lg-edge), var(--lg-shadow) !important;
  backdrop-filter: var(--lg-blur); -webkit-backdrop-filter: var(--lg-blur);
}
.pd-stat::after { display: none !important; }
.pd-stat:hover, .pd-result:hover, #ops-top > #btn-ops-refresh:hover, #cmd-quick-row button:hover, #cmd-quick-row button:focus-visible {
  background: var(--lg-fill-hover) !important; border-color: var(--lg-line-hover) !important;
  box-shadow: var(--lg-edge), var(--lg-shadow) !important; transform: none !important;
}
.pd-result.selected { background: var(--lg-active) !important; border-color: var(--lg-active-line) !important; }
.pd-stat .between .i { filter: none; }
#hitl-panel, .pd-alert, .pd-ood { background: rgba(255, 202, 123, .055) !important; border-color: rgba(255, 202, 123, .26) !important; }

/* Dialogs and floating menus sit over other content: same glass, denser, so their text stays readable */
.pd-dialog, #composer-menu, ul.options, .options, div[role="listbox"], .dropdown-menu {
  background: var(--lg-float) !important; border: 1px solid rgba(255, 255, 255, .1) !important;
  box-shadow: var(--lg-edge), 0 24px 60px -24px rgba(0, 0, 0, .7) !important;
  backdrop-filter: blur(30px) saturate(140%); -webkit-backdrop-filter: blur(30px) saturate(140%);
}
.pd-modal { background: rgba(3, 6, 12, .55) !important; backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
ul.options, .options, div[role="listbox"] { border-radius: 14px !important; padding: 5px !important; }
ul.options li, .options .item { border-radius: 9px !important; }
ul.options li:hover, ul.options li.active, ul.options li[aria-selected="true"], .options .item:hover {
  background: var(--lg-active) !important; box-shadow: none !important;
}

/* Nested surfaces inside glass: one step lighter, same hairline */
.pd-src, details.trace-details, #cmd-chatbot .thought-group, #cmd-chatbot details, .pd-steps li .num {
  background: var(--lg-fill-soft) !important; border: 1px solid rgba(255, 255, 255, .06) !important; box-shadow: none !important;
}
#cmd-right-col .pd-acc { border-top-color: rgba(255, 255, 255, .06) !important; }
#cmd-right-col .pd-acc > button.label-wrap {
  padding: 8px 12px !important; margin: 0 -4px 6px !important; border-radius: 10px !important;
  background: var(--lg-fill-soft) !important; box-shadow: none !important;
}
#cmd-right-col .pd-acc > button.label-wrap:hover { background: var(--lg-fill-hover) !important; }

/* ======================================================================
   Tabs: quiet segmented control, active segment tinted cyan
   ====================================================================== */
.pd-tabs .tab-wrapper { border-bottom: none !important; margin-bottom: 18px !important; }
.pd-tabs .tab-container[role="tablist"] {
  display: inline-flex !important; width: fit-content !important; max-width: 100%; gap: 2px !important;
  padding: 4px !important; margin: 0 !important; border-radius: 14px !important;
  background: var(--lg-fill) !important; border: 1px solid var(--lg-line) !important; box-shadow: var(--lg-edge) !important;
  backdrop-filter: var(--lg-blur); -webkit-backdrop-filter: var(--lg-blur);
}
.pd-tabs .tab-container[role="tablist"] button[role="tab"] {
  border: 1px solid transparent !important; border-radius: 10px !important; margin: 0 !important; padding: 8px 16px !important;
  color: #c3d0de !important; font-size: 14.5px !important; font-weight: 600 !important; line-height: 1.3 !important;
  background: transparent !important; box-shadow: none !important; text-shadow: none !important;
  transition: background-color .18s var(--ease-ui), color .18s var(--ease-ui), border-color .18s var(--ease-ui) !important;
}
.pd-tabs .tab-container[role="tablist"] button[role="tab"]:hover { color: #fff !important; background: var(--lg-fill) !important; }
.pd-tabs .tab-container[role="tablist"] button[role="tab"][aria-selected="true"],
.pd-tabs .tab-container[role="tablist"] button.selected {
  color: var(--lg-active-text) !important; background: var(--lg-active) !important; border-color: var(--lg-active-line) !important;
}
div[role="tablist"] button[role="tab"][aria-selected="true"], div[role="tablist"] button.selected { text-shadow: none !important; }

/* ======================================================================
   Buttons and chips: one language. Secondary = glass, primary = solid cyan, active = cyan tint.
   ====================================================================== */
button.secondary, fieldset label, .radio-group label, button.chip-btn, .chip-row > button {
  background: var(--lg-fill) !important; border: 1px solid var(--lg-line) !important;
  box-shadow: var(--lg-edge) !important; color: #dbe5ef !important; text-shadow: none !important;
  backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
  transition: background-color .18s var(--ease-ui), border-color .18s var(--ease-ui), color .18s var(--ease-ui) !important;
}
fieldset label, .radio-group label, button.chip-btn, .chip-row > button { border-radius: 11px !important; }
button.secondary:hover, fieldset label:hover, button.chip-btn:hover, .chip-row > button:hover {
  background: var(--lg-fill-hover) !important; border-color: var(--lg-line-hover) !important; color: #fff !important; transform: none !important;
}
fieldset label:has(input:checked), fieldset label.selected {
  background: var(--lg-active) !important; border-color: var(--lg-active-line) !important; color: var(--lg-active-text) !important;
  box-shadow: none !important;
}
button.primary {
  background: linear-gradient(180deg, #5cd8ff, #33bdf0) !important; border: 1px solid rgba(160, 236, 255, .5) !important;
  color: #03131c !important; text-shadow: none !important;
  box-shadow: 0 8px 22px -14px rgba(40, 200, 255, .6) !important;
}
button.primary:hover { background: linear-gradient(180deg, #74dfff, #42c4f2) !important; box-shadow: 0 10px 26px -14px rgba(40, 200, 255, .7) !important; }
button.stop {
  background: rgba(255, 120, 120, .1) !important; border: 1px solid rgba(255, 150, 145, .3) !important;
  color: #ffd3d0 !important; box-shadow: none !important;
}
button.stop:hover { background: rgba(255, 120, 120, .16) !important; }
button.reset-button { color: #c3d0de !important; }
button.reset-button:hover { color: var(--accent) !important; }

/* "+ Percakapan baru" pill */
#cmd-conv-head button#btn-new-chat {
  display: inline-flex !important; align-items: center; gap: 8px; height: 38px; padding: 0 16px 0 13px !important;
  border-radius: 999px !important; font-size: 14px !important; font-weight: 600 !important; flex: 0 0 auto !important;
}
#cmd-conv-head button#btn-new-chat::before { color: var(--accent); }

/* ======================================================================
   Fields: one step darker than the glass, same hairline, cyan focus
   ====================================================================== */
input:not([type=checkbox]):not([type=radio]):not([type=range]):not(.border-none),
textarea:not(#cmd-chat-input textarea):not(#kb-searchbar textarea),
div.wrap:has(> .wrap-inner), .tab-like-container {
  background: var(--lg-field) !important; border: 1px solid var(--lg-line) !important; border-radius: 12px !important;
  box-shadow: none !important; color: #f3f7fc !important; backdrop-filter: none;
}
.tab-like-container { border-radius: 10px !important; }
input:not([type=checkbox]):not([type=radio]):not([type=range]):not(.border-none):focus,
textarea:not(#cmd-chat-input textarea):not(#kb-searchbar textarea):focus,
div.wrap:has(> .wrap-inner):focus-within, .tab-like-container:focus-within {
  background: var(--lg-field-focus) !important; border-color: rgba(88, 217, 255, .55) !important;
  box-shadow: 0 0 0 3px rgba(88, 217, 255, .12) !important;
}
.wrap-inner, .secondary-wrap,
#kb-searchbar textarea, #kb-searchbar input, #cmd-chat-input textarea,
div.wrap:has(> .wrap-inner) input:not([type=checkbox]):not([type=radio]):not([type=range]),
div.tab-like-container input:not([type=checkbox]):not([type=radio]):not([type=range]):not(.border-none),
div.tab-like-container input:not([type=checkbox]):not([type=radio]):not([type=range]):not(.border-none):focus {
  background: transparent !important; border: none !important; box-shadow: none !important;
}
input[type=range] { accent-color: #58d9ff; filter: none !important; }
input::placeholder, textarea::placeholder { color: #8d9cb0 !important; }
/* Gradio groups neighbouring fields in a .form with gap 0 (form_gap_width): keep fields apart. */
.form:has(> .block + .block) { gap: 12px !important; }

/* Tables */
.table-wrap, .table-container {
  border-radius: 14px !important; background: var(--lg-fill-soft) !important; border: 1px solid var(--lg-line) !important;
}
table thead th, .table th, th {
  background: rgba(255, 255, 255, .035) !important; color: #d3dde9 !important; font-weight: 600 !important;
  border-bottom: 1px solid var(--lg-line) !important;
}
table tbody tr:hover td { background: rgba(255, 255, 255, .03) !important; }

/* Map frame */
.pd-map-frame iframe, iframe.pd-map { border: 1px solid var(--lg-line) !important; box-shadow: var(--lg-shadow) !important; }

/* ======================================================================
   Shell: rail, header, pills, tooltip, avatar share the one backdrop
   ====================================================================== */
#pd-rail {
  background: rgba(255, 255, 255, .02) !important; border-image: none !important;
  border-right: 1px solid rgba(255, 255, 255, .06) !important; box-shadow: none !important;
  backdrop-filter: var(--lg-blur); -webkit-backdrop-filter: var(--lg-blur);
}
#pd-rail button:not(.nav-active) { background: transparent !important; border-color: transparent !important; box-shadow: none !important; }
#pd-rail button:not(.nav-active):hover { background: var(--lg-fill-hover) !important; border-color: var(--lg-line) !important; }
#pd-rail button.nav-active, #pd-rail button.nav-active:hover {
  background: var(--lg-active) !important; border: 1px solid var(--lg-active-line) !important;
  color: #8fe6ff !important; box-shadow: none !important;
}
#pd-header::after { background: linear-gradient(90deg, rgba(255, 255, 255, .07), rgba(255, 255, 255, .04) 50%, transparent) !important; }
.pd-pill, .pd-conn {
  background: var(--lg-fill) !important; border: 1px solid var(--lg-line) !important; box-shadow: none !important;
  backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
}
.pd-avatar { background: rgba(255, 255, 255, .08) !important; border: 1px solid var(--lg-line) !important; box-shadow: none !important; }
#pd-rail button::after {
  background: var(--lg-float) !important; border: 1px solid rgba(255, 255, 255, .1) !important;
  box-shadow: 0 12px 30px -12px rgba(0, 0, 0, .7) !important; backdrop-filter: blur(20px);
  font-weight: 600 !important; font-size: 13px !important;
}
#pd-rail button.nav-active:focus-visible:not(:hover)::after { opacity: 0 !important; }
.pd-title, .pd-welcome h1, #inspector-head h2 { text-shadow: none !important; }

/* ======================================================================
   Composer: borderless (as asked), the typing well is dark glass
   ====================================================================== */
#cmd-composer, #view-cmd.is-active #cmd-composer {
  background: transparent !important; border-color: transparent !important; box-shadow: none !important;
  backdrop-filter: none; -webkit-backdrop-filter: none;
}
#view-cmd.is-active #cmd-composer::before { display: none !important; }
#composer-ink, #view-cmd.is-active #composer-ink {
  background: rgba(8, 12, 20, .55) !important; box-shadow: none !important;
  backdrop-filter: var(--lg-blur); -webkit-backdrop-filter: var(--lg-blur);
}
#cmd-composer #composer-actions button#btn-composer-menu {
  background: var(--lg-fill) !important; border: 1px solid var(--lg-line) !important; box-shadow: none !important;
}
#cmd-composer #composer-actions button#btn-composer-menu:hover { background: var(--lg-fill-hover) !important; }
#composer-menu-wrap.is-open button#btn-composer-menu { background: var(--lg-active) !important; border-color: var(--lg-active-line) !important; }
button#cmd-send-btn, button#cmd-send-btn:hover {
  background: linear-gradient(180deg, #5cd8ff, #33bdf0) !important; border: 1px solid rgba(160, 236, 255, .5) !important;
  color: #03131c !important; box-shadow: 0 6px 18px -10px rgba(40, 200, 255, .6) !important;
}
button#cmd-send-btn:hover { background: linear-gradient(180deg, #74dfff, #42c4f2) !important; }

/* ======================================================================
   Chat
   ====================================================================== */
#cmd-chatbot .message.user, #cmd-chatbot .user.message {
  background: rgba(64, 150, 230, .2) !important; border: 1px solid rgba(120, 200, 255, .22) !important; box-shadow: none !important;
}
/* A reply that carries an agent trace is rendered by Gradio as .message.thought: a glass card with padding. */
#cmd-chatbot .message.thought, #cmd-chatbot .message-content .thought {
  padding: 16px 22px !important; border-radius: 18px !important;
  background: var(--lg-fill) !important; border: 1px solid var(--lg-line) !important; box-shadow: var(--lg-edge) !important;
  backdrop-filter: var(--lg-blur); -webkit-backdrop-filter: var(--lg-blur);
}
#cmd-chatbot .thought-group { border-radius: 16px !important; }

/* ======================================================================
   Content-based heights: panels hug their content instead of stretching to the page
   ====================================================================== */
.pd-view:not(#view-cmd) > *, .pd-ws-side > *, .pd-ws-main > * { flex-grow: 0 !important; }
.pd-ws-grid { align-items: flex-start !important; }
/* An empty feedback line still took a flex gap; hide it until it has a message. */
.block.pd-feedback:has(span.md:empty) { display: none !important; }

/* ======================================================================
   Typography for reading: neutral Segoe UI Variable, roomy lines, opaque text
   ====================================================================== */
:root, .dark, body, gradio-app {
  --font-display: "Segoe UI Variable Display", "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif;
}
body, gradio-app, .gradio-container {
  font-weight: 400 !important; font-size: 15.5px; line-height: 1.6; letter-spacing: .003em;
  font-variant-numeric: normal; text-rendering: optimizeLegibility; font-optical-sizing: auto;
  -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
}
h1, h2, h3, .pd-brand, .pd-viewtitle, .pd-welcome h1, .pd-title { font-family: var(--font-display) !important; font-weight: 650 !important; letter-spacing: -.015em !important; }
.pd-panel h2, .pd-panel h3, .pd-card-head h2, .pd-dialog-head h2, #inspector-head h2 { font-size: 20px !important; letter-spacing: -.01em !important; }
table, .pd-table, .pd-stat, .pd-stats, .mono-metric, .statbar, input[type="number"] { font-variant-numeric: tabular-nums; }
.pd-stat b { font-family: var(--font-display) !important; font-weight: 700 !important; letter-spacing: -.02em !important; }
.pd-stat .between { font-size: 13.5px !important; color: #c3d0de !important; font-weight: 550; }

label, .block-title, span[data-testid="block-info"], .label-wrap span {
  color: #e1e9f2 !important; font-size: 14px !important; font-weight: 600 !important; letter-spacing: .005em;
}
.pd-note, .block-info, .info, .pd-sub, .inspector-flat-note, .trace-kv, .pd-result p, .tool-activity { color: #b4c2d2 !important; line-height: 1.6 !important; }
.pd-note { font-size: 13.5px !important; }
button { letter-spacing: .005em; }
.gradio-container button { font-weight: 600; }

/* Chat reading measure */
#cmd-chatbot .bot.message p, #cmd-chatbot .bot.message li {
  color: #e5ecf4 !important; font-size: 16px !important; line-height: 1.75 !important; font-weight: 400 !important; letter-spacing: .004em;
}
#cmd-chatbot .bot.message li + li { margin-top: 4px; }
#cmd-chatbot .bot.message strong { color: #ffffff !important; font-weight: 650 !important; }
#cmd-chatbot .message.user *, #cmd-chatbot .user.message * { font-size: 15.5px !important; line-height: 1.6 !important; color: #f5f9fd !important; }
.tool-human-name, .pd-steps li .lbl { color: #e9eff6 !important; font-weight: 500; }
.pd-quote { color: #e6edf5 !important; line-height: 1.8 !important; }

@media (max-width: 620px) {
  .pd-tabs .tab-container[role="tablist"] button[role="tab"] { padding: 8px 12px !important; font-size: 13.5px !important; }
  #cmd-chatbot .bot.message p, #cmd-chatbot .bot.message li { font-size: 15.5px !important; }
}
"""

__all__ = ["GLASS_CSS"]
