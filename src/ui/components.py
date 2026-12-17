"""XSS-safe HTML renderers for the AI Inspector, approvals, knowledge search and operations cards."""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict, List, Optional, Sequence

from src.ui.cards import (
    MCP_TOOL_METADATA,
    _fmt_int,
    _fmt_num,
    render_command_summary_card_html,
    render_featured_agent_card_html,
    render_header_kpi_strip,
    render_mcp_tool_status_html,
    render_sidebar_footer_html,
    render_top_breadcrumb_and_pills,
)
from src.ui.icons import icon_svg
from src.ui.labels import (
    format_citation_tag,
    format_document_name,
    humanize_bmkg_alert,
    humanize_danger_id,
    humanize_doc_type,
    humanize_fleet_status,
    humanize_shelter_id,
    humanize_shelter_status,
    humanize_tool_name,
)

__all__ = [
    "MCP_TOOL_METADATA",
    "render_top_breadcrumb_and_pills",
    "render_header_kpi_strip",
    "render_sidebar_footer_html",
    "render_command_summary_card_html",
    "render_featured_agent_card_html",
    "render_mcp_tool_status_html",
    "render_reasoning_trace_html",
    "render_grounding_and_citations_html",
    "render_dispatch_confirmation_html",
    "render_rag_results_html",
    "render_rag_summary_html",
    "render_rag_quote_html",
    "rag_result_choices",
    "render_shelter_fleet_cards_html",
    "render_ops_stats_html",
    "render_agent_alert_html",
    "link_citations",
    "unlink_citations",
]


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _short(text: Any, limit: int) -> str:
    raw = " ".join(str(text or "").split())
    return raw if len(raw) <= limit else raw[: limit - 1].rstrip() + "…"


def _observation_summary(obs: Any) -> str:
    """One readable line describing a tool observation (never the raw payload dump)."""
    if not isinstance(obs, dict):
        return _short(obs, 160)
    if obs.get("status") and len(obs) == 1:
        return _short(obs.get("status"), 160)
    err = obs.get("error")
    if isinstance(err, dict) and err:
        return _short(f"Galat {err.get('code', '')}: {err.get('message', '')}", 160)
    data = obs.get("data") if isinstance(obs.get("data"), dict) else obs
    for key in ("summary", "message", "rejection_reason"):
        if data.get(key):
            return _short(data.get(key), 160)
    items = data.get("items") or data.get("results") or data.get("chunks")
    if isinstance(items, list):
        return f"{len(items)} hasil relevan dikembalikan"
    keys = [k for k in data.keys() if k not in ("ok",)][:4]
    return "Data diterima: " + ", ".join(str(k) for k in keys) if keys else "Observasi diterima"


