"""Post-generation grounding and citation verifier for RAG + MCP answers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

SAFE_OOD_REFUSAL_TEMPLATE = (
    "Maaf, informasi yang Anda tanyakan tidak ditemukan di dalam korpus dokumen "
    "kebencanaan BPBD Banda Aceh maupun basis data operasional kami (di luar cakupan domain). "
    "Saya tidak dapat memberikan jawaban tanpa dukungan fakta yang terverifikasi."
)

_CITATION_PATTERN = re.compile(
    r"\[Sumber:\s*([^,\]]+?)\s*,\s*Hal\.\s*(\d+)(?:\s*[-–]\s*(\d+))?(?:\s*,\s*Bagian:\s*([^\]]+))?\s*\]",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CitationRef:
    """Verified or claimed document citation."""

    source_file: str
    page_number: int


@dataclass(frozen=True)
class GroundingReport:
    """Structured audit report of answer citations against tool observations."""

    is_grounded: bool
    has_rag_accepted: bool
    has_rag_rejected_only: bool
    missing_citations: bool
    valid_citations: Tuple[CitationRef, ...]
    invalid_citations: Tuple[CitationRef, ...]
    allowed_citations: Tuple[CitationRef, ...]
    issues: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_grounded": self.is_grounded,
            "has_rag_accepted": self.has_rag_accepted,
            "has_rag_rejected_only": self.has_rag_rejected_only,
            "missing_citations": self.missing_citations,
            "valid_citations": [
                {"source_file": c.source_file, "page_number": c.page_number}
                for c in self.valid_citations
            ],
            "invalid_citations": [
                {"source_file": c.source_file, "page_number": c.page_number}
                for c in self.invalid_citations
            ],
            "issues": list(self.issues),
        }


CARRIED_SOURCES_TOOL = "sumber_terverifikasi_sebelumnya"
"""Pseudo-tool name for RAG sources verified in earlier turns of the same conversation."""


def carried_sources_observation(chunks: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Wrap previously verified RAG chunks so follow-up answers may cite them without a new search."""
    results = [dict(c) for c in chunks or () if c.get("source_file") and isinstance(c.get("page_number"), int)]
    if not results:
        return None
    return {"tool_name": CARRIED_SOURCES_TOOL, "ok": True, "data": {"status": "accepted", "results": results}}


def extract_allowed_citations(observations: Sequence[Dict[str, Any]]) -> Tuple[CitationRef, ...]:
    """Collect unique (source_file, page_number) pairs observed from accepted RAG outputs."""
    allowed: Dict[Tuple[str, int], CitationRef] = {}
    for obs in observations:
        if obs.get("tool_name") not in ("cari_dokumen_sop", CARRIED_SOURCES_TOOL) or not obs.get("ok"):
            continue
        data = obs.get("data") or {}
        if data.get("status") != "accepted":
            continue
        for item in data.get("results") or []:
            source = str(item.get("source_file", "")).strip()
            page = item.get("page_number")
            if source and isinstance(page, int):
                key = (source.lower(), page)
                allowed[key] = CitationRef(source_file=source, page_number=page)
    return tuple(allowed.values())


def extract_cited_sources(answer_text: str) -> Tuple[CitationRef, ...]:
    """Parse `[Sumber: <file>, Hal. <int>(-<int>)(, Bagian: ...)]` tags from generated answer."""
    refs: List[CitationRef] = []
    seen = set()
    for match in _CITATION_PATTERN.finditer(answer_text or ""):
        source = match.group(1).strip()
        start_page = int(match.group(2))
        end_raw = match.group(3)
        end_page = int(end_raw) if end_raw else start_page
        pages = (
            range(start_page, end_page + 1)
            if start_page <= end_page and (end_page - start_page) <= 20
            else (start_page, end_page)
        )
        for page in pages:
            key = (source.lower(), page)
            if key not in seen:
                seen.add(key)
                refs.append(CitationRef(source_file=source, page_number=page))
    return tuple(refs)


def verify_grounding(answer_text: str, observations: Sequence[Dict[str, Any]]) -> GroundingReport:
    """Verify that RAG claims cite real retrieved chunks and OOD refusals do not hallucinate."""
    allowed = extract_allowed_citations(observations)
    allowed_keys = {(ref.source_file.lower(), ref.page_number) for ref in allowed}
    cited = extract_cited_sources(answer_text)

    rag_obs = [o for o in observations if o.get("tool_name") == "cari_dokumen_sop" and o.get("ok")]
    other_ok_obs = [
        o for o in observations if o.get("tool_name") not in ("cari_dokumen_sop", CARRIED_SOURCES_TOOL) and o.get("ok")
    ]
    has_rag_accepted = any((o.get("data") or {}).get("status") == "accepted" for o in rag_obs)
    has_rag_rejected = any((o.get("data") or {}).get("status") == "rejected_out_of_domain" for o in rag_obs)
    has_rag_rejected_only = bool(has_rag_rejected and not has_rag_accepted and not other_ok_obs)

    valid_refs = tuple(ref for ref in cited if (ref.source_file.lower(), ref.page_number) in allowed_keys)
    invalid_refs = tuple(ref for ref in cited if (ref.source_file.lower(), ref.page_number) not in allowed_keys)

    issues: List[str] = []
    missing_citations = False

    if invalid_refs:
        bad_str = ", ".join(f"{r.source_file} Hal. {r.page_number}" for r in invalid_refs)
        issues.append(f"Sitasi tidak cocok dengan hasil retrieval RAG: {bad_str}.")

    if has_rag_accepted and not valid_refs:
        missing_citations = True
        issues.append(
            "Jawaban berbasis RAG wajib menyertakan minimal satu sitasi valid berformat "
            "[Sumber: <source_file>, Hal. <page_number>]."
        )

    is_grounded = not issues
    return GroundingReport(
        is_grounded=is_grounded,
        has_rag_accepted=has_rag_accepted,
        has_rag_rejected_only=has_rag_rejected_only,
        missing_citations=missing_citations,
        valid_citations=valid_refs,
        invalid_citations=invalid_refs,
        allowed_citations=allowed,
        issues=tuple(issues),
    )
