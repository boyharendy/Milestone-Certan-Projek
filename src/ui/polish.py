"""Visual polish layer: full-bleed frame, aurora backdrop, and glass surfaces.

Loaded last in CUSTOM_CSS so it refines the base theme without touching layout logic. Every
effect is decorative; animations stop under ``prefers-reduced-motion: reduce`` (the global rule in
motion.py), leaving a still aurora.
"""

from __future__ import annotations

POLISH_CSS = """
/* ---------- Rail icons sit exactly in the centre of their circle ----------
   button.secondary adds gap: 9px between the ::before icon and the (font-size: 0) label text,
   which pushed every icon ~4.5px left of the circle's centre. */
#pd-rail button { gap: 0 !important; }
#pd-rail button::before { margin: 0 !important; }
#pd-rail {
  background: linear-gradient(180deg, #ffffff07, #ffffff02 60%, #58d9ff08) !important;
  border-right: 1px solid transparent !important;
  border-image: linear-gradient(180deg, #cee5ff05, #cee5ff1c 45%, #58d9ff2e) 1 !important;
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
}

/* ---------- Stacking: the backdrop (liquid.py, #pd-app::before/::after) sits under the content ---------- */
#pd-main { position: relative; z-index: 1; }
#pd-rail { position: relative; z-index: 6; }  /* above #pd-main so rail tooltips stay visible */

/* ---------- Header ---------- */
#pd-header { position: relative; }
#pd-header::after {
  content: ""; position: absolute; left: 25px; right: 36px; bottom: 0; height: 1px; pointer-events: none;
  background: linear-gradient(90deg, #cee5ff1c, #58d9ff30 40%, transparent);
}
.pd-pill, .pd-conn {
  background: linear-gradient(160deg, #ffffff0d, #ffffff04) !important; border: 1px solid #c4deff1f;
  box-shadow: inset 0 1px 0 #ffffff12; backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
.pd-conn { border-radius: 99px; padding: 7px 12px; }

/* ---------- Headings with a soft tide glow (solid text, so copy and contrast stay intact) ---------- */
.pd-title, .pd-welcome h1, #inspector-head h2 { color: #f4fbff; text-shadow: 0 0 28px #58d9ff40, 0 1px 0 #00000080; }
.pd-welcome h1 span { text-shadow: none; }

/* ---------- Glass surfaces ---------- */
#cmd-right-col, .pd-panel, .pd-stat, .pd-dialog, .pd-result {
  background: linear-gradient(160deg, #1a2636b8, #0e1520d9 55%, #0b1119e6) !important;
  border: 1px solid #b9dcff1f !important;
  box-shadow: inset 0 1px 0 #ffffff12, 0 24px 60px -28px #000e, 0 0 0 1px #00000040 !important;
  backdrop-filter: blur(18px) saturate(140%); -webkit-backdrop-filter: blur(18px) saturate(140%);
}
.pd-result.selected { background: linear-gradient(160deg, #16405acc, #0f2232e6) !important; border-color: #48d6ff80 !important; }
.pd-stat { position: relative; overflow: hidden; transition: transform .25s var(--ease-ui), border-color .25s; }
.pd-stat::after {
  content: ""; position: absolute; inset: auto -30% -60% auto; width: 70%; aspect-ratio: 1; border-radius: 50%; pointer-events: none;
  background: radial-gradient(circle, #28d1ff26, transparent 70%);
}
.pd-stat:hover { transform: translateY(-2px); border-color: #58d9ff55 !important; }
.pd-src, details.trace-details { background: linear-gradient(160deg, #101a27, #0a1018) !important; box-shadow: inset 0 1px 0 #ffffff0d; }
#cmd-right-col .pd-acc { border-top-color: #c4deff17 !important; }
.pd-steps li .num { background: linear-gradient(145deg, #2b3e54, #1c2a3a); box-shadow: inset 0 1px 0 #ffffff1a; }

/* ---------- Composer: glass with a glowing rim ---------- */
#cmd-composer {
  background: linear-gradient(110deg, #ffffff0a, #ffffff05 55%, #ffffff03) !important;
  border: 1px solid transparent !important;
  box-shadow: 0 22px 60px -22px #00b4ff66 !important;
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
}
#composer-ink { background: linear-gradient(180deg, #0c1018f2, #090c13f7) !important; }
#composer-ink, #composer-ink:focus-within { box-shadow: none !important; }

/* In a conversation the composer steps back: darker smoked glass, softer rim, and a glossy sheen
   across the top so it reads as a polished surface instead of a bright bar. */
#view-cmd.is-active #cmd-composer {
  background: linear-gradient(110deg, #0f2a3acc, #142333b3 55%, #1e1a3a99) !important;
  border-color: transparent !important;
  box-shadow: 0 18px 44px -26px #00b4ff38 !important;
  backdrop-filter: blur(22px) saturate(160%); -webkit-backdrop-filter: blur(22px) saturate(160%);
}
#view-cmd.is-active #cmd-composer::before {
  content: ""; position: absolute; inset: 0 0 auto 0; height: 58%; border-radius: inherit; pointer-events: none; z-index: 2;
  background:
    radial-gradient(120% 90% at 22% -30%, #ffffff1f 0, #ffffff00 55%),
    linear-gradient(180deg, #ffffff12 0, #ffffff05 46%, #ffffff00 100%);
}
#view-cmd.is-active #composer-strip { opacity: .82; transition: opacity .2s var(--ease-ui); }
#view-cmd.is-active #cmd-composer:focus-within #composer-strip, #view-cmd.is-active #composer-strip:hover { opacity: 1; }
#view-cmd.is-active #composer-ink {
  background: linear-gradient(180deg, #0d121bf0, #080b11f5) !important;
  box-shadow: none !important;
}
#view-cmd.is-active #composer-ink:focus-within { box-shadow: none !important; }

/* ---------- Conversation fills the screen ----------
   The chatbot used to be a fixed calc(100dvh - 466px), which left a band of empty space under the
   composer and a narrow 920px column. On desktop the active view is now a flex column: the chat
   grows into every spare pixel, the composer sits at the bottom, and the column is wider. */
@media (min-width: 901px) {
  #pd-main > #view-cmd.is-active {
    flex: 1 1 0% !important; min-height: 520px !important; flex-wrap: nowrap !important; padding-bottom: 22px !important; max-width: 1640px;
  }
  #view-cmd.is-active > #cmd-workspace-row { flex: 1 1 0% !important; min-height: 0 !important; align-items: stretch !important; }
  #view-cmd.is-active #cmd-left-col { flex-wrap: nowrap !important; min-height: 0 !important; }
  #view-cmd.is-active #cmd-left-col > * { flex: 0 0 auto !important; }  /* Gradio columns grow by default */
  #pd-main #view-cmd.is-active #cmd-left-col #cmd-chatbot {
    flex: 1 1 0% !important; height: auto !important; min-height: 220px !important; max-height: none !important;
  }
  #view-cmd.is-active #cmd-chatbot > .wrapper { height: 100% !important; max-height: none !important; }
  #view-cmd.is-active #cmd-right-col { align-self: stretch !important; max-height: none !important; position: static; }
}

/* ---------- Icon-only buttons: the icon is pinned to the exact centre ----------
   The label text stays in the button for screen readers (font-size 0). Pinning the ::before icon
   absolutely means the text box can never push the icon sideways, whatever the browser's font settings. */
#pd-rail button, button#cmd-send-btn, button#btn-close-inspector, button.pd-dialog-close, button#btn-composer-menu { position: relative; }
#pd-rail button::before, button#cmd-send-btn::before, button#btn-close-inspector::before,
button.pd-dialog-close::before, button#btn-composer-menu::before {
  position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -50%);
}
#pd-rail button:hover::before { transform: translate(-50%, -50%) scale(1.12); }
#pd-rail button.nav-active::before, #pd-rail button.nav-active:hover::before { transform: translate(-50%, -50%); }

/* ---------- Composer tools dropdown (Skenario, Kendali agen, Inspektor AI) ---------- */
#composer-menu-wrap { position: relative; flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; gap: 0 !important; overflow: visible !important; }
#cmd-composer #composer-actions button#btn-composer-menu {
  width: 38px !important; min-width: 38px !important; max-width: 38px !important; height: 38px !important; min-height: 38px !important;
  padding: 0 !important; border-radius: 50% !important; font-size: 0 !important; line-height: 0 !important; gap: 0 !important;
  color: #d6e6f5 !important; background: #ffffff0d !important; border: 1px solid #c4deff26 !important; box-shadow: inset 0 1px 0 #ffffff12 !important;
}
#cmd-composer #composer-actions button#btn-composer-menu:hover { background: #ffffff1a !important; color: #fff !important; }
#composer-menu-wrap.is-open button#btn-composer-menu { background: #58d9ff24 !important; border-color: #58d9ff70 !important; color: var(--accent) !important; }
button#btn-composer-menu::before { transition: transform .2s var(--ease-ui); }
#composer-menu-wrap.is-open button#btn-composer-menu::before { transform: translate(-50%, -50%) rotate(90deg); }
#composer-menu {
  display: none !important; position: absolute !important; left: 0; bottom: calc(100% + 10px); z-index: 40;
  width: 232px !important; min-width: 232px !important; padding: 6px !important; gap: 2px !important; flex-wrap: nowrap !important;
  border-radius: 16px !important; background: linear-gradient(160deg, #1b2738f7, #0e1520fc) !important; border: 1px solid #b9dcff29 !important;
  box-shadow: inset 0 1px 0 #ffffff14, 0 26px 54px -18px #000f !important; backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
}
#composer-menu-wrap.is-open #composer-menu { display: flex !important; animation: pd-menu-in .18s var(--ease-ui) both; }
#composer-menu > * { width: 100% !important; min-width: 0 !important; flex: none !important; }
#cmd-composer #composer-actions #composer-menu button {
  display: flex !important; justify-content: flex-start !important; align-items: center !important; width: 100% !important;
  padding: 10px 12px !important; min-height: 40px !important; border-radius: 11px !important; gap: 11px !important;
  font-size: 14px !important; font-weight: 550 !important; color: #d6e3ef !important; background: transparent !important; border: none !important;
}
#cmd-composer #composer-actions #composer-menu button:hover, #cmd-composer #composer-actions #composer-menu button:focus-visible { background: #ffffff12 !important; color: #fff !important; }
@keyframes pd-menu-in { from { opacity: 0; transform: translateY(6px) scale(.98); } to { opacity: 1; transform: none; } }

/* ---------- Compact composer while a conversation is open ----------
   One line: tools menu, the text box (grows up to six lines) and send. The status strip only shows
   while the agent is working, waiting for approval, stopped or in trouble. */
#view-cmd.is-active #cmd-composer { padding: 6px !important; border-radius: 26px !important; }
#view-cmd.is-active #composer-strip { min-height: 0 !important; padding: 2px 12px 7px 12px !important; }
#view-cmd.is-active #composer-strip:not(:has(.is-running, .is-waiting, .is-error, .is-stopped)) { display: none !important; }
#view-cmd.is-active .agent-status-strip { font-size: 12.5px; }
#view-cmd.is-active #composer-ink {
  display: grid !important; grid-template-columns: auto minmax(0, 1fr) auto; align-items: end; column-gap: 8px; row-gap: 0;
  padding: 6px !important; border-radius: 21px !important;
}
#view-cmd.is-active #composer-actions { display: contents !important; }
#view-cmd.is-active #composer-actions .pd-grow { display: none !important; }
#view-cmd.is-active #composer-ink > :not(#composer-actions) { grid-column: 2; grid-row: 1; min-width: 0 !important; }
#view-cmd.is-active #composer-menu-wrap { grid-column: 1; grid-row: 1; }
#view-cmd.is-active #composer-actions > :is(#cmd-send-btn, #cmd-stop-btn) { grid-column: 3; grid-row: 1; }
#view-cmd.is-active #cmd-chat-input textarea { min-height: 24px !important; font-size: 15.5px !important; line-height: 1.5 !important; padding: 7px 4px !important; }
#view-cmd.is-active button#cmd-send-btn { width: 38px !important; min-width: 38px !important; max-width: 38px !important; height: 38px !important; min-height: 38px !important; }
#view-cmd.is-active button#cmd-stop-btn { min-height: 38px !important; padding: 0 14px !important; border-radius: 19px !important; font-size: 13px !important; }

/* ---------- Operasional: stats and refresh share the first row ---------- */
#ops-top { align-items: stretch !important; gap: 16px !important; flex-wrap: nowrap !important; }
#ops-top > :first-child { flex: 1 1 auto !important; min-width: 0 !important; }
#ops-top > #btn-ops-refresh {
  flex: 0 0 auto !important; align-self: stretch !important; flex-direction: column !important; gap: 8px !important;
  border-radius: 17px !important; min-width: 112px !important; padding: 12px 16px !important;
  background: linear-gradient(160deg, #1a2636b8, #0e1520d9) !important; border: 1px solid #b9dcff1f !important;
  box-shadow: inset 0 1px 0 #ffffff12 !important;
}
#ops-top > #btn-ops-refresh:hover { border-color: #58d9ff66 !important; color: #fff !important; }
@media (max-width: 900px) {
  #ops-top { flex-wrap: wrap !important; }
  #ops-top > #btn-ops-refresh { flex: 1 1 100% !important; flex-direction: row !important; min-height: 42px !important; }
}

/* ---------- Home shortcuts as glass cards ---------- */
#cmd-quick-row { gap: 14px !important; }
#cmd-quick-row button, #cmd-quick-row > * + * button, #cmd-quick-row > button + button {
  background: linear-gradient(160deg, #ffffff0c, #ffffff03) !important; border: 1px solid #b7dfff1f !important;
  border-radius: 18px !important; padding: 13px 18px !important; box-shadow: inset 0 1px 0 #ffffff10;
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
#cmd-quick-row button:hover, #cmd-quick-row button:focus-visible {
  background: linear-gradient(160deg, #58d9ff1c, #ffffff06) !important; border-color: #58d9ff66 !important; border-radius: 18px !important;
  box-shadow: inset 0 1px 0 #ffffff1a, 0 14px 34px -16px #28d1ff80;
}

/* ---------- Chat bubbles ---------- */
#cmd-chatbot .message.user, #cmd-chatbot .user.message {
  background: linear-gradient(135deg, #22557a, #173550) !important; border: 1px solid #80d9ff2e !important;
  box-shadow: inset 0 1px 0 #ffffff17, 0 10px 28px -14px #0090ff80 !important;
}

/* ---------- Buttons, tabs, fields ---------- */
button.primary {
  background: linear-gradient(145deg, #5fdcff, #19a9e2) !important;
  box-shadow: inset 0 1px 0 #ffffff55, 0 8px 22px -10px #28d1ffaa !important;
}
button.primary:hover { background: linear-gradient(145deg, #7ae3ff, #16b8ed) !important; }
button.secondary { box-shadow: inset 0 1px 0 #ffffff0d !important; }
div[role="tablist"] button[role="tab"][aria-selected="true"], div[role="tablist"] button.selected { text-shadow: 0 0 18px #58d9ff80; }
input:not([type=checkbox]):not([type=radio]):not([type=range]), textarea { box-shadow: inset 0 1px 2px #0006 !important; }
.pd-map-frame iframe, iframe.pd-map { box-shadow: 0 24px 60px -30px #000e; }
.pd-modal { background: #020510b0 !important; }

@media (max-width: 900px) {
  #pd-rail { border-image: none !important; border-top: 1px solid var(--line) !important; z-index: 40; position: fixed !important; }
}
@media (max-width: 620px) {
  #cmd-quick-row { gap: 8px !important; }
  #cmd-quick-row button, #cmd-quick-row > * + * button, #cmd-quick-row > button + button { padding: 12px 40px 12px 14px !important; }
}
"""

__all__ = ["POLISH_CSS"]