def render_reasoning_trace_html(
    steps: Sequence[Dict[str, Any]],
    pending_confirmation: Optional[Dict[str, Any]] = None,
    status_note: str = "",
) -> str:
    """Render the ReAct trace: a numbered step list plus collapsible per-call details."""
    if not steps and not pending_confirmation and not status_note:
        return (
            '<div class="inspector-flat-note">'
            "Belum ada aktivitas penalaran agen. Kirim pertanyaan atau perintah operasi untuk memeriksa "
            "Jejak Penalaran langkah demi langkah."
            "</div>"
        )

    items: List[str] = []
    calls: List[str] = []
    total = len(steps)
    for idx, step in enumerate(steps):
        num = step.get("step_number", idx + 1)
        raw_action = str(step.get("action", "-"))
        action_label = humanize_tool_name(raw_action)
        ok = bool(step.get("ok", False))
        self_corr = bool(step.get("self_correction", False))
        latency = float(step.get("latency_ms", 0.0) or 0.0)
        thought = str(step.get("thought", ""))
        obs = step.get("observation") or {}
        err_code = str(((obs if isinstance(obs, dict) else {}).get("error") or {}).get("code", ""))
        running = isinstance(obs, dict) and str(obs.get("status", "")).startswith("Sedang menjalankan")

        if running:
            cls, state_txt = "is-run", "berjalan"
        elif ok:
            cls, state_txt = "", f"{latency:.0f} ms"
        elif err_code == "OPERATOR_CANCELLED":
            cls, state_txt = "is-wait", "Ditolak Operator"
        else:
            cls, state_txt = "is-error", f"Perlu Koreksi · {latency:.0f} ms"
        corr = '<span class="tag">Koreksi Mandiri</span>' if self_corr else ""
        items.append(
            f'<li class="{cls}"><span class="num">{_esc(num)}</span>'
            f'<span class="lbl">{_esc(action_label)} {corr}</span><small>{_esc(state_txt)}</small></li>'
        )

        action_input = json.dumps(step.get("action_input") or {}, ensure_ascii=False, indent=2)
        obs_str = json.dumps(obs, ensure_ascii=False, indent=2, default=str)
        if len(obs_str) > 900:
            obs_str = obs_str[:900] + "\n... (diringkas)"
        open_attr = " open" if (idx == total - 1 and (not ok or self_corr)) else ""
        calls.append(
            f"""<details class="trace-details"{open_attr}>
              <summary><span>Langkah {_esc(num)} · {_esc(action_label)}</span></summary>
              <div class="trace-kv"><b>Pertimbangan</b> · {_esc(thought) or "-"}</div>
              <div class="trace-kv"><b>Observasi</b> · {_esc(_observation_summary(obs))}</div>
              <div class="trace-kv"><b>Latensi</b> · {latency:.0f} ms</div>
              <pre aria-label="Parameter alat">Parameter Alat ({_esc(action_label)}):\n{_esc(action_input)}</pre>
              <pre aria-label="Hasil observasi">Hasil Observasi:\n{_esc(obs_str)}</pre>
            </details>"""
        )

    if pending_confirmation:
        p_action = humanize_tool_name(str(pending_confirmation.get("action", "")))
        items.append(
            f'<li class="is-wait"><span class="num">{total + 1}</span>'
            f'<span class="lbl">{_esc(p_action)}</span><small>Menunggu izin</small></li>'
        )
        p_args = json.dumps(pending_confirmation.get("action_input") or {}, ensure_ascii=False, indent=2)
        calls.append(
            f"""<details class="trace-details" open>
              <summary><span>Menunggu Izin Operator · {_esc(p_action)}</span></summary>
              <div class="trace-kv"><b>Alasan agen</b> · {_esc(pending_confirmation.get('thought', '')) or "-"}</div>
              <pre aria-label="Rincian transaksi usulan">Rincian Transaksi Usulan:\n{_esc(p_args)}</pre>
            </details>"""
        )

    note_html = f'<div class="pd-note-run">{_esc(status_note)}</div>' if status_note else ""
    list_html = f'<ol class="pd-steps" aria-label="Langkah penalaran">{"".join(items)}</ol>' if items else ""
    calls_html = (
        f'<details class="pd-calls"><summary>Detail pemanggilan alat</summary>{"".join(calls)}</details>'
        if calls
        else ""
    )
    return note_html + list_html + calls_html


