"""Synchronous operational service coordinating SQLite live field state, BMKG, RAG, and routing."""

from __future__ import annotations

import os
from pathlib import Path
import threading
import time
from typing import Any, Dict, Optional, Sequence

from dotenv import load_dotenv

from src.bmkg_service import fetch_latest_bmkg_earthquake
from src.bpbd_db import BPBDDatabase, BPBDDatabaseError
from src.knowledge_base.retriever import SearchMode, SemanticRetriever
from src.ui.components import (
    render_header_kpi_strip,
    render_ops_stats_html,
    render_rag_results_html,
    render_shelter_fleet_cards_html,
    render_sidebar_footer_html,
)
from src.ui.labels import humanize_danger_id, humanize_shelter_id
from src.ui.real_map import render_real_leaflet_map
from src.ui.route_ops import RoutingAndOptimizationService

ROOT = Path(__file__).resolve().parent.parent.parent


class OperationsService:
    """Handles live SQLite operations, RAG exploration, BMKG telemetry, and real spatial routing."""

    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        api_key: Optional[str] = None,
        retriever: Any = None,
    ):
        self.db_path = Path(db_path) if db_path is not None else None
        self.db = BPBDDatabase(self.db_path)
        self.db.ensure_initialized()
        self._explicit_api_key = api_key
        self._retriever = retriever
        self._retriever_lock = threading.Lock()
        self._bmkg_cache: Optional[Dict[str, Any]] = None
        self._bmkg_fetched_at: float = 0.0
        self.routing = RoutingAndOptimizationService(self.db)

    def effective_api_key(self) -> str:
        if self._explicit_api_key is not None:
            return self._explicit_api_key.strip()
        load_dotenv(override=False)
        return os.getenv("GEMINI_API_KEY", "").strip()

    def get_retriever(self) -> SemanticRetriever:
        if self._retriever is not None:
            return self._retriever
        with self._retriever_lock:
            if self._retriever is None:
                self._retriever = SemanticRetriever()
        return self._retriever

    def warmup_knowledge_base(self) -> bool:
        """Warm ChromaDB + SentenceTransformer safely without raising on failure."""
        try:
            self.get_retriever()
            return True
        except Exception:
            return False

    def get_corpus_count(self) -> int:
        if self._retriever is not None:
            try:
                vs = getattr(self._retriever, "vector_store", None)
                if vs is not None:
                    return int(vs.count())
            except Exception:
                return 0
        chroma_sqlite = ROOT / "data" / "chroma_db" / "chroma.sqlite3"
        if chroma_sqlite.exists():
            try:
                import sqlite3

                with sqlite3.connect(str(chroma_sqlite), timeout=2.0) as conn:
                    row = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()
                    if row:
                        return int(row[0])
            except Exception:
                pass
        return 0

    def get_bmkg_snapshot(self, force_refresh: bool = False) -> Dict[str, Any]:
        now = time.monotonic()
        if not force_refresh and self._bmkg_cache is not None and (now - self._bmkg_fetched_at) < 180.0:
            return dict(self._bmkg_cache)
        payload = fetch_latest_bmkg_earthquake(timeout=4.0)
        self._bmkg_cache = payload
        self._bmkg_fetched_at = now
        return dict(payload)

    def get_operational_snapshot(
        self,
        *,
        refresh_bmkg: bool = False,
        skip_bmkg_network: bool = False,
        mcp_connected: bool = False,
        section_title: str = "Pusat Komando",
    ) -> Dict[str, Any]:
        """Return synced telemetry for KPI strip, Bento cards, overview map, and logs."""
        shelters = self.db.list_shelters()
        fleet = self.db.list_fleet()
        logs = self.db.list_dispatch_logs(limit=15)
        blocked_zones = self.db.list_blocked_zones(active_only=True)
        hazard_demands = self.db.list_hazard_demands()
        if skip_bmkg_network and self._bmkg_cache is None:
            bmkg = {
                "ok": False,
                "source": "bmkg_pending_load",
                "aceh_alert_level": "TIDAK_TERHUBUNG",
                "magnitude": None,
                "distance_to_banda_aceh_km": None,
                "error_message": "Mode Pemantauan Lokal",
            }
        else:
            bmkg = self.get_bmkg_snapshot(force_refresh=refresh_bmkg)
        corpus_count = self.get_corpus_count()

        header_html = render_header_kpi_strip(
            bmkg=bmkg,
            shelters=shelters,
            fleet=fleet,
            corpus_count=corpus_count,
            mcp_connected=mcp_connected,
            section_title=section_title,
        )
        sidebar_footer_html = render_sidebar_footer_html(
            mcp_connected=mcp_connected,
            bmkg=bmkg,
            hitl_enabled=True,
        )
        cards_html = render_shelter_fleet_cards_html(shelters, fleet, bmkg)
        overview_map_html = render_real_leaflet_map(
            shelters=shelters,
            hazard_demands=hazard_demands,
            blocked_zones=blocked_zones,
            height_px=420,
        )
        log_rows = [
            [
                row["dispatch_id"],
                humanize_danger_id(row["danger_point"]),
                humanize_shelter_id(row["shelter_id"]),
                row["evacuee_count"],
                ", ".join(row["truck_ids"]),
                row["notes"] or "-",
                row["created_at"],
            ]
            for row in logs
        ]
        blockade_rows = [
            [b["zone_id"], b["label"], b["lat"], b["lon"], int(b["radius_m"]), b["reason"] or "-"]
            for b in blocked_zones
        ]
        demand_rows = [
            [humanize_danger_id(d["danger_point"]), d["name"], d["evacuee_estimate"], d["lat"], d["lon"]]
            for d in hazard_demands
        ]
        ready_truck_ids = [f["truck_id"] for f in fleet if f["status"] == "READY"]
        stats_html = render_ops_stats_html(
            {"shelters": shelters, "fleet": fleet, "blocked_zones": blocked_zones}
        )
        return {
            "stats_html": stats_html,
            "header_html": header_html,
            "sidebar_footer_html": sidebar_footer_html,
            "cards_html": cards_html,
            "overview_map_html": overview_map_html,
            "log_rows": log_rows,
            "blockade_rows": blockade_rows,
            "blockade_choices": [f"{b['zone_id']}: {b['label']}" for b in blocked_zones],
            "demand_rows": demand_rows,
            "shelters": shelters,
            "fleet": fleet,
            "blocked_zones": blocked_zones,
            "hazard_demands": hazard_demands,
            "bmkg": bmkg,
            "ready_truck_ids": ready_truck_ids,
        }

    def run_rag_search(
        self,
        query: str,
        mode: str = "hybrid",
        doc_type: str = "Semua",
        threshold: float = 0.50,
        alpha: float = 0.70,
        top_k: int = 4,
    ) -> Dict[str, Any]:
        try:
            retriever = self.get_retriever()
            prev_threshold = float(getattr(retriever, "threshold", 0.50))
            retriever.threshold = float(threshold)
            try:
                mode_enum = SearchMode(mode)
                doc_filter = None if (not doc_type or doc_type == "Semua") else doc_type
                res = retriever.retrieve(
                    query=query,
                    top_k=int(top_k),
                    doc_type=doc_filter,
                    mode=mode_enum,
                    alpha=float(alpha),
                )
            finally:
                retriever.threshold = prev_threshold
            return {"status": res.status.value, "html": render_rag_results_html(res), "result": res}
        except Exception as exc:
            return {
                "status": "error",
                "html": f'<div class="glass-subcard" style="color:#FECACA;">Gagal menelusuri basis pengetahuan: {exc}</div>',
                "result": None,
            }

    def submit_manual_dispatch(
        self,
        danger_point: str,
        shelter_id: str,
        evacuee_count: Any,
        truck_ids: Sequence[str],
        notes: str = "",
    ) -> Dict[str, Any]:
        if evacuee_count is None:
            return {"ok": False, "message": "Masukkan jumlah pengungsi (jiwa) terlebih dahulu."}
        try:
            receipt = self.db.create_dispatch(
                danger_point=danger_point,
                shelter_id=shelter_id,
                evacuee_count=int(evacuee_count),
                truck_ids=list(truck_ids or ()),
                notes=notes or "",
            )
            msg = (
                f"Penugasan #{receipt['dispatch_id']} berhasil dicatat: {receipt['evacuee_count']} warga "
                f"`{receipt['danger_point']}` → `{receipt['shelter_id']}` memakai {', '.join(receipt['truck_ids'])}."
            )
            return {"ok": True, "receipt": receipt, "message": msg}
        except BPBDDatabaseError as exc:
            return {"ok": False, "message": f"[{exc.code}] {exc.message} ({exc.suggestion})"}
        except Exception as exc:
            return {"ok": False, "message": f"Gagal mencatat penugasan: {exc}"}

    def add_blocked_zone_record(
        self,
        label: str,
        lat: Any,
        lon: Any,
        radius_m: Any = 250.0,
        reason: str = "",
    ) -> Dict[str, Any]:
        if lat is None or lon is None or radius_m is None or not str(label or "").strip():
            return {"ok": False, "message": "Isi nama lokasi, latitude, longitude, dan radius blokade secara lengkap."}
        try:
            zone = self.db.add_blocked_zone(
                label=str(label).strip(), lat=float(lat), lon=float(lon), radius_m=float(radius_m), reason=reason or ""
            )
            return {"ok": True, "zone": zone, "message": f"Blokade #{zone['zone_id']} `{zone['label']}` diaktifkan ({zone['lat']:.5f}, {zone['lon']:.5f}, r={zone['radius_m']:.0f} m)."}
        except Exception as exc:
            return {"ok": False, "message": f"Gagal menambah blokade: {exc}"}

    def remove_blocked_zone_record(self, selection_label: str) -> Dict[str, Any]:
        try:
            zone_id = int(str(selection_label).split(":", 1)[0].strip())
            removed = self.db.remove_blocked_zone(zone_id)
            return {"ok": removed, "message": f"Blokade #{zone_id} dibuka kembali." if removed else "Blokade tidak ditemukan."}
        except Exception as exc:
            return {"ok": False, "message": f"Pilih blokade yang valid terlebih dahulu ({exc})."}

    def update_field_condition(
        self,
        *,
        danger_point: Optional[str] = None,
        evacuee_estimate: Optional[int] = None,
        shelter_id: Optional[str] = None,
        shelter_status: Optional[str] = None,
        truck_id: Optional[str] = None,
        fleet_status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update live field telemetry (demand headcounts, shelter OPEN/FULL/CLOSED, fleet status)."""
        updates = []
        try:
            if danger_point and evacuee_estimate is not None:
                res = self.db.update_hazard_demand(danger_point, int(evacuee_estimate))
                updates.append(f"Estimasi {res['danger_point']} = {res['evacuee_estimate']} jiwa")
            if shelter_id and shelter_status:
                res_s = self.db.update_shelter_status(shelter_id, status=shelter_status)
                updates.append(f"Shelter {res_s['shelter_id']} = {res_s['status']}")
            if truck_id and fleet_status:
                res_f = self.db.update_fleet_status(truck_id, fleet_status)
                updates.append(f"Armada {res_f['truck_id']} = {res_f['status']}")
            if not updates:
                return {"ok": False, "message": "Tidak ada pembaruan lapangan yang dipilih."}
            return {"ok": True, "message": "Berhasil diperbarui: " + " | ".join(updates)}
        except Exception as exc:
            return {"ok": False, "message": f"Gagal memperbarui kondisi lapangan: {exc}"}

    def reset_simulation_db(self, confirmed: bool) -> Dict[str, Any]:
        if not confirmed:
            return {
                "ok": False,
                "message": "Centang kotak konfirmasi reset simulasi terlebih dahulu (perlindungan Human-in-the-Loop).",
            }
        self.db.initialize(reset=True)
        return {"ok": True, "message": "Basis data operasional BPBD berhasil dikembalikan ke kondisi awal."}
