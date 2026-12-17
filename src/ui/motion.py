"""Typography refresh and motion layer for the Pusdalops dashboard.

Everything here is decorative: the dashboard works the same without it. Fonts stay local
(Bahnschrift and Segoe UI Variable ship with Windows, with system fallbacks elsewhere), and
every animation is switched off under ``prefers-reduced-motion: reduce``.
"""

from __future__ import annotations

MOTION_CSS = """
/* ---------- Typography: bolder display face that suits a command centre ---------- */
body, gradio-app, .gradio-container { font-weight: 450; }
h1, h2, h3, .pd-brand, .pd-viewtitle, .pd-welcome h1 { font-weight: 650 !important; letter-spacing: -.012em !important; }
.pd-welcome h1 { letter-spacing: -.02em !important; }
.pd-welcome h1 span { font-weight: 500; letter-spacing: -.01em; }
.pd-brand { font-size: 18px; }
.gradio-container button { font-weight: 600; }
#pd-rail button { font-weight: 600; }
#cmd-chatbot .bot.message p, #cmd-chatbot .bot.message li { font-weight: 450 !important; }
#cmd-chatbot .bot.message strong { font-weight: 680 !important; }
.pd-stat b, .pd-stat strong, .stat-value, .pd-num { font-family: var(--font-display); font-weight: 650; }

/* ---------- User bubble: cap the row, not the bubble (the wrapper shrinks to fit) ---------- */
#cmd-chatbot .user-row { max-width: min(78%, 640px) !important; }
#cmd-chatbot .user-row .flex-wrap { max-width: 100% !important; }
#cmd-chatbot .message.user, #cmd-chatbot .user.message { max-width: 100% !important; overflow-wrap: break-word !important; }

/* ---------- Animated logo: three drifting waves with a soft tide glow ---------- */
.pd-logo { position: relative; isolation: isolate; }
.pd-logo::before {
  content: ""; position: absolute; inset: -10px; border-radius: 50%; z-index: -1;
  background: radial-gradient(circle, #28d1ff59 0, #28d1ff00 68%); animation: pd-tide 4.2s ease-in-out infinite;
}
.pd-logo svg { overflow: visible; }
.pd-logo svg path { animation: pd-wave 2.6s ease-in-out infinite, pd-wave-tint 5s ease-in-out infinite; }
.pd-logo svg path:nth-child(2) { animation-delay: -.5s, -2s; }
.pd-logo svg path:nth-child(3) { animation-delay: -1s, -4s; }
@keyframes pd-wave { 0%, 100% { transform: translateX(-3px); } 50% { transform: translateX(3px); } }
@keyframes pd-wave-tint { 0%, 100% { stroke: #ffffff; } 50% { stroke: #8be6ff; } }
@keyframes pd-tide { 0%, 100% { opacity: .35; transform: scale(.82); } 50% { opacity: 1; transform: scale(1.08); } }

/* ---------- Orb: slow spin, gentle float, breathing halo and an orbit ring ---------- */
.pd-orb-wrap { position: relative; width: clamp(133px, 21vh, 223px); margin: 0 auto clamp(13px, 2vh, 28px); aspect-ratio: 1; isolation: isolate; animation: pd-float 6s ease-in-out infinite; }
.pd-orb-wrap::before {
  content: ""; position: absolute; inset: -14%; border-radius: 50%; z-index: -1;
  background: radial-gradient(circle, #3b8cff66 0, #7a5cff2e 34%, #18c6ff1a 50%, transparent 70%); animation: pd-breathe 4.5s ease-in-out infinite;
}
.pd-orb-wrap::after {
  content: ""; position: absolute; inset: -7%; border-radius: 50%; z-index: -1; pointer-events: none;
  border: 1px solid #7fdcff2b; border-top-color: #9be8ffa6; border-right-color: #b38bff5e; animation: pd-spin 9s linear infinite;
}
.pd-welcome .pd-orb-wrap .orb { width: 100% !important; height: 100%; margin: 0 !important; animation: pd-spin 16s linear infinite, pd-orb-aurora 9s ease-in-out infinite alternate; }
#cmd-chatbot .avatar-container img, #cmd-chatbot .avatar-image { animation: pd-spin 16s linear infinite; }
#view-cmd:has(.agent-status-strip.is-running) #cmd-chatbot .bot-row:last-of-type .avatar-container img { animation-duration: 2.4s; filter: drop-shadow(0 0 8px #58d9ff80); }
@keyframes pd-spin { to { rotate: 360deg; } }
@keyframes pd-float { 0%, 100% { translate: 0 0; } 50% { translate: 0 -12px; } }
@keyframes pd-orb-aurora {
  from { filter: drop-shadow(0 10px 28px #1556a133) hue-rotate(-16deg) saturate(1.05); }
  to { filter: drop-shadow(0 12px 34px #3a7bff4d) hue-rotate(20deg) saturate(1.22); }
}
@keyframes pd-breathe { 0%, 100% { opacity: .55; scale: .92; } 50% { opacity: 1; scale: 1.06; } }

/* ---------- Home entrance ---------- */
#view-cmd.is-idle .pd-welcome h1 { animation: pd-rise .8s var(--ease-ui) .08s both; }
#view-cmd.is-idle .pd-welcome p { animation: pd-rise .8s var(--ease-ui) .16s both; }
#view-cmd.is-idle #cmd-composer { animation: pd-rise .8s var(--ease-ui) .22s both; }
#view-cmd.is-idle #cmd-quick-row > * { animation: pd-rise .7s var(--ease-ui) both; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(1) { animation-delay: .3s; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(2) { animation-delay: .36s; }
#view-cmd.is-idle #cmd-quick-row > :nth-child(3) { animation-delay: .42s; }

/* ---------- Conversation rises from the bottom once the first message is sent ---------- */
body.pd-sending #view-cmd.is-idle #cmd-welcome { animation: pd-lift-out .6s var(--ease-ui) forwards; pointer-events: none; }
body.pd-sending #view-cmd.is-idle #cmd-quick-row { animation: pd-sink-out .45s var(--ease-ui) forwards; pointer-events: none; }
@keyframes pd-lift-out { to { opacity: 0; transform: translateY(-70px) scale(.94); filter: blur(6px); } }
@keyframes pd-sink-out { to { opacity: 0; transform: translateY(40px); filter: blur(4px); } }
#view-cmd.is-active #cmd-conv-head { animation: pd-rise .6s var(--ease-ui) both; }
#view-cmd.is-active #cmd-chatbot { animation: pd-rise-far .75s var(--ease-ui) .05s both; }
#view-cmd.is-active #cmd-right-col { animation: pd-slide-in .7s var(--ease-ui) .14s both; }
#view-cmd.is-active #cmd-composer { animation: pd-dock .7s var(--ease-ui) .1s both; }
@keyframes pd-dock { from { opacity: .3; transform: translateY(60px); } to { opacity: 1; transform: none; } }
#hitl-panel { animation: pd-rise .5s var(--ease-ui) both; }
@keyframes pd-rise { from { opacity: 0; transform: translateY(22px); } to { opacity: 1; transform: none; } }
@keyframes pd-rise-far { from { opacity: 0; transform: translateY(90px); } to { opacity: 1; transform: none; } }
@keyframes pd-slide-in { from { opacity: 0; transform: translateX(40px); } to { opacity: 1; transform: none; } }

/* Composer: animated edge while the agent is working */
#cmd-composer { position: relative; }
#view-cmd:has(.agent-status-strip.is-running) #cmd-composer::after {
  content: ""; position: absolute; left: 12%; right: 12%; top: -1px; height: 2px; border-radius: 2px; pointer-events: none;
  background: linear-gradient(90deg, transparent, #58d9ff, #b38bff, transparent); background-size: 200% 100%; animation: pd-scan 1.6s linear infinite;
}
.agent-status-strip.is-running svg { animation: pd-spin 3s linear infinite; }
@keyframes pd-scan { from { background-position: 100% 0; } to { background-position: -100% 0; } }

/* ---------- Page views fade up when opened from the rail ---------- */
#view-map, #view-kb, #view-ops { animation: pd-rise .55s var(--ease-ui) both; }

/* ---------- Rail: concentric active circle, halo pulse, tooltip slide ---------- */
#pd-rail { overflow: visible !important; }
#pd-rail button:focus-visible { outline: none !important; box-shadow: 0 0 0 3px #0b0c12, 0 0 0 5px var(--accent) !important; }
#pd-rail button.nav-active {
  box-shadow: 0 0 22px #00b5ff40, inset 0 0 0 1px #ffffff2b !important;
  animation: pd-nav-pop .5s var(--ease-ui), pd-halo 2.8s ease-out .5s infinite;
}
#pd-rail button.nav-active:focus-visible { box-shadow: 0 0 0 3px #0b0c12, 0 0 0 5px var(--accent), 0 0 22px #00b5ff40 !important; animation: none; }
#pd-rail button::before { transition: transform .22s var(--ease-ui); }
#pd-rail button:hover::before { transform: scale(1.12); }
#pd-rail button.nav-active::before { transform: none; }
#pd-rail button::after { transform: translate(-6px, -50%); transition: opacity .14s, transform .2s var(--ease-ui); }
#pd-rail button:is(:hover, :focus-visible)::after { transform: translate(0, -50%); transition: opacity .16s .15s, transform .26s var(--ease-ui) .15s; }
.pd-avatar { transition: transform .2s var(--ease-ui), border-color .2s; }
.pd-avatar:hover { transform: scale(1.06); border-color: #58d9ff80; }
@keyframes pd-nav-pop { 0% { transform: scale(.82); } 60% { transform: scale(1.07); } 100% { transform: scale(1); } }
@keyframes pd-halo {
  0% { box-shadow: 0 0 22px #00b5ff40, inset 0 0 0 1px #ffffff2b, 0 0 0 0 #58d9ff59; }
  70%, 100% { box-shadow: 0 0 22px #00b5ff40, inset 0 0 0 1px #ffffff2b, 0 0 0 11px #58d9ff00; }
}

/* ---------- Small touches ---------- */
#composer-strip > * { min-width: 0 !important; }
#btn-toggle-inspector, #composer-strip > :has(#btn-toggle-inspector) { flex: none !important; white-space: nowrap !important; }
#cmd-quick-row button { transition: background-color .2s var(--ease-ui), transform .25s var(--ease-ui) !important; }
#cmd-quick-row button:hover { transform: translateY(-3px); }
#cmd-send-btn { transition: transform .2s var(--ease-ui), box-shadow .2s, background-color .2s !important; }
#cmd-send-btn:not(:disabled):hover { transform: translateY(-2px) scale(1.05); box-shadow: 0 6px 22px #28d1ff55 !important; }
.pd-conn.good .dot { animation: pd-live 2.4s ease-out infinite; }
@keyframes pd-live { 0% { box-shadow: 0 0 0 0 #63e5c280; } 70%, 100% { box-shadow: 0 0 0 7px #63e5c200; } }

@media (max-width: 900px) {
  #pd-rail button.nav-active { animation: pd-nav-pop .5s var(--ease-ui); }
  #view-cmd.is-active #cmd-right-col { animation: pd-rise .6s var(--ease-ui) both; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""

# Client side: messages that arrive fly in, and the first send turns the centred home into the
# conversation (the greeting lifts away, then the conversation rises into place).
MOTION_JS = """
<script>
(function () {
  if (window.__pdMotion) return; window.__pdMotion = true;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
  function still() { return reduce && reduce.matches; }
  var ease = 'cubic-bezier(0.22, 1, 0.36, 1)';

  function viewIsIdle() { var v = document.getElementById('view-cmd'); return v && v.classList.contains('is-idle'); }
  var sendTimer = null;
  function endSend() { document.body.classList.remove('pd-sending'); clearTimeout(sendTimer); }
  function startSend() {
    if (still() || !viewIsIdle()) return;
    var box = document.querySelector('#cmd-chat-input textarea');
    if (!box || box.disabled || !box.value.trim()) return;
    document.body.classList.add('pd-sending');
    clearTimeout(sendTimer);
    sendTimer = setTimeout(endSend, 8000);  // the server never switched: show the home again
  }
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('#cmd-send-btn')) startSend();
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.target.closest && e.target.closest('#cmd-chat-input')) startSend();
  }, true);

  function onViewChange() {
    var v = document.getElementById('view-cmd');
    if (v && v.classList.contains('is-active')) endSend();
  }

  function animateRow(row) {
    if (row.__pdSeen) return; row.__pdSeen = true;
    if (still()) return;
    var user = row.classList.contains('user-row');
    row.animate(
      [{ opacity: 0, transform: user ? 'translate(16px, 14px) scale(.97)' : 'translateY(22px)' }, { opacity: 1, transform: 'none' }],
      { duration: user ? 420 : 560, easing: ease }
    );
  }
  function scanRows(root) {
    (root.querySelectorAll ? root.querySelectorAll('#cmd-chatbot .message-row') : []).forEach(animateRow);
  }
  var mo = new MutationObserver(function (list) {
    for (var i = 0; i < list.length; i++) {
      var m = list[i];
      if (m.type === 'attributes') { if (m.target.id === 'view-cmd') onViewChange(); continue; }
      m.addedNodes.forEach(function (n) {
        if (n.nodeType !== 1) return;
        if (n.matches && n.matches('#cmd-chatbot .message-row')) animateRow(n); else scanRows(n);
      });
    }
  });
  function boot() {
    document.querySelectorAll('#cmd-chatbot .message-row').forEach(function (r) { r.__pdSeen = true; });
    mo.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
</script>
""".strip()

__all__ = ["MOTION_CSS", "MOTION_JS"]