def render_grounding_and_citations_html(
    grounding: Optional[Dict[str, Any]],
    rag_chunks: Sequence[Dict[str, Any]],
    selected_index: int = 0,
) -> str:
    """Render verification status plus the selected source excerpt from the retrieved document."""
    g = grounding or {}
    issues = g.get("issues") or []
    valid_citations = g.get("valid_citations") or []
    has_rejected = bool(g.get("has_rag_rejected_only", False))
    has_accepted = bool(g.get("has_rag_accepted", False))
    is_grounded = bool(g.get("is_grounded", True))

    if not g and not rag_chunks:
        return (
            '<div class="inspector-flat-note">'
            "Belum ada sumber dirujuk. Ajukan pertanyaan kebijakan atau SOP untuk meninjau kutipan halaman asli serta skor relevansi."
            "</div>"
        )

    if has_rejected:
        banner = '<span class="badge-warn">Di luar domain · penolakan aman</span>'
    elif is_grounded and valid_citations and g.get("carried_sources"):
        banner = f'<span class="badge-ok">Terverifikasi dari Giliran Sebelumnya ({len(valid_citations)} kutipan)</span>'
    elif is_grounded and valid_citations:
        banner = f'<span class="badge-ok"><span class="dot"></span>{len(valid_citations)} kutipan terverifikasi</span>'
    elif is_grounded and g.get("tool_steps") == 0 and not rag_chunks:
        banner = '<span class="badge-sky">Tanpa rujukan dokumen</span>'
    elif is_grounded and g:
        banner = '<span class="badge-sky">Data operasional terhubung</span>'
    elif not g:
        banner = '<span class="badge-sky">Sumber sedang diambil</span>'
    else:
        banner = '<span class="badge-err">Perlu pemeriksaan kutipan</span>'

    issue_html = ""
    if issues:
        joined = " · ".join(_esc(item) for item in issues)
        issue_html = f'<div class="pd-cite-issues">{joined}</div>'

    cited = [
        _esc(format_citation_tag(str(c.get("source_file", "")), int(c.get("page_number", 0) or 0)))
        for c in valid_citations
    ]
    cited_html = (
        f'<div class="pd-note" style="margin-top:6px;">Dikutip: {" · ".join(cited)}</div>' if cited else ""
    )

    preview_html = ""
    if rag_chunks:
        safe_idx = max(0, min(int(selected_index), len(rag_chunks) - 1))
        chunk = rag_chunks[safe_idx]
        sim = float(chunk.get("similarity_score", 0.0) or 0.0)
        raw_src = str(chunk.get("source_file", ""))
        doc_display = format_document_name(raw_src)
        doc_type_display = humanize_doc_type(str(chunk.get("doc_type", "")))
        section = chunk.get("section_heading") or "Ringkasan dokumen"
        page = int(chunk.get("page_number", 0) or 0)
        preview_html = f"""
        <article class="pd-src" aria-label="Kutipan sumber {safe_idx + 1}">
          <h4 title="{_esc(raw_src)}">[{safe_idx + 1}] {_esc(doc_display)}</h4>
          <blockquote>“{_esc(chunk.get('text'))}”</blockquote>
          <div class="pd-src-meta"><span>{_esc(doc_type_display)} · {_esc(section)} · Hal. {page} (PDF)</span><b title="Skor kemiripan">{sim:.2f}</b></div>
        </article>
        """
    elif has_accepted:
        preview_html = '<div class="inspector-flat-note">Tidak ada cuplikan tambahan.</div>'
    elif g.get("tool_steps") == 0 and not issues:
        preview_html = (
            '<div class="inspector-flat-note">Agen menjawab tanpa memanggil alat MCP, '
            "sehingga tidak ada klaim faktual dari dokumen atau basis data yang perlu dirujuk.</div>"
        )

    return (
        f'<div class="pd-cite"><div class="pd-cite-banner">{banner}</div>'
        f"{issue_html}{cited_html}{preview_html}</div>"
    )


_CITE_RE = re.compile(r"\[Sumber:\s*([^\]\n]+?),\s*Hal(?:aman|\.)?\s*(\d+)\s*\]", re.IGNORECASE)
_LINK_RE = re.compile(r'<a href="#sumber-\d+" class="cite-ref" title="([^"]*)">\[\d+\]</a>')
_FOOT_RE = re.compile(r'\s*<p class="cite-foot">.*?</p>\s*', re.DOTALL)


def _norm_doc(name: str) -> str:
    stem = re.sub(r"\.pdf$", "", str(name or "").strip(), flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]+", "", stem.lower())


