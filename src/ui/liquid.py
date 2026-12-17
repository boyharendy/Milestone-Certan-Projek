"""Modern Dark Liquid Glass layer for the Pusdalops dashboard (reference: the home mock-up).

Loaded last, so it is the final word on the shell, the home screen and motion. It keeps every
Gradio component and event; it only restyles them and adds client-side motion:

* One continuous midnight-navy backdrop with a slow ambient aurora (teal bottom-left, deep blue
  bottom-centre, violet bottom-right, a little blue top-right), animated with transform/opacity only.
* Home: animated orb, one headline, a glass composer with a soft cyan edge, three capsule shortcuts.
* Orb: the existing orb.png is drawn through a small WebGL shader so its inner liquid waves move
  (the rim and highlights stay put); it reacts to the agent state. Without WebGL the plain image
  stays, with a CSS float and breathing glow.
* Rail: a gradient indicator slides to the active page; header is plain text with a live MCP dot.
* Motion: staggered entrance (under 900 ms), page fade, dialog pop, home-to-chat hand-off (the orb
  flies to the assistant avatar and the composer glides to the bottom). Everything stops under
  prefers-reduced-motion and when the page is hidden.
"""

from __future__ import annotations

import json

from src.ui.cards import home_quick_tips

# Plus Jakarta Sans (display=swap: the system face shows at once and offline, the web face swaps in).
FONT_LINKS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">'
)

FONT_FAMILY = '"Plus Jakarta Sans", "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, sans-serif'

