"""Home, conversation, AI Inspector, workspace and responsive styles (Pusdalops dark design)."""

from __future__ import annotations

CHAT_AND_TYPE_CSS = """
/* ---------- Home (idle) ---------- */
#view-cmd { gap: 0 !important; }
#view-cmd.is-idle { max-width: 790px; padding: 0 0 48px !important; min-height: calc(100dvh - 190px); justify-content: center; }
#cmd-welcome { text-align: center; padding: 0 0 clamp(29px, 5vh, 62px) !important; }
.pd-welcome .orb { width: clamp(133px, 21vh, 223px); height: auto; display: block; margin: 0 auto clamp(13px, 2vh, 28px); filter: drop-shadow(0 10px 28px #1556a129); }
.pd-welcome .pd-orb-wrap { width: clamp(133px, 21vh, 223px); }
.pd-welcome h1 { font-size: clamp(33px, 3.6vw, 54px); letter-spacing: -.048em; line-height: 1.15; }
.pd-welcome h1 span { display: block; color: #98a1b2; font-size: .85em; margin-bottom: 5px; font-weight: 570; }
.pd-welcome p { text-wrap: balance; font-size: 16px; color: var(--muted); margin: 15px auto 0; max-width: 500px; line-height: 1.45; }

#cmd-quick-row { display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 !important; margin: 29px 0 0 !important; }
#cmd-quick-row > * { min-width: 0 !important; width: auto !important; }
#cmd-quick-row button {
  display: block !important; position: relative; align-self: stretch;
  text-align: left !important; white-space: pre-line !important; height: 100%; min-height: 0 !important;
  padding: 10px 26px !important; border-radius: 0 !important; background: transparent !important; border: none !important;
  color: #acbfce !important; font-size: 14px !important; font-weight: 400 !important; line-height: 1.45 !important;
}
#cmd-quick-row > * + * button, #cmd-quick-row > button + button { border-left: 1px solid #b7dfff26 !important; }
#cmd-quick-row button::first-line { color: var(--fg); font-size: 16px; font-weight: 620; letter-spacing: -.02em; line-height: 2.1; }
#cmd-quick-row button::before { display: inline-block; vertical-align: -3px; margin-right: 10px; color: #c5f1ff; }
#cmd-quick-row button:hover, #cmd-quick-row button:focus-visible { background: #ffffff0d !important; border-radius: 14px !important; }

/* ---------- Composer ---------- */
#cmd-composer {
  padding: 0 7px 7px !important; border: 1px solid #77dcff35 !important; border-radius: 28px !important; gap: 0 !important;
  background: linear-gradient(110deg, #23769680, #a6d8f51c) !important; box-shadow: 0 10px 50px #00101b30 !important;
}
#composer-strip { align-items: center !important; justify-content: space-between !important; flex-wrap: nowrap !important; gap: 10px !important; padding: 7px 12px 7px 16px !important; min-height: 44px; }
#composer-strip > * { flex: 0 1 auto !important; min-width: 0 !important; width: auto !important; }
#composer-strip > #agent-status-slot { flex: 1 1 auto !important; }
.agent-status-strip { display: flex; align-items: center; gap: 9px; font-size: 13px; color: #dbe6f1; line-height: 1.3; min-width: 0; }
.agent-status-strip > span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.agent-status-strip .i { color: #c5f1ff; flex: none; }
.agent-status-dot { width: 7px; height: 7px; border-radius: 50%; flex: none; display: none; }
.agent-status-strip.is-running .i { color: var(--accent); animation: pd-pulse 1.1s ease-in-out infinite; }
.agent-status-strip.is-done .i { color: var(--ok); }
.agent-status-strip.is-waiting { color: var(--warn); } .agent-status-strip.is-waiting .i { color: var(--warn); }
.agent-status-strip.is-stopped { color: var(--danger); } .agent-status-strip.is-stopped .i { color: var(--danger); }
.agent-status-strip.is-error { color: var(--warn); } .agent-status-strip.is-error .i { color: var(--warn); }
@keyframes pd-pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
button.pd-textbtn, #composer-strip button, #composer-actions button:not(#cmd-send-btn):not(#cmd-stop-btn) {
  background: transparent !important; border: none !important; color: #c6d5e4 !important; font-size: 13px !important; font-weight: 600 !important;
  padding: 6px 8px !important; min-height: 32px !important; height: auto !important; border-radius: 10px !important; gap: 8px !important; white-space: nowrap !important;
}
button.pd-textbtn:hover, #composer-strip button:hover, #composer-actions button:not(#cmd-send-btn):not(#cmd-stop-btn):hover { background: #ffffff10 !important; color: #fff !important; }
#composer-ink { background: var(--ink) !important; border-radius: 21px !important; padding: 17px 17px 13px !important; box-shadow: inset 0 0 0 1px #ffffff0c; gap: 6px !important; }
#composer-ink:focus-within { box-shadow: inset 0 0 0 1px #6ddcfc9c; }
#cmd-chat-input, #cmd-chat-input .wrap, #cmd-chat-input label, #cmd-chat-input .input-container { background: transparent !important; border: none !important; box-shadow: none !important; padding: 0 !important; }
#cmd-chat-input textarea {
  background: transparent !important; border: none !important; box-shadow: none !important; outline: none !important; resize: none !important;
  font-size: 17px !important; line-height: 1.45 !important; padding: 2px 6px !important; min-height: 62px !important; color: var(--fg) !important;
}
#cmd-chat-input textarea:disabled { opacity: .7; }
#composer-actions { align-items: center !important; flex-wrap: nowrap !important; gap: 6px !important; }
#composer-actions > * { flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; }
#composer-actions .pd-grow { flex: 1 1 auto !important; }
button#cmd-send-btn {
  width: 42px !important; min-width: 42px !important; max-width: 42px !important; height: 42px !important; min-height: 42px !important;
  padding: 0 !important; border-radius: 50% !important; font-size: 0 !important; color: #fff !important; border: none !important;
  background: linear-gradient(145deg, #16c5ee, #008ac5) !important; box-shadow: 0 4px 24px #00b5ff25, inset 0 0 0 1px #ffffff2b !important;
}
button#cmd-send-btn:hover { background: #16b8ed !important; color: #06101a !important; }
button#cmd-stop-btn { background: #40282e !important; color: #ffb1b3 !important; border: 1px solid #ff99832e !important; border-radius: 14px !important; min-height: 42px !important; padding: 0 16px !important; font-size: 14px !important; }
button#cmd-stop-btn:hover { background: #55313a !important; color: #ffd0cd !important; }

/* ---------- Conversation (active) ---------- */
#cmd-conv-head { align-items: center !important; justify-content: space-between !important; flex-wrap: nowrap !important; margin: 0 0 18px !important; }
#cmd-conv-head > * { flex: 0 1 auto !important; min-width: 0 !important; width: auto !important; }
#cmd-workspace-row { flex-wrap: nowrap !important; gap: 30px !important; align-items: flex-start !important; }
#cmd-left-col { flex: 2 1 0% !important; min-width: 0 !important; gap: 18px !important; max-width: 1240px; margin: 0 auto; }
#cmd-right-col { flex: 1 1 0% !important; min-width: 335px !important; max-width: 460px; }

#cmd-chatbot { background: transparent !important; border: none !important; box-shadow: none !important; height: max(340px, calc(100dvh - 466px)) !important; max-height: none !important; }
#cmd-left-col:has(#hitl-panel:not(.hide)) #cmd-chatbot { height: max(220px, calc(100dvh - 700px)) !important; }
#cmd-chatbot .wrapper, #cmd-chatbot .bubble-wrap, #cmd-chatbot .panel-wrap { background: transparent !important; border: none !important; padding: 0 8px 0 0 !important; scrollbar-width: thin; scrollbar-color: #334355 transparent; }
#cmd-chatbot .message-wrap { gap: 22px !important; }
#cmd-chatbot .message-row { padding: 0 !important; margin: 0 !important; background: transparent !important; border: none !important; }
#cmd-chatbot .user-row { justify-content: flex-end !important; }
#cmd-chatbot .message.user, #cmd-chatbot .user.message {
  background: #1b3449 !important; border: 1px solid #80d9ff1f !important; color: var(--fg) !important; max-width: 86% !important;
  padding: 14px 19px !important; border-radius: 21px 21px 5px 21px !important; overflow-wrap: anywhere; box-shadow: none !important;
}
#cmd-chatbot .message.user *, #cmd-chatbot .user.message * { color: var(--fg) !important; font-size: 15px !important; line-height: 1.55 !important; }
#cmd-chatbot .message.bot, #cmd-chatbot .bot.message {
  background: transparent !important; border: none !important; padding: 0 5px !important; max-width: 100% !important; box-shadow: none !important; color: #d1dce9 !important;
}
#cmd-chatbot .bot.message p, #cmd-chatbot .bot.message li { color: #d1dce9 !important; font-size: 16px !important; line-height: 1.65 !important; }
#cmd-chatbot .bot.message strong { color: #fff !important; font-weight: 620 !important; }
#cmd-chatbot .bot.message h1, #cmd-chatbot .bot.message h2, #cmd-chatbot .bot.message h3 { font-size: 18px !important; margin: 12px 0 6px !important; color: #fff !important; }
#cmd-chatbot .bot.message code { background: #55ccff19 !important; color: var(--accent) !important; border: none !important; border-radius: 6px; padding: 1px 6px; }
#cmd-chatbot .bot.message a[href^="#sumber-"], .cite-ref {
  display: inline-block; padding: 0 7px; margin: 0 1px; background: #55ccff19; color: var(--accent) !important; border-radius: 7px; font-size: 13px;
  text-decoration: none !important; vertical-align: 1px; line-height: 1.6; cursor: pointer;
}
#cmd-chatbot .bot.message a[href^="#sumber-"]:hover { background: #55ccff33; }
#cmd-chatbot .bot.message .cite-foot, .cite-foot { font-size: 13px !important; color: var(--ok) !important; margin-top: 14px !important; }
#cmd-chatbot .avatar-container, #cmd-chatbot .avatar-image { width: 33px !important; height: 33px !important; border: none !important; background: transparent !important; padding: 0 !important; }
#cmd-chatbot .avatar-container img { object-fit: contain; }
#cmd-chatbot .bot-row .message-content::before, #cmd-chatbot .pd-bot-name { color: #fff; }
#cmd-chatbot .thought-group, #cmd-chatbot .message.bot .thought, #cmd-chatbot details, #cmd-chatbot .message-content .thought {
  background: #111822b3 !important; border: 1px solid var(--line) !important; border-radius: 14px !important; color: var(--muted) !important;
}
#cmd-chatbot .title, #cmd-chatbot .thought-title, #cmd-chatbot summary { color: #c6d5e4 !important; font-size: 13.5px !important; font-weight: 550 !important; }
#cmd-chatbot .message-buttons, #cmd-chatbot .message-buttons-bot { background: transparent !important; border: none !important; }
#cmd-chatbot .message-buttons button, #cmd-chatbot .icon-button-wrapper button { color: var(--muted) !important; background: transparent !important; }
#cmd-chatbot .icon-button-wrapper.top-panel { background: #111822 !important; border: 1px solid var(--line) !important; border-radius: 10px !important; }
#cmd-chatbot .placeholder-content, #cmd-chatbot .placeholder { color: var(--muted) !important; background: transparent !important; border: none !important; }

/* HITL approval card */
#hitl-panel { background: linear-gradient(135deg, #eda84d0e, #151c26) !important; border: 1px solid #ffca7b45 !important; border-radius: 18px !important; padding: 20px !important; gap: 12px !important; }
#hitl-actions { gap: 10px !important; flex-wrap: wrap !important; justify-content: flex-start !important; }
#hitl-actions > * { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
.pd-approval h3 { display: flex; align-items: center; gap: 8px; color: var(--warn); font-size: 16px; letter-spacing: -.01em; margin: 0 0 10px; }
.pd-approval dl { display: grid; grid-template-columns: auto 1fr; gap: 0; margin: 0; }
.pd-approval dt, .pd-approval dd { padding: 7px 0; margin: 0; border-bottom: 1px solid #ffffff0d; font-size: 14px; }
.pd-approval dt { color: var(--muted); font-size: 13px; }
.pd-approval dd { text-align: right; font-weight: 620; color: var(--fg); overflow-wrap: anywhere; }
.pd-approval dl > :nth-last-child(-n+2) { border-bottom: 0; }
.pd-approval p { font-size: 13px; color: var(--muted); margin: 10px 0 0; }

/* Agent error card (connection, quota, key) */
.pd-alert { border: 1px solid #ffca7b45; background: linear-gradient(135deg, #eda84d0e, #151c26); border-radius: 18px; padding: 20px; }
.pd-alert h3 { display: flex; gap: 8px; align-items: center; color: var(--warn); font-size: 18px; margin: 0 0 8px; }
.pd-alert p { color: var(--muted); font-size: 14px; margin: 0; }
#agent-recovery-row { gap: 10px !important; flex-wrap: wrap !important; }
#agent-recovery-row > * { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }

/* ---------- AI Inspector ---------- */
#cmd-right-col { background: var(--surface) !important; border: 1px solid var(--line) !important; border-radius: 22px !important; padding: 21px !important; gap: 0 !important; align-self: flex-start; position: sticky; top: 24px; max-height: calc(100dvh - 250px); overflow-y: auto !important; flex-wrap: nowrap !important; overflow-x: hidden !important; scrollbar-width: thin; scrollbar-color: #c4deff38 transparent; }
#cmd-right-col .pd-acc, #cmd-right-col .pd-acc > div { overflow-x: hidden !important; min-width: 0 !important; }
#cmd-right-col > * { flex-shrink: 0 !important; }
#inspector-head { align-items: center !important; justify-content: space-between !important; flex-wrap: nowrap !important; padding-bottom: 17px; }
#inspector-head > * { flex: 0 1 auto !important; min-width: 0 !important; width: auto !important; }
#inspector-head h2 { font-size: 21px; }
button#btn-close-inspector { width: 36px !important; min-width: 36px !important; max-width: 36px !important; height: 36px !important; min-height: 36px !important; padding: 0 !important; border-radius: 50% !important; font-size: 0 !important; color: var(--soft) !important; background: transparent !important; border: none !important; }
button#btn-close-inspector:hover { background: #ffffff10 !important; color: #fff !important; }
#cmd-right-col .pd-acc { border-top: 1px solid var(--line) !important; padding: 16px 0 0 !important; margin-top: 0 !important; }
#cmd-right-col .pd-acc + .pd-acc { margin-top: 17px !important; }
#cmd-right-col .pd-acc > button.label-wrap { padding: 0 0 4px !important; font-size: 15px !important; }
#citation-selector-dd .wrap { gap: 8px !important; }
#citation-selector-dd label { font-size: 13px !important; padding: 6px 10px !important; }
.inspector-flat-note { color: var(--muted); font-size: 14px; line-height: 1.55; padding: 6px 0 2px; }
.pd-src { background: #0b1019; border: 1px solid var(--line); border-radius: 14px; padding: 16px; margin-top: 12px; font-size: 14px; line-height: 1.55; }
.pd-src h4 { font-size: 14.5px; font-weight: 620; color: #fff; margin: 0 0 8px; line-height: 1.35; letter-spacing: -.01em; }
.pd-src blockquote { margin: 0; padding: 0; border: none; color: #b9c8da; font-size: 14px; max-height: 260px; overflow: auto; }
.pd-src .pd-src-meta { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 12px; font-size: 12.5px; color: var(--muted); }
.pd-src .pd-src-meta b { color: var(--ok); font-weight: 600; }
.pd-cite-banner { display: flex; align-items: center; gap: 8px; font-size: 13px; margin-top: 4px; flex-wrap: wrap; }
.pd-cite-issues { color: var(--warn); font-size: 13px; margin-top: 8px; line-height: 1.45; }
.pd-steps { list-style: none; margin: 8px 0 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
.pd-steps li { display: flex; align-items: center; gap: 10px; font-size: 14px; padding: 5px 0; }
.pd-steps li .num { font-size: 12px; background: #253344; width: 24px; height: 24px; display: grid; place-items: center; border-radius: 50%; flex: none; color: var(--fg); }
.pd-steps li .lbl { flex: 1 1 auto; min-width: 0; color: var(--fg); }
.pd-steps li small { margin-left: auto; color: var(--muted); font-size: 13px; white-space: nowrap; }
.pd-steps li.is-error .num { background: #ff887026; color: var(--danger); }
.pd-steps li.is-wait .num { background: #ffca7b26; color: var(--warn); }
.pd-steps li .tag { font-size: 11.5px; padding: 1px 7px; border-radius: 99px; background: #ffca7b1a; color: var(--warn); }
details.pd-calls { border-top: 1px solid var(--line); margin-top: 14px; padding-top: 12px; }
details.pd-calls > summary, details.trace-details > summary { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 9px; font-size: 13.5px; color: var(--muted); font-weight: 550; }
details.pd-calls > summary::-webkit-details-marker, details.trace-details > summary::-webkit-details-marker { display: none; }
details.pd-calls > summary::after, details.trace-details > summary::after { content: "\\203A"; margin-left: auto; transform: rotate(90deg); font-size: 18px; line-height: 1; }
details.pd-calls[open] > summary::after, details.trace-details[open] > summary::after { transform: rotate(-90deg); }
details.trace-details { background: #0b1019; border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; margin-top: 10px; }
details.trace-details > summary { color: var(--fg); font-size: 14px; font-weight: 600; flex-wrap: wrap; }
.trace-kv { font-size: 13px; color: var(--muted); margin-top: 8px; line-height: 1.5; overflow-wrap: anywhere; }
.trace-kv b { color: #cedaea; font-weight: 550; }
.trace-details pre { background: #070b12; border: 1px solid var(--line); border-radius: 10px; padding: 10px; font-size: 12px; color: #b9c8da; white-space: pre-wrap; word-break: break-word; margin: 6px 0 0; max-height: 220px; overflow: auto; }
.pd-note-run { font-size: 13px; color: var(--muted); padding: 4px 0; }
.tool-activity { font-size: 13px; color: var(--muted); margin: 6px 0 8px; }
.tool-activity.is-live { color: var(--accent); }
.tool-activity strong { color: inherit; }
.tool-list-grid { display: flex; flex-direction: column; gap: 0; }
.tool-list-item { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 6px 0; font-size: 14px; }
.tool-text { display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%; min-width: 0; }
.tool-human-name { color: var(--fg); min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tool-state-label { display: inline-flex; align-items: center; gap: 7px; font-size: 13px; color: var(--muted); white-space: nowrap; }
.tool-state-label::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; opacity: .85; }
.tool-status-dot { display: none; }
.tool-list-item.is-running .tool-state-label { color: var(--accent); }
.tool-list-item.is-running .tool-state-label::before { animation: pd-pulse 1s ease-in-out infinite; }
.tool-list-item.is-success .tool-state-label { color: var(--ok); }
.tool-list-item.is-error .tool-state-label { color: var(--danger); }
.tool-list-item.is-waiting .tool-state-label, .tool-list-item.is-cancelled .tool-state-label, .tool-list-item.is-offline .tool-state-label { color: var(--warn); }

/* ---------- Workspaces ---------- */
.pd-ws-grid { gap: 22px !important; align-items: flex-start !important; flex-wrap: nowrap !important; }
.pd-ws-grid > .pd-ws-side { flex: 0 0 clamp(285px, 32%, 420px) !important; min-width: 285px !important; }
.pd-ws-grid > .pd-ws-main { flex: 1 1 0% !important; min-width: 0 !important; gap: 22px !important; }
.pd-two { gap: 15px !important; flex-wrap: nowrap !important; }
.pd-two > * { min-width: 0 !important; flex: 1 1 0% !important; }
.pd-map-frame iframe, iframe.pd-map { display: block; width: 100%; border: 1px solid var(--line) !important; border-radius: 19px !important; background: #0d1f31 !important; }
.pd-result-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding-bottom: 6px; }
.pd-result-head h3 { font-size: 17px; letter-spacing: -.02em; }
.pd-result-head .accent { font-size: 15px; white-space: nowrap; }

.pd-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
.pd-stat { background: var(--surface); border: 1px solid var(--line); border-radius: 17px; padding: 16px 20px; min-width: 0; }
.pd-stat .between { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 13px; color: var(--muted); }
.pd-stat .between .i { color: var(--accent); }
.pd-stat b { font-size: 26px; letter-spacing: -.035em; font-weight: 600; display: block; margin-top: 8px; color: var(--fg); }
.pd-stat b small { font-weight: 400; letter-spacing: 0; font-size: 13px; color: var(--muted); }

.pd-bars { display: flex; flex-direction: column; gap: 14px; }
.pd-bar-row .between { display: flex; justify-content: space-between; gap: 10px; font-size: 14px; }
.pd-bar-row .between b { font-weight: 620; color: var(--fg); }
.pd-bar-row .between small { color: var(--muted); font-size: 13px; white-space: nowrap; }
.statbar { height: 5px; background: #263243; border-radius: 6px; overflow: hidden; margin-top: 8px; }
.statbar i { display: block; height: 100%; background: var(--accent); border-radius: 6px; }
.statbar.is-warn i { background: var(--warn); }
.pd-strip { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.pd-strip h3 { font-size: 16px; display: flex; align-items: center; gap: 9px; }

/* Knowledge base */
#kb-searchbar { background: #0d121c !important; border: 1px solid var(--line) !important; border-radius: 16px !important; padding: 6px 8px 6px 14px !important; align-items: center !important; flex-wrap: nowrap !important; gap: 10px !important; }
#kb-searchbar > * { min-width: 0 !important; }
#kb-searchbar > :first-child { flex: 1 1 auto !important; }
#kb-searchbar > :last-child { flex: 0 0 auto !important; width: auto !important; }
#kb-searchbar textarea, #kb-searchbar input { background: transparent !important; border: none !important; font-size: 16px !important; }
#kb-searchbar .wrap, #kb-searchbar label, #kb-searchbar .input-container { background: transparent !important; border: none !important; padding: 0 !important; }
.pd-filters { gap: 22px !important; flex-wrap: wrap !important; }
.pd-filters > * { flex: 1 1 200px !important; min-width: 180px !important; }
.pd-results-head { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 12px; }
.pd-results-head h3 { font-size: 17px; }
.pd-result { display: block; padding: 18px 20px; border-radius: 17px; border: 1px solid var(--line); background: #141d28; margin-bottom: 14px; }
.pd-result.selected { border-color: #48d6ff92; background: #112636; }
.pd-result .meta { display: flex; justify-content: space-between; align-items: center; gap: 10px; font-size: 13px; color: var(--accent); }
.pd-result .meta b { color: var(--ok); font-size: 16px; font-weight: 620; }
.pd-result h3 { font-size: 16px; margin: 10px 0 6px; }
.pd-result p { font-size: 14px; color: var(--muted); margin: 0; line-height: 1.5; }
.pd-paper h2 { font-size: 21px; line-height: 1.3; margin: 16px 0 6px; }
.pd-paper .meta { font-size: 14px; color: var(--muted); }
.pd-quote { font-size: 16.5px; line-height: 1.75; color: #dce5ef; border-left: 2px solid var(--accent); padding-left: 19px; margin: 20px 0 0; max-height: 360px; overflow: auto; overflow-wrap: anywhere; }
.pd-ood { border: 1px solid #ffca7b45; background: linear-gradient(135deg, #eda84d0e, #151c26); border-radius: 17px; padding: 20px; }
.pd-ood h3 { color: var(--warn); font-size: 17px; margin-bottom: 8px; display: flex; gap: 8px; align-items: center; }
.pd-ood p { color: var(--muted); margin: 0; font-size: 14px; }
#kb-result-picker .wrap { flex-direction: column !important; gap: 8px !important; }
#kb-result-picker label { white-space: normal !important; justify-content: flex-start !important; align-items: flex-start !important; text-align: left !important; padding: 14px 16px !important; font-size: 13.5px !important; border-radius: 15px !important; }
#kb-result-picker label > span { display: block !important; white-space: pre-line !important; color: var(--muted) !important; line-height: 1.55 !important; }
#kb-result-picker label > span::first-line { color: var(--fg); font-size: 15px; font-weight: 620; }
#kb-result-picker label input { margin-top: 4px !important; }

/* ---------- Laptop height ---------- */
@media (max-height: 800px) and (min-width: 901px) {
  #pd-header { min-height: 66px; padding-top: 15px !important; padding-bottom: 15px !important; }
  .pd-welcome .pd-orb-wrap { width: max(133px, 16vh); margin-bottom: 8px; }
  .pd-welcome h1 { font-size: 40px; }
  .pd-welcome p { margin-top: 10px; }
  #cmd-welcome { padding-bottom: 18px !important; }
  #view-cmd.is-idle { padding-top: 0 !important; padding-bottom: 12px !important; min-height: calc(100dvh - 150px); }
  #cmd-quick-row { margin-top: 12px !important; }
  #cmd-chat-input textarea { min-height: 49px !important; }
}

@media (max-width: 1100px) {
  :root { --pad: 24px; }
  #cmd-workspace-row { gap: 18px !important; }
  #cmd-quick-row button { padding: 10px 14px !important; }
  .pd-ws-grid > .pd-ws-side { flex-basis: 300px !important; min-width: 260px !important; }
  .pd-panel { padding: 17px !important; }
  .pd-stats { gap: 10px; }
  .pd-stat { padding: 14px; }
  .pd-stat b { font-size: 22px; }
}

/* ---------- Tablet / phone: bottom navigation ---------- */
@media (max-width: 900px) {
  #view-cmd.is-active #cmd-composer { position: sticky; bottom: calc(74px + env(safe-area-inset-bottom)); z-index: 20; box-shadow: 0 -14px 30px #0b0c12d9; }
  #view-cmd.is-active #cmd-chatbot { max-height: 52dvh !important; }
  .gradio-container { padding: 0 !important; }
  #pd-app { border-radius: 0; min-height: 100dvh; padding-bottom: calc(75px + env(safe-area-inset-bottom)); flex-direction: column !important; }
  #pd-rail {
    position: fixed !important; top: auto !important; bottom: 0; left: 0; right: 0; z-index: 40;
    flex-direction: row !important; justify-content: space-around !important; width: 100% !important; max-width: 100% !important; min-width: 0 !important;
    max-height: none; height: auto; padding: 10px 7px calc(10px + env(safe-area-inset-bottom)) !important; gap: 0 !important;
    background: #0a121cf7 !important; backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); border-right: none; border-top: 1px solid var(--line);
  }
  #pd-rail .pd-logo, #pd-rail .pd-rail-gap, #pd-rail .pd-avatar-wrap, #pd-rail button::after { display: none !important; }
  #pd-header { min-height: 68px; padding: 18px 22px !important; }
  .pd-view, #view-cmd.is-idle { padding: 18px 22px !important; width: 100%; }
  #view-cmd.is-idle { max-width: 710px; min-height: 0; }
  #cmd-workspace-row, .pd-ws-grid, .pd-two { flex-direction: column !important; align-items: stretch !important; }
  #cmd-left-col, #cmd-right-col, .pd-ws-grid > .pd-ws-side, .pd-ws-grid > .pd-ws-main { flex: 1 1 auto !important; width: 100% !important; max-width: 100% !important; min-width: 0 !important; }
  #cmd-right-col { position: static; scroll-margin-top: 18px; max-height: none !important; overflow: visible !important; }
  #cmd-chatbot { height: auto !important; min-height: 260px; max-height: 60dvh !important; }
  .pd-ws-grid > .pd-ws-main { order: -1; }
  .pd-stats { grid-template-columns: 1fr 1fr; }
  #cmd-quick-row button { padding: 9px 12px !important; }
  .pd-modal { align-items: flex-end; }
}

@media (max-width: 620px) {
  .pd-crumb, .pd-sep, .pd-conn-label { display: none !important; }
  .pd-brand { font-size: 15px; }
  .pd-pill { font-size: 12px; }
  #pd-header { padding: 15px 17px !important; }
  .pd-welcome h1 { font-size: clamp(25px, 6.8vw, 36px); }
  .pd-welcome p { font-size: 14px; max-width: 340px; margin-top: 12px; }
  #cmd-welcome { padding-bottom: 28px !important; }
  .pd-welcome .pd-orb-wrap { width: clamp(100px, 17dvh, 155px); }
  #cmd-quick-row { display: flex !important; flex-direction: column !important; margin-top: 15px !important; gap: 1px !important; }
  #cmd-quick-row button { display: block !important; padding: 12px 40px 12px 12px !important; font-size: 0 !important; line-height: 0 !important; border: none !important; height: auto; }
  #cmd-quick-row button::first-line { font-size: 14px; line-height: 1.4; }
  #cmd-quick-row button::after { content: "\\2197"; position: absolute; right: 14px; top: 50%; transform: translateY(-50%); color: var(--muted); font-size: 14px; line-height: 1; }
  #cmd-quick-row > * + * button, #cmd-quick-row > button + button { border-left: none !important; }
  #cmd-chatbot .bot-row { width: 100% !important; max-width: 100% !important; }
  #cmd-chatbot .bot-row .avatar-container { display: none !important; }
  #cmd-chatbot .bot-row .flex-wrap, #cmd-chatbot .bot-row .message { width: 100% !important; max-width: 100% !important; }
  #cmd-chatbot .user-row { max-width: 88% !important; }
  .pd-view, #view-cmd.is-idle { padding: 12px 15px 26px !important; }
  #composer-ink { padding: 12px 8px !important; }
  #composer-strip { padding: 6px 4px 6px 8px !important; gap: 4px !important; }
  #composer-actions button:not(#cmd-send-btn):not(#cmd-stop-btn) { padding: 7px 5px !important; font-size: 12px !important; }
  #cmd-chat-input textarea { font-size: 15px !important; min-height: 69px !important; }
  button#cmd-send-btn { width: 37px !important; min-width: 37px !important; max-width: 37px !important; height: 37px !important; min-height: 37px !important; }
  .pd-title { font-size: 28px; }
  .pd-panel { border-radius: 17px !important; }
  .pd-stat b { font-size: 19px; }
  #cmd-chatbot .bot.message p, #cmd-chatbot .bot.message li { font-size: 15px !important; }
  #hitl-panel { padding: 14px !important; }
  .pd-quote { font-size: 15.5px; }
  div[role="tablist"] { gap: 14px !important; }
  div[role="tablist"] button[role="tab"] { font-size: 14px !important; }
}
""".strip()