def link_citations(text: str, rag_chunks: Sequence[Dict[str, Any]], verified_count: int = 0) -> str:
    """Turn ``[Sumber: file, Hal. N]`` citations into clickable ``[n]`` links to the matching source.

    Citations that do not match a retrieved chunk are left untouched so nothing is invented.
    ``unlink_citations`` restores the original wording for multi-turn prompts.
    """
    if not text or not rag_chunks:
        return text
    index = {}
    for i, c in enumerate(rag_chunks, start=1):
        key = (_norm_doc(c.get("source_file", "")), int(c.get("page_number", 0) or 0))
        index.setdefault(key, i)

    def _sub(m: re.Match) -> str:
        key = (_norm_doc(m.group(1)), int(m.group(2)))
        n = index.get(key)
        if n is None:
            return m.group(0)
        raw = m.group(0)[1:-1]
        return f'<a href="#sumber-{n}" class="cite-ref" title="{_esc(raw)}">[{n}]</a>'

    linked = _CITE_RE.sub(_sub, text)
    if verified_count and linked != text:
        linked += (
            f'\n\n<p class="cite-foot">● {verified_count} kutipan terverifikasi · '
            f'<a href="#sumber-1" class="cite-ref" title="Lihat sumber">Lihat sumber</a></p>'
        )
    return linked


def unlink_citations(text: str) -> str:
    """Reverse ``link_citations`` so the LLM sees the original ``[Sumber: …]`` citation format."""
    if not text or "cite-" not in text:
        return text
    out = _FOOT_RE.sub("", text)
    return _LINK_RE.sub(lambda m: "[" + html.unescape(m.group(1)) + "]", out).rstrip()


def render_dispatch_confirmation_html(pending: Optional[Dict[str, Any]]) -> str:
    """Render the Human-in-the-Loop approval card for a proposed fleet dispatch transaction."""
    if not pending:
        return ""
    args = pending.get("action_input") or {}
    trucks = ", ".join(str(t) for t in (args.get("truck_ids") or [])) or "-"
    danger_raw = str(args.get("danger_point", ""))
    shelter_raw = str(args.get("shelter_id", ""))
    count = args.get("evacuee_count")
    count_txt = f"{_fmt_int(int(count))} jiwa" if isinstance(count, (int, float)) else _esc(count)
    return f"""
    <div class="pd-approval" role="group" aria-label="Persetujuan operator">
      <h3>{icon_svg("shield", 17)}Persetujuan operator</h3>
      <dl>
        <dt>Asal</dt><dd title="{_esc(danger_raw)}">{_esc(humanize_danger_id(danger_raw))}</dd>
        <dt>Tujuan</dt><dd title="{_esc(shelter_raw)}">{_esc(humanize_shelter_id(shelter_raw))}</dd>
        <dt>Armada</dt><dd>{_esc(trucks)}</dd>
        <dt>Pengungsi</dt><dd>{count_txt}</dd>
        <dt>Catatan</dt><dd>{_esc(args.get('notes') or 'Tidak ada catatan')}</dd>
      </dl>
      <p>Aksi {_esc(humanize_tool_name(str(pending.get('action', ''))))} baru dicatat ke basis data simulasi setelah Anda menyetujui.</p>
    </div>
    """.strip()


def render_agent_alert_html(kind: str, detail: str = "") -> str:
    """Render a clear agent error card distinguishing disconnects, quota, missing key and other errors."""
    titles = {
        "disconnected": "Layanan agen tidak terhubung",
        "quota": "Kuota layanan LLM habis sementara",
        "missing_key": "Kunci layanan LLM belum tersedia",
        "error": "Agen mengalami kendala",
    }
    bodies = {
        "disconnected": "Jawaban belum tersedia. Pertanyaan Anda tetap tersimpan di kotak pesan. Coba sambungkan kembali atau telusuri dokumen lokal.",
        "quota": "Layanan Gemini menolak permintaan karena batas kuota. Pertanyaan Anda tetap tersimpan; kirim ulang dalam beberapa saat atau telusuri dokumen lokal.",
        "missing_key": "GEMINI_API_KEY belum diisi di berkas .env. Peta, optimasi armada, basis pengetahuan, dan operasional tetap dapat digunakan.",
        "error": "Kueri belum dapat diselesaikan. Pertanyaan Anda tetap tersimpan di kotak pesan untuk dikirim ulang.",
    }
    detail_html = f'<p style="margin-top:8px;font-size:12.5px;">Rincian teknis: {_esc(_short(detail, 200))}</p>' if detail else ""
    return (
        f'<div class="pd-alert" role="alert"><h3>{icon_svg("pulse", 18)}{_esc(titles.get(kind, titles["error"]))}</h3>'
        f"<p>{_esc(bodies.get(kind, bodies['error']))}</p>{detail_html}</div>"
    )