LIQUID_CSS = """
/* ======================================================================
   Design tokens (Modern Dark Liquid Glass)
   ====================================================================== */
:root, .dark, body, gradio-app {
  --lq-bg: #070b16; --lq-bg-2: #0a1424;
  --lq-accent: #15c8ff; --lq-cyan: #65e4ff;
  --lq-blue: #12548b; --lq-teal: #087d80; --lq-violet: #433b86;
  --lq-text: #f5f7fa; --lq-text-2: #94a3b8;
  --lq-glass: rgba(12, 24, 44, .42);
  --lq-glass-hover: rgba(18, 36, 62, .52);
  --lq-line: rgba(255, 255, 255, .1);
  --lq-edge: rgba(101, 228, 255, .22);
  --lq-grad: linear-gradient(150deg, #4fdcff 0%, #15c8ff 42%, #0a86d4 100%);
  --orb: clamp(132px, 20vh, 185px);
  --font-ui: """ + FONT_FAMILY + """;
  --font-display: """ + FONT_FAMILY + """;
  --accent: #15c8ff;
}
body, gradio-app, .gradio-container, button, input, textarea, select { font-family: var(--font-ui) !important; }
h1, h2, h3, .pd-brand, .pd-title, .pd-welcome h1 { font-family: var(--font-display) !important; }

/* ======================================================================
   One continuous backdrop for the whole app, with a slow ambient aurora
   ====================================================================== */
html, body { background: var(--lq-bg) !important; }
#pd-app, #pd-app.is-active { background: radial-gradient(120% 90% at 50% 0%, var(--lq-bg-2) 0, var(--lq-bg) 60%) !important; }
#pd-main::before, #pd-main::after, .gradio-container::before { content: none !important; display: none !important; }
#pd-app::before, #pd-app::after {
  content: ""; position: fixed; pointer-events: none; z-index: 0; will-change: transform, opacity;
  -webkit-mask-image: none; mask-image: none; filter: none;
}
/* Upper fields: blue at the top right, a violet haze on the left */
#pd-app::before {
  inset: -12%;
  background:
    radial-gradient(42% 40% at 92% 4%, rgba(22, 96, 160, .7) 0, rgba(18, 84, 139, .24) 45%, transparent 74%),
    radial-gradient(34% 40% at 16% 48%, rgba(67, 59, 134, .36) 0, transparent 72%),
    radial-gradient(26% 24% at 62% 30%, rgba(18, 84, 139, .12) 0, transparent 72%);
  animation: pd-bg-in .9s ease-out both, pd-aurora-drift 32s ease-in-out .9s infinite alternate;
}
/* Lower aurora: teal and cyan bottom-left, deep blue bottom-centre, violet bottom-right */
#pd-app::after {
  left: -10%; right: -10%; top: auto; bottom: -4%; height: 74%;
  background:
    radial-gradient(42% 78% at 2% 98%, rgba(14, 178, 168, .85) 0, rgba(8, 125, 128, .46) 34%, rgba(8, 125, 128, .12) 58%, transparent 78%),
    radial-gradient(22% 44% at 16% 102%, rgba(101, 228, 255, .3) 0, transparent 70%),
    radial-gradient(48% 70% at 50% 104%, rgba(34, 116, 226, .8) 0, rgba(18, 84, 139, .4) 42%, rgba(18, 84, 139, .1) 62%, transparent 78%),
    radial-gradient(40% 74% at 97% 100%, rgba(96, 86, 204, .8) 0, rgba(67, 59, 134, .38) 42%, rgba(67, 59, 134, .1) 62%, transparent 78%),
    linear-gradient(to top, rgba(18, 60, 120, .22), transparent 45%);
  background-size: auto; transform-origin: 50% 100%;
  animation: pd-bg-in-low .9s ease-out both, pd-aurora-breathe 26s ease-in-out .9s infinite alternate;
}
@keyframes pd-bg-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes pd-bg-in-low { from { opacity: 0; } to { opacity: .82; } }
@keyframes pd-aurora-drift {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  50% { transform: translate3d(1.6%, -1.4%, 0) scale(1.05); }
  100% { transform: translate3d(-1.8%, 1.2%, 0) scale(1.02); }
}
@keyframes pd-aurora-breathe {
  0% { transform: translate3d(0, 0, 0) scaleY(1); opacity: .82; }
  35% { transform: translate3d(2%, -1.5%, 0) scaleY(1.06); opacity: 1; }
  70% { transform: translate3d(-1.5%, -.5%, 0) scaleY(.96); opacity: .74; }
  100% { transform: translate3d(1%, 1%, 0) scaleY(1.02); opacity: .9; }
}

/* ======================================================================
   Rail: transparent, hairline, outline icons, gradient indicator that slides
   ====================================================================== */
#pd-app #pd-rail {
  gap: 16px !important; padding: 24px 0 22px !important;
  background: rgba(7, 11, 22, .28) !important; border-right: 1px solid rgba(255, 255, 255, .06) !important; border-image: none !important;
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
  animation: pd-rail-in .6s var(--ease-ui) backwards;
}
#pd-app #pd-rail .pd-logo { margin-bottom: 20px; color: #cfeeff; }
#pd-app #pd-rail button {
  width: 52px !important; height: 52px !important; min-width: 52px !important; max-width: 52px !important; min-height: 52px !important;
  color: rgba(232, 240, 250, .82) !important; z-index: 1;
  backdrop-filter: none !important; -webkit-backdrop-filter: none !important;  /* a blurred backdrop drew a disc over the aurora */
  transition: color .3s var(--ease-ui), background-color .3s var(--ease-ui) !important;
}
#pd-app #pd-rail button::before { width: 24px !important; height: 24px !important; -webkit-mask-size: 24px 24px !important; mask-size: 24px 24px !important; transition: transform .25s var(--ease-ui) !important; }
#pd-app #pd-rail button:not(.nav-active):hover { background: rgba(255, 255, 255, .06) !important; border: none !important; color: #fff !important; }
#pd-app #pd-rail button:hover::before { transform: translate(-50%, -50%) scale(1.08) !important; }
#pd-app #pd-rail button.nav-active, #pd-app #pd-rail button.nav-active:hover {
  color: #fff !important; border: none !important; animation: none !important;
  background: var(--lq-grad) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .28), 0 8px 24px -8px rgba(21, 200, 255, .65), 0 0 26px -6px rgba(21, 200, 255, .5) !important;
}
/* With the sliding indicator the button itself stays clear, so there is never a double ring */
#pd-app #pd-rail.has-indicator button.nav-active, #pd-app #pd-rail.has-indicator button.nav-active:hover { background: transparent !important; box-shadow: none !important; }
#pd-app #pd-rail > #pd-nav-indicator {
  position: absolute !important; left: 0; top: 0; width: var(--ind-w, 52px) !important; height: var(--ind-h, 52px) !important;
  border-radius: 50%; z-index: 0; pointer-events: none;
  background: var(--lq-grad);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .28), 0 8px 24px -8px rgba(21, 200, 255, .65), 0 0 26px -6px rgba(21, 200, 255, .5);
  transition: transform .3s var(--ease-ui), opacity .3s var(--ease-ui); opacity: 0;
}
#pd-app #pd-rail.has-indicator > #pd-nav-indicator { opacity: 1; }
#pd-app #pd-rail button:focus-visible { box-shadow: 0 0 0 2px var(--lq-bg), 0 0 0 4px var(--lq-cyan) !important; }
#pd-app .pd-avatar {
  width: 50px; height: 50px; font-size: 15px; font-weight: 700; letter-spacing: .02em; color: #f5f7fa;
  background: linear-gradient(160deg, rgba(40, 56, 80, .9), rgba(18, 26, 40, .9)) !important;
  border: 1px solid rgba(255, 255, 255, .1) !important; box-shadow: 0 8px 20px -10px rgba(0, 0, 0, .8) !important;
}
@keyframes pd-rail-in { from { opacity: 0; transform: translateX(-14px); } to { opacity: 1; transform: none; } }

/* ======================================================================
   Header: plain breadcrumb, live MCP dot, divider, simulation marker
   ====================================================================== */
#pd-main > #pd-header { padding: 0 36px 0 32px !important; min-height: 72px; animation: pd-fade .5s ease-out .1s backwards; }
#pd-header .pd-head { min-height: 72px; }
#pd-header::after { left: 32px !important; right: 36px !important; background: rgba(255, 255, 255, .08) !important; }
.pd-crumbs { gap: 14px; }
.pd-brand { font-size: 20px !important; font-weight: 700 !important; color: var(--lq-text); letter-spacing: -.015em !important; }
.pd-sep { color: rgba(148, 163, 184, .55); font-size: 20px; font-weight: 300; }
.pd-crumb { font-size: 17.5px; font-weight: 500; color: #d3dbe6; }
.pd-head-right { gap: 0 !important; }
#pd-header .pd-conn, #pd-header .pd-pill {
  display: inline-flex; align-items: center; gap: 10px; padding: 0 !important; border: none !important; border-radius: 0 !important;
  background: none !important; box-shadow: none !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important;
  font-size: 16px; font-weight: 500; color: #e6ecf3; white-space: nowrap;
}
#pd-header .pd-pill svg { width: 20px; height: 20px; color: #e6ecf3; }
.pd-head-div { width: 1px; height: 28px; margin: 0 22px; background: rgba(255, 255, 255, .14); flex: none; }
#pd-header .pd-conn .dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }
#pd-header .pd-conn.good .dot { background: #2fe0b0; box-shadow: 0 0 10px rgba(47, 224, 176, .6); animation: pd-dot-breathe 2.8s ease-in-out infinite; }
#pd-header .pd-conn.warn .dot { background: #ffca7b; box-shadow: none; animation: none; }
@keyframes pd-dot-breathe {
  0%, 100% { opacity: .75; transform: scale(.88); box-shadow: 0 0 4px rgba(47, 224, 176, .35); }
  50% { opacity: 1; transform: scale(1.08); box-shadow: 0 0 12px rgba(47, 224, 176, .75); }
}

/* ======================================================================
   Home: orb, one headline, composer, capsules, centred and roomy
   ====================================================================== */
#pd-main > #view-cmd.is-idle {
  max-width: 1000px !important; width: 100% !important; margin: 0 auto !important;
  padding: 0 30px clamp(34px, 7vh, 72px) !important; min-height: calc(100dvh - 74px); justify-content: center;
}
#pd-main #cmd-welcome { padding: 0 0 clamp(26px, 5vh, 54px) !important; }
.pd-welcome .pd-orb-wrap {
  width: var(--orb) !important; margin: 0 auto clamp(18px, 3vh, 28px) !important; cursor: default;
  transition: transform .35s var(--ease-ui);
}
.pd-welcome .pd-orb-wrap::after { content: none !important; display: none !important; }  /* no extra ring */
.pd-welcome .pd-orb-wrap::before {
  inset: -18% !important;
  background: radial-gradient(circle, rgba(58, 130, 255, .34) 0, rgba(122, 92, 255, .16) 36%, rgba(21, 200, 255, .07) 52%, transparent 70%) !important;
  animation: pd-breathe 6s ease-in-out infinite !important; transition: filter .35s var(--ease-ui);
}
.pd-welcome .pd-orb-wrap:hover { transform: scale(1.04); }
.pd-welcome .pd-orb-wrap:hover::before { filter: brightness(1.35); }
.pd-welcome .pd-orb-wrap .orb {
  position: absolute; inset: 0; width: 100% !important; height: 100% !important; margin: 0 !important;
  animation: pd-orb-css 9s ease-in-out infinite alternate !important; filter: drop-shadow(0 12px 30px rgba(21, 86, 161, .35));
  transition: opacity .5s var(--ease-ui);
}
.pd-welcome .pd-orb-gl { position: absolute; inset: 0; width: 100%; height: 100%; display: block; opacity: 0; transition: opacity .5s var(--ease-ui); filter: drop-shadow(0 12px 30px rgba(21, 86, 161, .35)); }
.pd-orb-wrap.gl-on .orb { opacity: 0; animation: none !important; }
.pd-orb-wrap.gl-on .pd-orb-gl { opacity: 1; }
@keyframes pd-orb-css {
  from { filter: drop-shadow(0 12px 30px rgba(21, 86, 161, .35)) hue-rotate(-10deg) saturate(1.02); }
  to { filter: drop-shadow(0 12px 34px rgba(58, 123, 255, .45)) hue-rotate(14deg) saturate(1.18); }
}
@keyframes pd-float { 0%, 100% { translate: 0 0; } 50% { translate: 0 -5px; } }
@keyframes pd-breathe { 0%, 100% { opacity: .6; scale: .94; } 50% { opacity: 1; scale: 1.05; } }
.pd-welcome h1 {
  font-size: clamp(32px, 2.75vw, 48px) !important; font-weight: 650 !important; letter-spacing: -.028em !important;
  line-height: 1.12 !important; color: var(--lq-text) !important; margin: 0 !important; text-shadow: none !important;
}

/* Glass composer: navy glass, soft cyan edge, inner highlight; focus adds a soft cyan glow */
#pd-main #view-cmd #cmd-composer {
  width: 100%; max-width: 940px; margin: 0 auto; padding: 0 !important; gap: 0 !important; border-radius: 32px !important;
  background: linear-gradient(180deg, rgba(16, 34, 58, .5), rgba(8, 18, 34, .58)) !important;
  border: 1px solid var(--lq-edge) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .09), inset 0 0 22px rgba(101, 228, 255, .04), 0 26px 60px -34px rgba(21, 200, 255, .4) !important;
  backdrop-filter: blur(24px) saturate(140%); -webkit-backdrop-filter: blur(24px) saturate(140%);
  transition: border-color .3s var(--ease-ui), box-shadow .3s var(--ease-ui) !important;
}
#pd-main #view-cmd #cmd-composer:hover { border-color: rgba(101, 228, 255, .34) !important; }
#pd-main #view-cmd #cmd-composer:focus-within {
  border-color: rgba(101, 228, 255, .5) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .1), inset 0 0 22px rgba(101, 228, 255, .06), 0 0 0 4px rgba(21, 200, 255, .07), 0 0 42px -10px rgba(21, 200, 255, .42) !important;
}
#pd-main #view-cmd #cmd-composer::before, #pd-main #view-cmd #cmd-composer::after { content: none !important; display: none !important; }
#pd-main #view-cmd #composer-ink {
  background: transparent !important; box-shadow: none !important; border: none !important; border-radius: inherit !important;
  backdrop-filter: none !important; -webkit-backdrop-filter: none !important; padding: 22px 22px 22px 24px !important; gap: 10px !important;
}
#pd-main #view-cmd #cmd-chat-input textarea {
  font-size: 18px !important; line-height: 1.5 !important; padding: 4px 16px !important; min-height: 66px !important; color: var(--lq-text) !important;
  transition: height .2s var(--ease-ui) !important;
}
#pd-main #view-cmd #cmd-chat-input textarea::placeholder { color: #8c9bb0 !important; }
/* The status line only appears while there is something to say */
#pd-main #view-cmd.is-idle #composer-strip:not(:has(.is-running, .is-waiting, .is-error, .is-stopped, .is-done)) { display: none !important; }
#pd-main #view-cmd.is-idle #composer-strip { padding: 14px 24px 0 !important; min-height: 0 !important; }

/* Ellipsis (tools) and send: two 52px circles */
#pd-main #cmd-composer #composer-actions button#btn-composer-menu {
  width: 52px !important; min-width: 52px !important; max-width: 52px !important; height: 52px !important; min-height: 52px !important;
  background: rgba(255, 255, 255, .06) !important; border: 1px solid rgba(255, 255, 255, .1) !important; color: #eef4fa !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .06) !important;
  transition: background-color .25s var(--ease-ui), border-color .25s var(--ease-ui), transform .2s var(--ease-ui) !important;
}
#pd-main #cmd-composer #composer-actions button#btn-composer-menu:hover { background: rgba(255, 255, 255, .1) !important; border-color: rgba(255, 255, 255, .18) !important; }
#pd-main #cmd-composer #composer-menu-wrap.is-open button#btn-composer-menu { background: rgba(21, 200, 255, .14) !important; border-color: rgba(101, 228, 255, .45) !important; color: var(--lq-cyan) !important; }
#pd-main button#btn-composer-menu::before { width: 22px !important; height: 22px !important; -webkit-mask-size: 22px 22px !important; mask-size: 22px 22px !important; }
#pd-main #view-cmd button#cmd-send-btn, #pd-main #view-cmd button#cmd-send-btn:hover {
  width: 52px !important; min-width: 52px !important; max-width: 52px !important; height: 52px !important; min-height: 52px !important;
  border-radius: 50% !important; padding: 0 !important; border: none !important; color: #fff !important;
  background: var(--lq-grad) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .35), 0 8px 24px -8px rgba(21, 200, 255, .65) !important;
  transition: transform .2s var(--ease-ui), box-shadow .25s var(--ease-ui), filter .25s var(--ease-ui) !important;
  animation: pd-swap-in .28s var(--ease-ui) backwards;
}
#pd-main #view-cmd button#cmd-send-btn:not(:disabled):hover { transform: scale(1.06); filter: brightness(1.08); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .4), 0 10px 30px -8px rgba(21, 200, 255, .8) !important; }
#pd-main #view-cmd button#cmd-send-btn:not(:disabled):active { transform: scale(.94); }
#pd-main #view-cmd button#cmd-send-btn:disabled { filter: saturate(.5) brightness(.75); }
#pd-main button#cmd-send-btn::before { width: 22px !important; height: 22px !important; -webkit-mask-size: 22px 22px !important; mask-size: 22px 22px !important; }
/* While the agent streams, send turns into a stop button with a turning cyan ring */
#pd-main #view-cmd button#cmd-stop-btn, #pd-main #view-cmd button#cmd-stop-btn:hover {
  position: relative; width: 52px !important; min-width: 52px !important; max-width: 52px !important; height: 52px !important; min-height: 52px !important;
  border-radius: 50% !important; padding: 0 !important; font-size: 0 !important; line-height: 0 !important; gap: 0 !important; color: #fff !important;
  background: rgba(255, 255, 255, .08) !important; border: 1px solid rgba(255, 255, 255, .16) !important; box-shadow: none !important;
  transition: transform .2s var(--ease-ui), background-color .25s var(--ease-ui) !important;
  animation: pd-swap-in .3s var(--ease-ui) backwards;
}
#pd-main #view-cmd button#cmd-stop-btn:hover { background: rgba(255, 255, 255, .13) !important; transform: scale(1.06); }
#pd-main #view-cmd button#cmd-stop-btn:active { transform: scale(.94); }
#pd-main button#cmd-stop-btn::before { position: absolute; left: 50%; top: 50%; margin: 0 !important; transform: translate(-50%, -50%); width: 16px !important; height: 16px !important; -webkit-mask-size: 16px 16px !important; mask-size: 16px 16px !important; }
#pd-main button#cmd-stop-btn::after {
  content: ""; position: absolute; inset: -3px; border-radius: 50%; padding: 2px; pointer-events: none;
  background: conic-gradient(from 0deg, rgba(101, 228, 255, 0) 0 55%, rgba(101, 228, 255, .9) 82%, #15c8ff 100%);
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0);
  animation: pd-spin 1.2s linear infinite;
}
@keyframes pd-swap-in { from { opacity: 0; transform: scale(.7) rotate(-20deg); } to { opacity: 1; transform: none; } }

/* Tools menu: same float glass, opens with a small scale */
#pd-main #composer-menu {
  width: 248px !important; min-width: 248px !important; border-radius: 18px !important; padding: 6px !important;
  background: rgba(13, 22, 38, .92) !important; border: 1px solid rgba(255, 255, 255, .1) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .06), 0 26px 60px -24px rgba(0, 0, 0, .8) !important;
  backdrop-filter: blur(28px) saturate(140%); -webkit-backdrop-filter: blur(28px) saturate(140%);
  transform-origin: 0 100%;
}
#pd-main #composer-menu-wrap.is-open #composer-menu { animation: pd-pop .24s var(--ease-ui) both !important; }
#pd-main #cmd-composer #composer-actions #composer-menu button { font-size: 14.5px !important; font-weight: 550 !important; min-height: 42px !important; }
#pd-main #cmd-composer #composer-actions #composer-menu button::before { color: var(--lq-cyan); }

/* Three capsule shortcuts; the full hint is a tooltip on hover and keyboard focus */
#pd-main #cmd-quick-row {
  display: flex !important; flex-direction: row !important; flex-wrap: wrap !important; justify-content: center !important; gap: 16px !important;
  grid-template-columns: none !important; margin: clamp(26px, 4.6vh, 44px) auto 0 !important; width: 100%; max-width: 940px;
}
#pd-main #cmd-quick-row > * { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
#pd-main #cmd-quick-row button {
  display: inline-flex !important; align-items: center !important; gap: 12px !important; position: relative;
  height: 48px !important; min-height: 48px !important; padding: 0 24px 0 20px !important; border-radius: 999px !important;
  white-space: nowrap !important; text-align: left !important; font-size: 16.5px !important; font-weight: 600 !important; line-height: 1 !important;
  color: var(--lq-text) !important; letter-spacing: -.005em;
  background: rgba(10, 22, 40, .38) !important; border: 1px solid rgba(255, 255, 255, .14) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .06) !important;
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  transition: transform .3s var(--ease-ui), background-color .3s var(--ease-ui), border-color .3s var(--ease-ui), box-shadow .3s var(--ease-ui) !important;
}
#pd-main #cmd-quick-row button::first-line { font-size: inherit; line-height: inherit; color: inherit; font-weight: inherit; letter-spacing: inherit; }
#pd-main #cmd-quick-row button::before {
  margin: 0 !important; color: var(--lq-cyan) !important; vertical-align: 0;
  width: 22px !important; height: 22px !important; -webkit-mask-size: 22px 22px !important; mask-size: 22px 22px !important;
}
#pd-main #cmd-quick-row button:hover, #pd-main #cmd-quick-row button:focus-visible {
  transform: translateY(-3px) !important; background: var(--lq-glass-hover) !important; border-color: rgba(101, 228, 255, .42) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .08), 0 12px 28px -16px rgba(21, 200, 255, .6) !important;
}
#pd-main #cmd-quick-row button:active { transform: translateY(-1px) scale(.97) !important; }
#pd-main #cmd-quick-row button::after {
  content: attr(data-tip); position: absolute; left: 50%; top: calc(100% + 12px); z-index: 30; pointer-events: none;
  width: max-content; max-width: 260px; white-space: normal; text-align: center;
  padding: 8px 12px; border-radius: 12px; font-size: 13px; font-weight: 500; line-height: 1.4; color: #dfe7f1;
  background: rgba(13, 22, 38, .94); border: 1px solid rgba(255, 255, 255, .1); box-shadow: 0 16px 34px -16px rgba(0, 0, 0, .8);
  opacity: 0; transform: translate(-50%, -4px); transition: opacity .2s var(--ease-ui), transform .25s var(--ease-ui);
}
#pd-main #cmd-quick-row button:not([data-tip])::after { content: none; }
#pd-main #cmd-quick-row button:is(:hover, :focus-visible)::after { opacity: 1; transform: translate(-50%, 0); transition-delay: .25s; }

/* Entrance on first open and on every return to the home: total under 900 ms */
#view-cmd.is-idle .pd-welcome .pd-orb-wrap { animation: pd-orb-in .6s var(--ease-ui) backwards, pd-float 6s ease-in-out .6s infinite !important; }
#view-cmd.is-idle .pd-welcome h1 { animation: pd-fade-up .55s var(--ease-ui) .08s backwards !important; }
#view-cmd.is-idle #cmd-composer { animation: pd-fade-up .55s var(--ease-ui) .16s backwards !important; }
#view-cmd.is-idle #cmd-quick-row > * { animation: pd-fade-up .5s var(--ease-ui) backwards !important; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(1) { animation-delay: .24s !important; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(2) { animation-delay: .32s !important; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(3) { animation-delay: .4s !important; }
@keyframes pd-orb-in { from { opacity: 0; scale: .88; } to { opacity: 1; scale: 1; } }
@keyframes pd-fade-up { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@keyframes pd-fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes pd-pop { from { opacity: 0; transform: scale(.98) translateY(4px); filter: blur(2px); } to { opacity: 1; transform: none; filter: none; } }

/* ======================================================================
   Home to conversation hand-off
   ====================================================================== */
body.pd-sending #view-cmd.is-idle #cmd-welcome { animation: pd-fade-out-up .35s var(--ease-ui) forwards !important; }
body.pd-sending #view-cmd.is-idle #cmd-quick-row { animation: pd-fade-out-down .3s var(--ease-ui) forwards !important; }
@keyframes pd-fade-out-up { to { opacity: 0; transform: translateY(-14px); } }
@keyframes pd-fade-out-down { to { opacity: 0; transform: translateY(10px); } }
/* The composer glides to the bottom through JS (FLIP); no CSS jump on top of it */
#view-cmd.is-active #cmd-composer { animation: none !important; }
#view-cmd.is-active #cmd-conv-head { animation: pd-fade .4s ease-out backwards !important; }
#view-cmd.is-active #cmd-chatbot { animation: pd-fade-up .45s var(--ease-ui) .06s backwards !important; }
#view-cmd.is-active #cmd-right-col { animation: pd-inspector-in .45s var(--ease-ui) .1s backwards !important; }
@keyframes pd-inspector-in { from { opacity: 0; transform: translateX(26px); } to { opacity: 1; transform: none; } }
.pd-orb-ghost {
  position: fixed; z-index: 200; pointer-events: none; border-radius: 50%; object-fit: contain;
  filter: drop-shadow(0 8px 22px rgba(21, 120, 220, .45)); will-change: transform, opacity;
}

/* Compact composer in a conversation: same glass and edge, one line */
#pd-main #view-cmd.is-active #cmd-composer { max-width: none; border-radius: 28px !important; padding: 0 !important; }
#pd-main #view-cmd.is-active #composer-ink { padding: 8px !important; border-radius: 28px !important; }
#pd-main #view-cmd.is-active #cmd-chat-input textarea { min-height: 26px !important; font-size: 16px !important; padding: 9px 6px !important; }
#pd-main #view-cmd.is-active #composer-strip { padding: 8px 18px 0 !important; }
#pd-main #view-cmd.is-active button#cmd-send-btn, #pd-main #view-cmd.is-active button#cmd-stop-btn,
#pd-main #view-cmd.is-active #composer-actions button#btn-composer-menu {
  width: 44px !important; min-width: 44px !important; max-width: 44px !important; height: 44px !important; min-height: 44px !important;
}

/* ======================================================================
   Agent states on the assistant avatar (the orb in the chat)
   ====================================================================== */
#cmd-chatbot .avatar-container img, #cmd-chatbot .avatar-image { animation: none !important; transition: filter .6s var(--ease-ui); }
#cmd-chatbot .avatar-container { border-radius: 50%; }
html[data-agent="thinking"] #cmd-chatbot .bot-row:last-of-type .avatar-container img { animation: pd-avatar-think 2.2s ease-in-out infinite !important; }
html[data-agent="streaming"] #cmd-chatbot .bot-row:last-of-type .avatar-container img { animation: pd-avatar-flow 3s linear infinite !important; }
html.pd-agent-done #cmd-chatbot .bot-row:last-of-type .avatar-container img { animation: pd-avatar-done 1.1s var(--ease-ui) 1 !important; }
html[data-agent="error"] #cmd-chatbot .bot-row:last-of-type .avatar-container img { filter: drop-shadow(0 0 8px rgba(255, 190, 90, .85)) sepia(.35) saturate(1.3) !important; }
@keyframes pd-avatar-think {
  0%, 100% { filter: drop-shadow(0 0 2px rgba(21, 200, 255, .3)) brightness(1); scale: 1; }
  50% { filter: drop-shadow(0 0 10px rgba(101, 228, 255, .85)) brightness(1.2); scale: 1.06; }
}
@keyframes pd-avatar-flow {
  0% { filter: drop-shadow(0 0 6px rgba(101, 228, 255, .7)) hue-rotate(0deg) brightness(1.12); }
  50% { filter: drop-shadow(0 0 9px rgba(140, 110, 255, .75)) hue-rotate(28deg) brightness(1.2); }
  100% { filter: drop-shadow(0 0 6px rgba(101, 228, 255, .7)) hue-rotate(0deg) brightness(1.12); }
}
@keyframes pd-avatar-done {
  0% { filter: drop-shadow(0 0 0 rgba(101, 228, 255, 0)); scale: 1; }
  35% { filter: drop-shadow(0 0 14px rgba(101, 228, 255, .9)) brightness(1.3); scale: 1.08; }
  100% { filter: drop-shadow(0 0 0 rgba(101, 228, 255, 0)); scale: 1; }
}

/* ======================================================================
   Page, dialog, accordion transitions
   ====================================================================== */
#view-map, #view-kb, #view-ops { animation: pd-view-in .32s var(--ease-ui) backwards !important; }
@keyframes pd-view-in { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
.pd-view.pd-leaving { opacity: 0 !important; transform: translateY(-8px) !important; pointer-events: none;
  transition: opacity .22s var(--ease-ui), transform .22s var(--ease-ui) !important; }
.pd-modal:not(.hide) { animation: pd-fade .25s ease-out both; }
.pd-modal .pd-dialog { animation: pd-pop .3s var(--ease-ui) both; }
.pd-modal { background: rgba(3, 6, 14, .5) !important; backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); }
.pd-dialog { border-radius: 24px !important; }
.pd-dialog-sec { font-size: 13px !important; font-weight: 600 !important; text-transform: uppercase; letter-spacing: .08em !important; color: var(--lq-text-2) !important; margin: 6px 0 -4px !important; }
.pd-dialog .block.pd-focus-ring { border-radius: 14px; animation: pd-focus-ring 1.4s var(--ease-ui) 1; }
@keyframes pd-focus-ring { 0% { box-shadow: 0 0 0 0 rgba(101, 228, 255, 0); } 30% { box-shadow: 0 0 0 4px rgba(101, 228, 255, .35); } 100% { box-shadow: 0 0 0 0 rgba(101, 228, 255, 0); } }
#cmd-right-col .pd-acc > :not(button) { animation: pd-acc-in .28s var(--ease-ui) both; transform-origin: 50% 0; }
@keyframes pd-acc-in { from { opacity: 0; transform: scale(.98) translateY(-4px); } to { opacity: 1; transform: none; } }

/* Primary buttons share the cyan-blue gradient; glass panels pick up the new accent */
button.primary { background: var(--lq-grad) !important; border: none !important; color: #021018 !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .35), 0 8px 22px -12px rgba(21, 200, 255, .7) !important;
  transition: transform .2s var(--ease-ui), filter .2s var(--ease-ui), box-shadow .2s var(--ease-ui) !important; }
button.primary:hover { filter: brightness(1.08); }
button.primary:active { transform: scale(.97); }
button.secondary:active, button.stop:active { transform: scale(.97); }

/* ======================================================================
   Responsive
   ====================================================================== */
@media (max-height: 800px) and (min-width: 901px) {
  :root, .dark, body, gradio-app { --orb: clamp(120px, 19vh, 160px); }
  #pd-main > #pd-header, #pd-header .pd-head { min-height: 64px; }
  #pd-main #view-cmd.is-idle #composer-ink { padding: 18px 20px 18px 22px !important; }
  #pd-main #view-cmd.is-idle #cmd-chat-input textarea { min-height: 52px !important; }
}
@media (max-width: 1100px) {
  #pd-main #cmd-quick-row { gap: 12px !important; }
}
@media (max-width: 900px) {
  #pd-app::after { height: 56%; bottom: -4%; }
  #pd-app #pd-rail {
    background: rgba(8, 13, 24, .86) !important; border-right: none !important; border-top: 1px solid rgba(255, 255, 255, .07) !important;
    padding: 8px 8px calc(8px + env(safe-area-inset-bottom)) !important; gap: 0 !important; animation: none;
  }
  #pd-app #pd-rail button { width: 48px !important; height: 48px !important; min-width: 48px !important; max-width: 48px !important; min-height: 48px !important; }
  #pd-main > #pd-header { padding: 0 22px !important; }
  #pd-header::after { left: 22px !important; right: 22px !important; }
  #pd-main > #view-cmd.is-idle { padding: 18px 22px 28px !important; min-height: calc(100dvh - 72px - 74px); }
  .pd-head-div { margin: 0 14px; }
}
@media (max-width: 620px) {
  :root, .dark, body, gradio-app { --orb: clamp(104px, 15dvh, 140px); }
  .pd-brand { font-size: 16px !important; }
  #pd-header .pd-conn, #pd-header .pd-pill { font-size: 13.5px; }
  .pd-head-div { margin: 0 10px; height: 20px; }
  .pd-welcome h1 { font-size: clamp(26px, 7.4vw, 32px) !important; }
  #pd-main > #view-cmd.is-idle { padding: 12px 16px 24px !important; }
  #pd-main #view-cmd #cmd-composer { border-radius: 26px !important; }
  #pd-main #view-cmd.is-idle #composer-ink { padding: 14px 14px 14px 14px !important; }
  #pd-main #view-cmd.is-idle #cmd-chat-input textarea { font-size: 16px !important; min-height: 52px !important; padding: 4px 8px !important; }
  #pd-main #view-cmd.is-idle button#cmd-send-btn, #pd-main #view-cmd.is-idle #composer-actions button#btn-composer-menu {
    width: 46px !important; min-width: 46px !important; max-width: 46px !important; height: 46px !important; min-height: 46px !important;
  }
  #pd-main #cmd-quick-row { gap: 10px !important; margin-top: 22px !important; }
  #pd-main #cmd-quick-row button { height: 44px !important; min-height: 44px !important; padding: 0 16px 0 14px !important; font-size: 14.5px !important; gap: 9px !important; }
  #pd-main #cmd-quick-row button::before { width: 19px !important; height: 19px !important; -webkit-mask-size: 19px 19px !important; mask-size: 19px 19px !important; }
  #pd-main #cmd-quick-row button::after { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""

# Client side: capsule tooltips, sliding rail indicator, page fade, the WebGL orb with agent states,
# and the home-to-chat hand-off. One MutationObserver, throttled to a frame; nothing runs twice.
LIQUID_JS = (
    """