def _rag_status(result: Any) -> str:
    return getattr(getattr(result, "status", None), "value", str(getattr(result, "status", "")))


def rag_result_choices(result: Any) -> List[tuple]:
    """Radio choices for knowledge-search hits: (multi-line label, index)."""
    if result is None or _rag_status(result) in {"empty_query", "rejected_out_of_domain"}:
        return []
    out = []
    for idx, item in enumerate(getattr(result, "items", []) or []):
        doc_type = humanize_doc_type(item.doc_type)
        title = item.section_heading or format_document_name(item.source_file)
        label = (
            f"{_short(title, 80)}\n"
            f"{doc_type} · Hal. {int(item.page_number)} (PDF) · skor {float(item.similarity_score):.2f}\n"
            f"{_short(item.text, 150)}"
        )
        out.append((label, idx))
    return out


def render_rag_summary_html(result: Any, error_message: str = "") -> str:
    """Header above the hit list: count, method and threshold, or the out-of-domain refusal."""
    if error_message:
        return f'<div class="pd-ood" role="alert"><h3>{icon_svg("pulse", 18)}Pencarian belum dapat dijalankan</h3><p>{_esc(error_message)}</p></div>'
    if result is None:
        return '<div class="inspector-flat-note">Ketik pertanyaan atau pilih contoh di atas untuk menelusuri dokumen kebencanaan.</div>'
    status = _rag_status(result)
    top_score = float(getattr(result, "top_score", 0.0) or 0.0)
    threshold = float(getattr(result, "threshold", 0.50) or 0.50)
    if status == "empty_query":
        return '<div class="inspector-flat-note">Masukkan kata kunci atau pertanyaan kebencanaan terlebih dahulu.</div>'
    if status == "rejected_out_of_domain":
        reason = getattr(result, "rejection_reason", None) or "Kueri berada di luar cakupan domain kebencanaan BPBD."
        return (
            f'<div class="pd-ood" role="status"><h3>{icon_svg("help", 18)}Pertanyaan di luar domain kebencanaan</h3>'
            f"<p>{_esc(reason)}</p>"
            f'<p style="margin-top:8px;">Skor tertinggi {top_score:.2f} di bawah ambang {threshold:.2f}, jadi tidak ada sumber yang ditampilkan.</p></div>'
        )
    mode = getattr(getattr(result, "mode", None), "value", str(getattr(result, "mode", "")))
    mode_labels = {"hybrid": "Hibrida", "semantic": "Semantik", "lexical": "Kata kunci (BM25)"}
    n = len(getattr(result, "items", []) or [])
    if n == 0:
        return '<div class="inspector-flat-note">Tidak ada dokumen yang cocok. Coba kata kunci lain atau ubah kategori.</div>'
    return (
        f'<div class="pd-results-head"><h3>{n} hasil ditemukan</h3>'
        f'<span class="pd-note">{_esc(mode_labels.get(mode, mode))} · skor kemiripan · ambang {threshold:.2f}</span></div>'
    )


def render_rag_quote_html(result: Any, selected: int = 0) -> str:
    """Full original excerpt of the selected hit with file, page and score metadata."""
    items = list(getattr(result, "items", []) or []) if result is not None else []
    if not items or _rag_status(result) in {"empty_query", "rejected_out_of_domain"}:
        return (
            f'<div class="pd-card-head"><h3 style="display:flex;gap:9px;align-items:center;font-size:16px;">{icon_svg("book", 18)}Kutipan sumber</h3></div>'
            '<div class="inspector-flat-note">Pilih salah satu hasil untuk membaca kutipan aslinya.</div>'
        )
    idx = max(0, min(int(selected or 0), len(items) - 1))
    item = items[idx]
    return f"""
    <div class="pd-paper" aria-live="polite">
      <div class="pd-card-head" style="padding-bottom:14px;border-bottom:1px solid var(--line);">
        <h3 style="display:flex;gap:9px;align-items:center;font-size:16px;">{icon_svg("book", 18)}Kutipan sumber</h3>
        <span class="good" style="font-size:13px;display:inline-flex;gap:7px;align-items:center;"><span class="dot"></span>Dari korpus terindeks</span>
      </div>
      <h2 title="{_esc(item.source_file)}">{_esc(format_document_name(item.source_file))}</h2>
      <div class="meta">{_esc(humanize_doc_type(item.doc_type))} · {_esc(item.section_heading or 'Ringkasan dokumen')} · Hal. {int(item.page_number)} (PDF) · skor {float(item.similarity_score):.2f}</div>
      <div class="meta" style="font-size:12.5px;margin-top:4px;">Berkas: {_esc(item.source_file)}</div>
      <blockquote class="pd-quote">“{_esc(item.text)}”</blockquote>
    </div>
    """.strip()


def render_rag_results_html(result: Any) -> str:
    """Compact HTML rendering of a knowledge search (summary + hit cards) for non-interactive use."""
    status = _rag_status(result)
    summary = render_rag_summary_html(result)
    if status in {"empty_query", "rejected_out_of_domain"}:
        return summary
    cards = []
    for idx, item in enumerate(getattr(result, "items", []) or [], start=1):
        cards.append(
            f"""<div class="pd-result{' selected' if idx == 1 else ''}" title="{_esc(item.source_file)}">
              <div class="meta"><span>{_esc(humanize_doc_type(item.doc_type))} · Hal. {int(item.page_number)}</span><b>{float(item.similarity_score):.2f}</b></div>
              <h3>{_esc(item.section_heading or format_document_name(item.source_file))}</h3>
              <p>{_esc(_short(item.text, 220))}</p>
            </div>"""
        )
    return summary + "".join(cards)


def render_ops_stats_html(snap: Dict[str, Any]) -> str:
    """Four live stat cards (shelters open, remaining capacity, fleet ready, active blockades)."""
    shelters = snap.get("shelters") or []
    fleet = snap.get("fleet") or []
    blocked = snap.get("blocked_zones") or []
    open_cnt = sum(1 for s in shelters if s.get("status") == "OPEN")
    total_rem = sum(int(s.get("remaining_capacity", 0)) for s in shelters)
    ready = sum(1 for f in fleet if f.get("status") == "READY")
    cards = (
        ("Shelter terbuka", "home", f"{open_cnt} <small>/ {len(shelters)}</small>"),
        ("Sisa kapasitas", "shield", f"{_fmt_int(total_rem)} <small>jiwa</small>"),
        ("Armada siap", "truck", f"{ready} <small>/ {len(fleet)}</small>"),
        ("Blokade aktif", "route", f"{len(blocked)} <small>ruas</small>"),
    )
    return '<div class="pd-stats">' + "".join(
        f'<div class="pd-stat"><div class="between"><span>{_esc(lbl)}</span>{icon_svg(ic, 18)}</div><b>{val}</b></div>'
        for lbl, ic, val in cards
    ) + "</div>"