<script>
(function () {
  if (window.__pdLiquid) return; window.__pdLiquid = true;
  var TIPS = """
    + json.dumps(home_quick_tips(), ensure_ascii=False)
    + """;
  var EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';
  var reduceQ = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  function still() { return !!(reduceQ && reduceQ.matches); }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  var root = document.documentElement;

  /* ---------- Capsule tooltips and icon-only labels ---------- */
  function labelThings() {
    Object.keys(TIPS).forEach(function (id) {
      var b = document.getElementById(id);
      if (b && TIPS[id] && b.getAttribute('data-tip') !== TIPS[id]) { b.setAttribute('data-tip', TIPS[id]); b.setAttribute('aria-description', TIPS[id]); }
    });
    var stop = document.getElementById('cmd-stop-btn');
    if (stop && stop.getAttribute('aria-label') !== 'Hentikan') { stop.setAttribute('aria-label', 'Hentikan'); stop.setAttribute('title', 'Hentikan'); }
  }

  /* ---------- Rail: one gradient indicator slides to the active page ---------- */
  var indicator = null;
  function placeIndicator(animate) {
    var rail = document.getElementById('pd-rail'); if (!rail) return;
    var active = rail.querySelector('button.nav-active'); if (!active) return;
    if (!indicator || !rail.contains(indicator)) {
      indicator = document.createElement('span'); indicator.id = 'pd-nav-indicator'; indicator.setAttribute('aria-hidden', 'true');
      rail.insertBefore(indicator, rail.firstChild); animate = false;
    }
    var rr = rail.getBoundingClientRect(), ar = active.getBoundingClientRect();
    if (!ar.width) return;
    var x = ar.left - rr.left + rail.scrollLeft, y = ar.top - rr.top + rail.scrollTop;
    var key = [Math.round(x), Math.round(y), Math.round(ar.width), Math.round(ar.height)].join(',');
    if (indicator.__k === key && rail.classList.contains('has-indicator')) return;  // nothing moved: write nothing
    indicator.__k = key;
    if (!animate) indicator.style.transition = 'none';
    indicator.style.setProperty('--ind-w', ar.width + 'px'); indicator.style.setProperty('--ind-h', ar.height + 'px');
    indicator.style.transform = 'translate(' + x + 'px,' + y + 'px)';
    if (!animate) { indicator.getBoundingClientRect(); indicator.style.transition = ''; }
    rail.classList.add('has-indicator');
  }
  var lastActiveId = null;
  function syncIndicator() {
    var a = $('#pd-rail button.nav-active');
    var id = a ? a.id : null;
    placeIndicator(id !== lastActiveId && lastActiveId !== null);
    lastActiveId = id;
  }
  window.addEventListener('resize', function () { placeIndicator(false); });

  /* ---------- Page fade: the open page fades out while the next one loads ---------- */
  var leaveTimer = null;
  function visibleView() { return $$('.pd-view').filter(function (v) { return v.offsetParent !== null && !v.classList.contains('hide'); })[0]; }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('#pd-rail button.nav-item, #btn-open-kb');
    if (!b || b.classList.contains('nav-active') || still()) return;
    var v = visibleView(); if (!v) return;
    v.classList.add('pd-leaving');
    clearTimeout(leaveTimer); leaveTimer = setTimeout(clearLeaving, 900);
  }, true);
  function clearLeaving() { $$('.pd-view.pd-leaving').forEach(function (v) { v.classList.remove('pd-leaving'); }); }

  /* ---------- Settings dialog: each menu item focuses its own section ---------- */
  var focusTarget = null;
  document.addEventListener('click', function (e) {
    if (!e.target.closest) return;
    if (e.target.closest('#btn-reasoning-settings')) focusTarget = '#agent-max-steps';
    else if (e.target.closest('#btn-agent-settings')) focusTarget = '#agent-hitl';
  }, true);
  function focusSection() {
    if (!focusTarget) return;
    var m = document.getElementById('modal-agent');
    if (!m || m.classList.contains('hide') || !m.getClientRects().length) return;
    var block = $(focusTarget, m); focusTarget = null;
    if (!block) return;
    setTimeout(function () {
      var ctl = block.querySelector('input[type=range], input[type=checkbox], input');
      if (ctl) ctl.focus({ preventScroll: true });
      block.classList.remove('pd-focus-ring'); void block.offsetWidth; block.classList.add('pd-focus-ring');
      block.scrollIntoView({ block: 'nearest', behavior: still() ? 'auto' : 'smooth' });
    }, 160);
  }

  /* ---------- Agent state: idle, thinking, streaming, done (one pulse), error (amber, brief) ---------- */
  var agent = 'idle', errTimer = null, lastStrip = '';
  function setAgent(s) {
    if (s === agent) return;
    agent = s; root.setAttribute('data-agent', s);
    if (s === 'done') { root.classList.remove('pd-agent-done'); void root.offsetWidth; root.classList.add('pd-agent-done'); orb.pulse = 1;
      setTimeout(function () { root.classList.remove('pd-agent-done'); if (agent === 'done') setAgent('idle'); }, 1300); }
    if (s === 'error') { clearTimeout(errTimer); errTimer = setTimeout(function () { if (agent === 'error') setAgent('idle'); }, 5000); }
  }
  // The server labels each frame: "Mengalirkan ..." while answer tokens stream, other running labels
  // while the agent reasons or calls tools.
  function readStrip() {
    var st = $('#agent-status-slot .agent-status-strip'); if (!st) return;
    var c = st.className, label = (st.textContent || '').trim(), key = c + '|' + label;
    if (key === lastStrip) return; lastStrip = key;
    if (/is-running/.test(c)) setAgent(/^Mengalirkan/.test(label) ? 'streaming' : 'thinking');
    else if (/is-error|is-stopped/.test(c)) setAgent(/is-error/.test(c) ? 'error' : 'idle');
    else if (/is-done|is-waiting/.test(c)) { if (agent === 'thinking' || agent === 'streaming') setAgent('done'); }
    else setAgent('idle');
  }

  /* ---------- WebGL orb ---------- */
  var orb = { canvas: null, gl: null, raf: 0, visible: true, energy: 0, amber: 0, pulse: 0, hover: 0, hoverT: 0, t0: 0, last: 0, io: null };
  var texSource = null, texLoading = false;
  var VS = 'attribute vec2 p; varying vec2 v; void main(){ v = p * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }';
  var FS = [
    'precision mediump float;',
    'uniform sampler2D u_tex; uniform float u_t, u_energy, u_amber, u_pulse, u_hover;',
    'varying vec2 v;',
    'void main(){',
    '  vec2 c = v - 0.5; float r = length(c) * 2.0;',
    '  float t = u_t * (0.24 + 0.55 * u_energy);',
    '  float inner = 1.0 - smoothstep(0.5, 0.9, r);',
    '  float amp = (0.016 + 0.026 * u_energy) * inner;',
    '  vec2 q = c * 2.0;',
    '  vec2 flow = vec2(sin(q.y * 3.1 + t * 1.7 + sin(q.x * 2.3 - t * 1.1)) + 0.5 * sin(q.y * 6.3 - t * 2.3),',
    '                   cos(q.x * 2.7 - t * 1.3 + sin(q.y * 3.7 + t * 0.9)) + 0.5 * cos(q.x * 5.9 + t * 1.9)) * amp;',
    '  float a = (0.09 * sin(t * 0.6) + 0.05 * u_energy * sin(t * 1.3)) * (1.0 - r * r);',
    '  vec2 sw = vec2(cos(a) * c.x - sin(a) * c.y, sin(a) * c.x + cos(a) * c.y);',
    '  vec4 moving = texture2D(u_tex, sw + 0.5 + flow);',
    '  vec4 fixedc = texture2D(u_tex, v);',
    '  float rim = smoothstep(0.78, 0.96, r);',
    '  vec4 col = mix(moving, fixedc, rim);',
    '  float luma = dot(col.rgb, vec3(0.299, 0.587, 0.114));',
    '  float crest = 0.5 + 0.5 * sin((c.x * 1.2 + c.y * 2.6) * 9.0 - t * 3.0);',
    '  col.rgb += col.rgb * (0.08 + 0.22 * u_energy) * crest * smoothstep(0.22, 0.8, luma) * (1.0 - rim);',
    '  col.rgb *= 1.0 + 0.2 * u_pulse + 0.07 * u_hover;',
    '  vec3 amber = vec3(1.0, 0.68, 0.3) * col.a * max(luma * 1.7, 0.18);',
    '  col.rgb = mix(col.rgb, amber, u_amber * 0.5 * smoothstep(0.12, 0.7, luma));',
    '  gl_FragColor = col;',
    '}'
  ].join('\\n');

  function loadTexture(img, done) {
    if (texSource) return done(texSource);
    if (texLoading) { setTimeout(function () { loadTexture(img, done); }, 120); return; }
    texLoading = true;
    var im = new Image();
    im.onload = function () {
      var cv = document.createElement('canvas'); cv.width = cv.height = 512;
      cv.getContext('2d').drawImage(im, 0, 0, 512, 512);
      texSource = cv; texLoading = false; done(cv);
    };
    im.onerror = function () { texLoading = false; done(null); };
    im.src = img.currentSrc || img.src;
  }
  function teardown() {
    if (orb.raf) cancelAnimationFrame(orb.raf); orb.raf = 0;
    if (orb.io) { orb.io.disconnect(); orb.io = null; }
    if (orb.gl) { var ext = orb.gl.getExtension('WEBGL_lose_context'); if (ext) ext.loseContext(); }
    orb.gl = null; orb.canvas = null;
  }
  function compile(gl, type, src) {
    var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  }
  function initOrb(canvas) {
    teardown();
    var wrap = canvas.parentNode, img = wrap && wrap.querySelector('img.orb');
    if (!img) return;
    var gl = null;
    try { gl = canvas.getContext('webgl', { premultipliedAlpha: true, alpha: true, antialias: true }); } catch (e) { gl = null; }
    if (!gl) { wrap.classList.add('no-gl'); return; }
    orb.canvas = canvas; orb.gl = gl;
    try {
      var pr = gl.createProgram();
      gl.attachShader(pr, compile(gl, gl.VERTEX_SHADER, VS)); gl.attachShader(pr, compile(gl, gl.FRAGMENT_SHADER, FS));
      gl.linkProgram(pr);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error('link');
      gl.useProgram(pr);
      var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      var loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      orb.u = {};
      ['u_t', 'u_energy', 'u_amber', 'u_pulse', 'u_hover', 'u_tex'].forEach(function (n) { orb.u[n] = gl.getUniformLocation(pr, n); });
    } catch (err) { teardown(); wrap.classList.add('no-gl'); return; }
    wrap.addEventListener('mouseenter', function () { orb.hoverT = 1; });
    wrap.addEventListener('mouseleave', function () { orb.hoverT = 0; });
    loadTexture(img, function (src) {
      if (orb.gl !== gl) return;
      if (!src) { teardown(); wrap.classList.add('no-gl'); return; }
      var tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.uniform1i(orb.u.u_tex, 0);
      orb.t0 = performance.now(); orb.last = orb.t0;
      if ('IntersectionObserver' in window) {
        orb.io = new IntersectionObserver(function (en) { orb.visible = en[0] && en[0].isIntersecting; if (orb.visible) loop(); });
        orb.io.observe(canvas);
      }
      draw(orb.t0); wrap.classList.add('gl-on');
      if (!still()) loop();
    });
  }
  function sizeCanvas() {
    var c = orb.canvas, w = c.clientWidth; if (!w) return;
    var px = Math.round(w * Math.min(window.devicePixelRatio || 1, 2));
    if (c.width !== px) { c.width = px; c.height = px; orb.gl.viewport(0, 0, px, px); }
  }
  function draw(now) {
    var gl = orb.gl; if (!gl) return;
    var dt = Math.min(0.1, (now - orb.last) / 1000); orb.last = now;
    var targetE = agent === 'streaming' ? 1 : agent === 'thinking' ? 0.65 : 0;
    var k = Math.min(1, dt * 2.5);
    orb.energy += (targetE - orb.energy) * k;
    orb.amber += ((agent === 'error' ? 1 : 0) - orb.amber) * k;
    orb.hover += (orb.hoverT - orb.hover) * Math.min(1, dt * 6);
    orb.pulse = Math.max(0, orb.pulse - dt * 1.4);
    sizeCanvas();
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform1f(orb.u.u_t, still() ? 2.0 : (now - orb.t0) / 1000);
    gl.uniform1f(orb.u.u_energy, orb.energy); gl.uniform1f(orb.u.u_amber, orb.amber);
    gl.uniform1f(orb.u.u_pulse, Math.sin(Math.min(1, orb.pulse) * Math.PI)); gl.uniform1f(orb.u.u_hover, orb.hover);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  function loop() {
    if (orb.raf || !orb.gl || still()) return;
    orb.raf = requestAnimationFrame(function tick(now) {
      orb.raf = 0;
      if (!orb.canvas || !orb.canvas.isConnected) { teardown(); return; }
      if (document.hidden || !orb.visible) return;  // resumes from the observer or visibilitychange
      draw(now); loop();
    });
  }
  document.addEventListener('visibilitychange', function () { if (!document.hidden) loop(); });
  function syncOrb() {
    var c = $('.pd-orb-gl');
    if (c && c !== orb.canvas && !c.parentNode.classList.contains('no-gl')) initOrb(c);
    else if (!c && orb.canvas) teardown();
  }

  /* ---------- Home to chat: the orb flies to the assistant avatar, the composer glides down ---------- */
  var ghost = null, composerFrom = null, handoff = false;
  function startHandoff() {
    if (handoff || still()) return;
    var wrap = $('#view-cmd.is-idle .pd-orb-wrap'), comp = $('#cmd-composer');
    if (!wrap || !comp) return;
    handoff = true;
    composerFrom = comp.getBoundingClientRect();
    var r = wrap.getBoundingClientRect(), img = wrap.querySelector('img.orb');
    ghost = document.createElement('img'); ghost.className = 'pd-orb-ghost'; ghost.alt = ''; ghost.setAttribute('aria-hidden', 'true');
    ghost.src = img ? (img.currentSrc || img.src) : '';
    ghost.style.left = r.left + 'px'; ghost.style.top = r.top + 'px'; ghost.style.width = r.width + 'px'; ghost.style.height = r.height + 'px';
    document.body.appendChild(ghost);
    wrap.style.visibility = 'hidden';
    ghost.animate([{ transform: 'scale(1)' }, { transform: 'scale(.92)' }], { duration: 320, easing: EASE, fill: 'forwards' });
  }
  function flyGhostTo(rect, dur, then) {
    if (!ghost) return;
    var g = ghost.getBoundingClientRect();
    var sx = rect.width / g.width, dx = rect.left - g.left, dy = rect.top - g.top;
    var cur = getComputedStyle(ghost).transform;
    var a = ghost.animate([{ transform: cur === 'none' ? 'none' : cur, transformOrigin: '0 0' },
                           { transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + sx + ')', transformOrigin: '0 0' }],
                          { duration: dur, easing: EASE, fill: 'forwards' });
    a.onfinish = then || null;
  }
  function endHandoff(fade) {
    handoff = false; composerFrom = null;
    var w = $('.pd-orb-wrap'); if (w) w.style.visibility = '';
    if (!ghost) return;
    var g = ghost; ghost = null;
    if (!fade) { g.remove(); return; }
    var a = g.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 220, easing: 'ease-out', fill: 'forwards' });
    a.onfinish = function () { g.remove(); };
  }
  function onConversationShown() {
    if (!handoff) return;
    var comp = $('#cmd-composer');
    if (comp && composerFrom) {
      var to = comp.getBoundingClientRect();
      var dy = composerFrom.top - to.top, dx = (composerFrom.left + composerFrom.width / 2) - (to.left + to.width / 2);
      comp.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px)', opacity: .85 }, { transform: 'none', opacity: 1 }], { duration: 560, easing: EASE });
    }
    var chat = $('#cmd-chatbot');
    if (!chat || !ghost) { endHandoff(false); return; }
    var cr = chat.getBoundingClientRect(), user = $$('#cmd-chatbot .user-row').pop();
    var top = user ? user.getBoundingClientRect().bottom + 14 : cr.top + 24;
    flyGhostTo({ left: cr.left + 6, top: Math.min(top, cr.bottom - 48), width: 36 }, 620);
    var tries = 0;
    (function waitAvatar() {
      var av = $$('#cmd-chatbot .bot-row .avatar-container').pop();
      if (av && av.getBoundingClientRect().width) {
        var ar = av.getBoundingClientRect();
        flyGhostTo({ left: ar.left, top: ar.top, width: ar.width }, 260, function () { endHandoff(true); });
        return;
      }
      if (++tries > 30) { endHandoff(true); return; }
      setTimeout(waitAvatar, 100);
    })();
  }
  // Start the hand-off from the send action itself (same conditions as the motion layer).
  function canSend() {
    var v = document.getElementById('view-cmd'), box = $('#cmd-chat-input textarea');
    return v && v.classList.contains('is-idle') && box && !box.disabled && box.value.trim();
  }
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('#cmd-send-btn') && canSend()) startHandoff();
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.target.closest && e.target.closest('#cmd-chat-input') && canSend()) startHandoff();
  }, true);
  var wasActive = false;
  function syncView() {
    var v = document.getElementById('view-cmd');
    var active = !!(v && v.classList.contains('is-active'));
    if (document.body.classList.contains('pd-sending') && !active) startHandoff();
    if (active && !wasActive) onConversationShown();
    if (handoff && !document.body.classList.contains('pd-sending') && !active) endHandoff(false);
    wasActive = active;
  }

  /* ---------- One observer, throttled to a frame ---------- */
  var pending = false;
  function flush() {
    pending = false;
    labelThings(); syncIndicator(); readStrip(); syncOrb(); syncView(); focusSection();
    var leaving = $('.pd-view.pd-leaving');
    if (leaving && (leaving.offsetParent === null || leaving.classList.contains('hide'))) clearLeaving();
    if (leaving && $$('.pd-view').filter(function (x) { return x !== leaving && x.offsetParent !== null; }).length) clearLeaving();
  }
  var mo = new MutationObserver(function () {
    if (!pending) { pending = true; requestAnimationFrame(flush); }
  });
  function boot() {
    root.classList.add('pd-js'); root.setAttribute('data-agent', 'idle');
    mo.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'style'] });
    flush();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
</script>
"""
).strip()

__all__ = ["FONT_LINKS", "FONT_FAMILY", "LIQUID_CSS", "LIQUID_JS"]