def render_shelter_fleet_cards_html(
    shelters: Sequence[Dict[str, Any]],
    fleet: Sequence[Dict[str, Any]],
    bmkg: Dict[str, Any],
) -> str:
    """Render BMKG status, shelter capacity bars, and fleet readiness from the operations database."""
    ok_bmkg = bool(bmkg.get("ok"))
    alert_label = humanize_bmkg_alert(str(bmkg.get("aceh_alert_level") or "TIDAK_TERHUBUNG"))
    if ok_bmkg:
        mag = bmkg.get("magnitude")
        dist_val = bmkg.get("distance_to_banda_aceh_km")
        dist_txt = _fmt_num(float(dist_val), 1) if dist_val is not None else "-"
        bmkg_state = f'<span class="good" style="display:inline-flex;gap:7px;align-items:center;font-size:13px;"><span class="dot"></span>{_esc(alert_label)}</span>'
        bmkg_detail = (
            f'<div class="pd-note" style="margin-top:8px;">Magnitudo {_esc(mag if mag is not None else "-")} · '
            f"{_esc(dist_txt)} km dari Banda Aceh · {_esc(bmkg.get('wilayah') or '-')} · Potensi: {_esc(bmkg.get('potensi') or '-')}</div>"
        )
    else:
        bmkg_state = (
            '<span class="warn" style="display:inline-flex;gap:7px;align-items:center;font-size:13px;">'
            f'<span class="dot"></span>Data langsung tidak tersedia · {_esc(alert_label)}</span>'
        )
        bmkg_detail = f'<div class="pd-note" style="margin-top:8px;">{_esc(bmkg.get("error_message") or "Menunggu pembaruan feed BMKG TEWS.")} Tekan Segarkan untuk mencoba lagi.</div>'
    bmkg_card = (
        f'<div class="pd-panel pd-panel-tight" style="margin-bottom:22px;"><div class="pd-strip">'
        f'<h3>{icon_svg("pulse", 18)}Monitor gempa BMKG</h3>{bmkg_state}</div>{bmkg_detail}</div>'
    )

    bars = []
    for sh in shelters:
        cap = max(1, int(sh.get("capacity", 1)))
        occ = int(sh.get("current_occupancy", 0))
        rem = int(sh.get("remaining_capacity", 0))
        pct = min(100.0, round((occ / cap) * 100.0, 1))
        sh_id = str(sh.get("shelter_id", ""))
        status_raw = str(sh.get("status", "OPEN"))
        status_txt = humanize_shelter_status(status_raw)
        st_cls = "good" if status_raw == "OPEN" else "warn"
        bars.append(
            f"""<div class="pd-bar-row" title="{_esc(sh.get('name'))}">
              <div class="between"><b>{_esc(humanize_shelter_id(sh_id))}</b><small>{_fmt_int(rem)} tersisa · <span class="{st_cls}">{_esc(status_txt)}</span></small></div>
              <div class="statbar{' is-warn' if pct >= 85 else ''}" role="img" aria-label="Terisi {_fmt_num(pct)} persen"><i style="width:{pct}%"></i></div>
            </div>"""
        )

    rows = []
    for f in fleet:
        raw_st = str(f.get("status", "READY"))
        cls = "good" if raw_st == "READY" else ("accent" if raw_st == "DEPLOYED" else "warn")
        rows.append(
            f'<tr><td><b>{_esc(f.get("truck_id"))}</b></td><td class="muted">{_esc(f.get("unit_name"))}</td>'
            f'<td>{_fmt_int(int(f.get("capacity", 0)))}</td>'
            f'<td><span class="{cls}" style="display:inline-flex;gap:7px;align-items:center;"><span class="dot"></span>{_esc(humanize_fleet_status(raw_st))}</span></td></tr>'
        )

    return (
        bmkg_card
        + '<div class="pd-two-html" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:22px;">'
        + '<div class="pd-panel"><h2 style="font-size:21px;margin-bottom:17px;">Kapasitas shelter</h2>'
        + f'<div class="pd-bars">{"".join(bars)}</div>'
        + '<p class="pd-note" style="margin-top:16px;">Batang menunjukkan persentase terisi menurut basis data operasional simulasi.</p></div>'
        + '<div class="pd-panel"><h2 style="font-size:21px;margin-bottom:6px;">Kesiapan armada</h2>'
        + '<div class="pd-tablewrap"><table class="pd-table"><thead><tr><th>Unit</th><th>Kendaraan</th><th>Kapasitas</th><th>Status</th></tr></thead>'
        + f'<tbody>{"".join(rows)}</tbody></table></div></div>'
        + "</div>"
    )
