"""FastMCP tool server exposing BPBD Banda Aceh operations, solvers, and RAG retrieval."""

from __future__ import annotations

import difflib
import json
import logging
import os
import random
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

# Ensure third-party ML/DB libraries never write noisy banners to MCP stdio stdout.
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TQDM_DISABLE", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.WARNING,
    stream=sys.stderr,
    format="%(levelname)s [%(name)s]: %(message)s",
)

import numpy as np
from fastmcp import FastMCP
from pydantic import ValidationError

from src.bmkg_service import fetch_latest_bmkg_earthquake
from src.bpbd_db import BPBDDatabase, BPBDDatabaseError, VALID_FLEET_STATUSES
from src.ga_solver import GASettings, TsunamiVRPGeneticAlgorithm
from src.graph_model import build_banda_aceh_graph
from src.mcp_schemas import (
    VALID_DOC_TYPES,
    _CariDokumenInput,
    _CatatPenugasanInput,
    _CekArmadaInput,
    _CekLogInput,
    _CekShelterInput,
    _HitungRuteInput,
    _HitungRuteOsmInput,
    _OptimasiArmadaInput,
)
from src.osm_router import build_live_matrix_data, route_from_coordinates
from src.search import a_star_search

mcp = FastMCP("bpbd-banda-aceh-mcp")
_RETRIEVER_INSTANCE: Any = None
_RETRIEVER_LOCK = threading.Lock()


def _resolve_db(db_path: Optional[Path | str] = None) -> BPBDDatabase:
    raw = db_path if db_path is not None else os.getenv("BPBD_DB_PATH")
    db = BPBDDatabase(raw if raw else None)
    db.ensure_initialized()
    return db


def _get_retriever() -> Any:
    """Return the process-wide retriever; the lock stops warmup and a first query loading it twice."""
    global _RETRIEVER_INSTANCE
    if _RETRIEVER_INSTANCE is None:
        with _RETRIEVER_LOCK:
            if _RETRIEVER_INSTANCE is None:
                from src.knowledge_base.retriever import SemanticRetriever

                _RETRIEVER_INSTANCE = SemanticRetriever()
    return _RETRIEVER_INSTANCE


def _ok(data: Dict[str, Any]) -> str:
    return json.dumps({"ok": True, "data": data}, ensure_ascii=False)


def _err(
    code: str,
    message: str,
    suggestion: str = "",
    valid_options: Optional[Sequence[Any]] = None,
    details: Optional[Dict[str, Any]] = None,
) -> str:
    payload: Dict[str, Any] = {
        "ok": False,
        "error": {
            "code": code,
            "message": message,
            "suggestion": suggestion,
            "valid_options": list(valid_options or []),
        },
    }
    if details is not None:
        payload["error"]["details"] = details
    return json.dumps(payload, ensure_ascii=False)


def _validation_error_response(exc: ValidationError, valid_options: Optional[Sequence[Any]] = None) -> str:
    issues = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in exc.errors())
    return _err(
        code="VALIDATION_ERROR",
        message=f"Argumen tidak valid: {issues}",
        suggestion="Perbaiki tipe atau rentang nilai argumen sesuai skema tool.",
        valid_options=valid_options,
    )


def _closest_suggestion(value: str, candidates: Sequence[str], label: str) -> str:
    matches = difflib.get_close_matches(value, list(candidates), n=2, cutoff=0.45)
    if matches:
        return f"Gunakan {label} terdekat yang valid: '{matches[0]}'."
    return f"Pilih {label} dari daftar valid_options."


def handle_cari_dokumen_sop(
    query: str,
    doc_type: Optional[str] = None,
    top_k: int = 4,
    threshold: Optional[float] = None,
    retriever: Any = None,
) -> str:
    try:
        args = _CariDokumenInput(query=query, doc_type=doc_type, top_k=top_k, threshold=threshold)
    except ValidationError as exc:
        return _validation_error_response(exc, valid_options=VALID_DOC_TYPES)

    active_retriever = retriever or _get_retriever()
    prev_threshold = getattr(active_retriever, "threshold", None)
    if args.threshold is not None and hasattr(active_retriever, "threshold"):
        active_retriever.threshold = float(args.threshold)
    try:
        result = active_retriever.retrieve(query=args.query, top_k=args.top_k, doc_type=args.doc_type)
    finally:
        if args.threshold is not None and prev_threshold is not None:
            active_retriever.threshold = prev_threshold

    chunks = [
        {
            "chunk_id": item.chunk_id,
            "source_file": item.source_file,
            "doc_title": item.doc_title,
            "doc_type": item.doc_type,
            "page_number": int(item.page_number),
            "section_heading": item.section_heading,
            "similarity_score": round(float(item.similarity_score), 4),
            "text": item.text,
            "citation_tag": f"[Sumber: {item.source_file}, Hal. {int(item.page_number)}]",
        }
        for item in result.items
    ]
    citation_keys = [f"{c['source_file']}#{c['page_number']}" for c in chunks]
    return _ok(
        {
            "query": args.query,
            "status": result.status.value,
            "mode": result.mode.value,
            "top_score": round(float(result.top_score), 4),
            "threshold": round(float(result.threshold), 4),
            "rejection_reason": result.rejection_reason,
            "citation_keys": citation_keys,
            "results": chunks,
        }
    )


def handle_cek_status_shelter(
    shelter_id: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _CekShelterInput(shelter_id=shelter_id)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db = _resolve_db(db_path)
    valid_ids = db.valid_shelter_ids()
    target = args.shelter_id.strip() if args.shelter_id and args.shelter_id.strip() else None
    shelters = db.list_shelters(shelter_id=target)
    if target is not None and not shelters:
        return _err(
            code="SHELTER_NOT_FOUND",
            message=f"Shelter '{target}' tidak ditemukan dalam database BPBD.",
            suggestion=_closest_suggestion(target, valid_ids, "shelter_id"),
            valid_options=valid_ids,
        )
    return _ok({"count": len(shelters), "shelters": shelters})


def handle_cek_armada_evakuasi(
    status: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _CekArmadaInput(status=status)
    except ValidationError as exc:
        return _validation_error_response(exc, valid_options=VALID_FLEET_STATUSES)

    db = _resolve_db(db_path)
    units = db.list_fleet(status=args.status)
    ready_units = [u for u in units if u["status"] == "READY"] if args.status is None else (units if args.status == "READY" else [])
    return _ok(
        {
            "filter_status": args.status or "ALL",
            "count": len(units),
            "total_capacity": sum(u["capacity"] for u in units),
            "total_ready_capacity": sum(u["capacity"] for u in ready_units),
            "units": units,
        }
    )


def _apply_blocked_edges(graph: Any, blocked_edges: Sequence[str]) -> Optional[str]:
    for raw in blocked_edges:
        if "-" not in raw:
            return _err(
                code="INVALID_EDGE_FORMAT",
                message=f"Format ruas jalan diblokir '{raw}' harus '<Asal>-<Tujuan>'.",
                suggestion="Gunakan format contoh 'Ulee_Lheue-Lambung_Junction'.",
                valid_options=sorted(graph.state_space),
            )
        origin, dest = (part.strip() for part in raw.split("-", 1))
        if origin not in graph.nodes or dest not in graph.nodes:
            return _err(
                code="INVALID_EDGE_NODE",
                message=f"Simpul pada ruas '{raw}' tidak ditemukan di graf evakuasi.",
                suggestion=_closest_suggestion(origin if origin not in graph.nodes else dest, sorted(graph.state_space), "ID simpul"),
                valid_options=sorted(graph.state_space),
            )
        matched = False
        for edge in graph.adjacency.get(origin, []):
            if edge.destination == dest:
                edge.is_passable = False
                matched = True
        for edge in graph.adjacency.get(dest, []):
            if edge.destination == origin:
                edge.is_passable = False
                matched = True
        if not matched:
            return _err(
                code="EDGE_NOT_FOUND",
                message=f"Tidak ada ruas jalan langsung antara '{origin}' dan '{dest}'.",
                suggestion="Periksa daftar simpul terhubung atau kosongkan blocked_edges.",
                valid_options=[f"{origin}-{e.destination}" for e in graph.adjacency.get(origin, [])],
            )
    return None


def handle_hitung_rute_evakuasi(
    start_node: str,
    blocked_edges: Optional[List[str]] = None,
) -> str:
    try:
        args = _HitungRuteInput(start_node=start_node, blocked_edges=blocked_edges)
    except ValidationError as exc:
        return _validation_error_response(exc)

    graph = build_banda_aceh_graph()
    valid_nodes = sorted(graph.state_space)
    start = args.start_node.strip()
    if start not in graph.state_space:
        return _err(
            code="INVALID_NODE",
            message=f"Simpul awal '{start}' tidak terdaftar di graf evakuasi Banda Aceh.",
            suggestion=_closest_suggestion(start, valid_nodes, "start_node"),
            valid_options=valid_nodes,
        )

    if args.blocked_edges:
        block_err = _apply_blocked_edges(graph, args.blocked_edges)
        if block_err is not None:
            return block_err

    result = a_star_search(graph, start)
    if not result.path or result.target_shelter is None:
        return _err(
            code="NO_ROUTE_FOUND",
            message=f"Tidak ada jalur aman dari '{start}' dengan blokade ruas {args.blocked_edges or []}.",
            suggestion="Kurangi daftar blocked_edges atau evakuasi dari simpul terdekat yang masih terbuka.",
            valid_options=valid_nodes,
        )

    return _ok(
        {
            "algorithm": result.algorithm_name,
            "start_node": result.start_node,
            "target_shelter": result.target_shelter,
            "path": result.path,
            "total_cost": round(float(result.total_cost), 4),
            "nodes_expanded": int(result.nodes_expanded),
            "blocked_edges": list(args.blocked_edges or []),
            "execution_time_ms": round(float(result.execution_time_ms), 4),
        }
    )


def _finite_minutes(value: Any) -> Optional[float]:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if np.isfinite(num) else None


def _split_unreachable_zones(matrix_data: Dict[str, Any]) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Separate danger zones cut off by blockades (no finite route to any open shelter) from the GA input."""
    danger_ids = list(matrix_data["danger_ids"])
    capacities = list(matrix_data["capacities"])
    keep_idx: List[int] = []
    unreachable: List[Dict[str, Any]] = []
    for i, did in enumerate(danger_ids):
        row = matrix_data["time_min"][i]
        reachable = any(_finite_minutes(t) is not None and int(capacities[j]) > 0 for j, t in enumerate(row))
        if reachable:
            keep_idx.append(i)
        else:
            unreachable.append({"danger_point": did, "evacuee_estimate": int(matrix_data["demands"][i])})
    if not unreachable:
        return matrix_data, []
    filtered = {
        **matrix_data,
        "danger_ids": [danger_ids[i] for i in keep_idx],
        "time_min": [matrix_data["time_min"][i] for i in keep_idx],
        "distance_m": [matrix_data["distance_m"][i] for i in keep_idx],
        "demands": [matrix_data["demands"][i] for i in keep_idx],
    }
    return filtered, unreachable


def _json_safe(value: Any) -> Any:
    """Replace non-finite floats (inf/NaN) with None so observations stay strict-JSON friendly."""
    if isinstance(value, float):
        return value if np.isfinite(value) else None
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


def handle_optimasi_alokasi_armada(
    num_trucks: int = 5,
    truck_capacity: int = 600,
    seed: int = 42,
    matrix_path: Optional[Path | str] = None,
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _OptimasiArmadaInput(num_trucks=num_trucks, truck_capacity=truck_capacity, seed=seed)
    except ValidationError as exc:
        return _validation_error_response(exc)

    resolved_matrix = Path(matrix_path) if matrix_path is not None else ROOT / "data" / "distance_matrix.json"
    live_matrix_data = None
    active_blockades = 0
    if matrix_path is None:
        try:
            db = _resolve_db(db_path)
            live_matrix_data = build_live_matrix_data(db, resolved_matrix)
            active_blockades = int(live_matrix_data.get("active_blocked_zones", 0))
        except Exception:
            live_matrix_data = None
    if live_matrix_data is None:
        try:
            live_matrix_data = json.loads(resolved_matrix.read_text(encoding="utf-8"))
        except Exception:
            live_matrix_data = None

    unreachable: List[Dict[str, Any]] = []
    if live_matrix_data is not None:
        live_matrix_data, unreachable = _split_unreachable_zones(live_matrix_data)
        if not live_matrix_data["danger_ids"]:
            return _err(
                code="ALL_ZONES_UNREACHABLE",
                message="Seluruh titik bahaya terisolasi blokade jalan sehingga tidak ada rute darat ke shelter terbuka.",
                suggestion=(
                    "Laporkan ke operator: buka kembali blokade melalui menu Operasional & Log atau gunakan "
                    "evakuasi non-darat. Jangan mengulang optimasi dengan parameter armada lain."
                ),
                details={"unreachable_zones": unreachable, "active_db_blockades": active_blockades},
            )

    random.seed(args.seed)
    np.random.seed(args.seed)
    settings = GASettings(
        num_trucks=args.num_trucks,
        truck_capacity=args.truck_capacity,
        pop_size=50,
        generations=50,
    )
    solver = TsunamiVRPGeneticAlgorithm(str(resolved_matrix), settings, matrix_data=live_matrix_data)
    evo = solver.evolve()
    summary = solver.summarize_plan(evo["best_chromosome"])
    total_demand = int(sum(solver.demands))
    total_provided_capacity = int(args.num_trucks * args.truck_capacity)
    unreachable_note = (
        "Titik bahaya terisolasi blokade (dikecualikan dari optimasi, perlu tindakan manual operator): "
        + ", ".join(f"{z['danger_point']} ({z['evacuee_estimate']} jiwa)" for z in unreachable)
        if unreachable
        else ""
    )

    if not summary["is_feasible"]:
        capacity_short = total_provided_capacity < total_demand
        enriched_details = _json_safe(
            {
                **summary,
                "total_demand": total_demand,
                "total_provided_capacity": total_provided_capacity,
                "num_danger_zones": int(solver.num_dangers),
                "zone_demands": dict(zip(solver.danger_ids, solver.demands)),
                "active_db_blockades": active_blockades,
                "unreachable_zones": unreachable,
            }
        )
        suggestion = (
            "Panggil cek_armada_evakuasi(status='READY') untuk mengetahui jumlah unit dan "
            "kapasitas armada yang tersedia di database, lalu jalankan ulang optimasi_alokasi_armada "
            "dengan parameter yang mencukupi total kebutuhan evakuasi."
            if capacity_short
            else (
                "Daya angkut sudah mencukupi; kendala berasal dari kapasitas shelter atau rute. Sampaikan "
                "hasil parsial ini kepada operator tanpa mengulang optimasi berkali-kali."
            )
        )
        return _err(
            code="INFEASIBLE_ALLOCATION",
            message=(
                f"Alokasi {args.num_trucks} truk kapasitas {args.truck_capacity} jiwa "
                f"(total daya angkut {total_provided_capacity} jiwa) belum feasible untuk "
                f"total kebutuhan {total_demand} jiwa (penalti={summary['total_penalty']:.1f})."
                + (f" {unreachable_note}." if unreachable_note else "")
            ),
            suggestion=suggestion,
            details=enriched_details,
        )

    payload: Dict[str, Any] = {
        "settings": {
            "num_trucks": args.num_trucks,
            "truck_capacity": args.truck_capacity,
            "seed": args.seed,
            "active_db_blockades": active_blockades,
        },
        **_json_safe(summary),
    }
    if unreachable:
        payload["unreachable_zones"] = unreachable
        payload["warning"] = unreachable_note
    return _ok(payload)


def handle_catat_penugasan_evakuasi(
    danger_point: str,
    shelter_id: str,
    evacuee_count: int,
    truck_ids: List[str],
    notes: str = "",
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _CatatPenugasanInput(
            danger_point=danger_point,
            shelter_id=shelter_id,
            evacuee_count=evacuee_count,
            truck_ids=truck_ids,
            notes=notes,
        )
    except ValidationError as exc:
        return _validation_error_response(exc)

    db = _resolve_db(db_path)
    try:
        receipt = db.create_dispatch(
            danger_point=args.danger_point.strip(),
            shelter_id=args.shelter_id.strip(),
            evacuee_count=args.evacuee_count,
            truck_ids=args.truck_ids,
            notes=args.notes,
        )
    except BPBDDatabaseError as exc:
        return _err(
            code=exc.code,
            message=exc.message,
            suggestion=exc.suggestion,
            valid_options=exc.valid_options,
        )
    return _ok(receipt)


def handle_cek_log_penugasan(
    limit: int = 10,
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _CekLogInput(limit=limit)
    except ValidationError as exc:
        return _validation_error_response(exc)
    db = _resolve_db(db_path)
    logs = db.list_dispatch_logs(limit=args.limit)
    return _ok({"count": len(logs), "logs": logs})


def handle_cek_gempa_bmkg_live(fetcher: Any = None) -> str:
    fn = fetcher or fetch_latest_bmkg_earthquake
    payload = fn()
    if payload.get("ok"):
        return _ok(payload)
    return _err(
        code="BMKG_OFFLINE",
        message=str(payload.get("error_message", "Feed BMKG tidak terjangkau saat ini.")),
        suggestion="Gunakan pemantauan internal Pusdalops BPBD atau coba ulangi beberapa saat lagi.",
    )


def handle_hitung_rute_osm_riil(
    origin_lat: float,
    origin_lon: float,
    target_shelter_id: Optional[str] = None,
    blocked_lat: Optional[float] = None,
    blocked_lon: Optional[float] = None,
    blocked_radius_m: float = 250.0,
    congestion_factor: float = 1.0,
    graph: Any = None,
    db_path: Optional[Path | str] = None,
) -> str:
    try:
        args = _HitungRuteOsmInput(
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            target_shelter_id=target_shelter_id,
            blocked_lat=blocked_lat,
            blocked_lon=blocked_lon,
            blocked_radius_m=blocked_radius_m,
            congestion_factor=congestion_factor,
        )
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_blocks: List[Dict[str, Any]] = []
    try:
        db = _resolve_db(db_path)
        db_blocks = db.list_blocked_zones(active_only=True)
    except Exception:
        db_blocks = []

    blocked_zones: List[tuple[float, float, float]] = [
        (float(b["lat"]), float(b["lon"]), float(b["radius_m"])) for b in db_blocks
    ]
    if args.blocked_lat is not None and args.blocked_lon is not None:
        blocked_zones.append((float(args.blocked_lat), float(args.blocked_lon), float(args.blocked_radius_m)))

    target = args.target_shelter_id.strip() if args.target_shelter_id and args.target_shelter_id.strip() else None
    result = route_from_coordinates(
        origin_lat=args.origin_lat,
        origin_lon=args.origin_lon,
        target_shelter_id=target,
        blocked_zones=blocked_zones or None,
        congestion_factor=args.congestion_factor,
        graph=graph,
    )
    if not result.get("ok"):
        return _err(
            code=str(result.get("error_code", "OSM_ROUTE_ERROR")),
            message=str(result.get("message", "Gagal menghitung rute OSM riil.")),
            suggestion="Periksa ID shelter tujuan atau kurangi radius blokade zona jalan.",
            valid_options=result.get("valid_options"),
        )
    compact = {k: v for k, v in result.items() if k not in {"ok", "polyline"}}
    compact["active_db_blockades"] = len(db_blocks)
    return _ok(compact)


@mcp.tool()
def cari_dokumen_sop(
    query: str,
    doc_type: Optional[str] = None,
    top_k: int = 4,
    threshold: Optional[float] = None,
) -> str:
    """Cari SOP kebencanaan, regulasi BPBD, Qanun, atau pedoman teknis TES di ChromaDB (Hybrid Search)."""
    return handle_cari_dokumen_sop(query=query, doc_type=doc_type, top_k=top_k, threshold=threshold)


@mcp.tool()
def cek_status_shelter(shelter_id: Optional[str] = None) -> str:
    """Cek kapasitas, okupansi terkini, dan status shelter evakuasi BPBD Banda Aceh di SQLite."""
    return handle_cek_status_shelter(shelter_id=shelter_id)


@mcp.tool()
def cek_armada_evakuasi(status: Optional[str] = None) -> str:
    """Cek daftar unit truk/bus evakuasi BPBD beserta kapasitas dan status (READY/DEPLOYED/MAINTENANCE)."""
    return handle_cek_armada_evakuasi(status=status)


@mcp.tool()
def hitung_rute_evakuasi(start_node: str, blocked_edges: Optional[List[str]] = None) -> str:
    """Hitung rute evakuasi terpendek/teraman memakai algoritma A* Search, mendukung simulasi jalan diblokir."""
    return handle_hitung_rute_evakuasi(start_node=start_node, blocked_edges=blocked_edges)


@mcp.tool()
def optimasi_alokasi_armada(num_trucks: int = 5, truck_capacity: int = 600, seed: int = 42) -> str:
    """Optimasi penugasan armada ke 5 titik bahaya dan 6 shelter riil dengan Genetic Algorithm (OSMnx matrix)."""
    return handle_optimasi_alokasi_armada(num_trucks=num_trucks, truck_capacity=truck_capacity, seed=seed)


@mcp.tool()
def catat_penugasan_evakuasi(
    danger_point: str,
    shelter_id: str,
    evacuee_count: int,
    truck_ids: List[str],
    notes: str = "",
) -> str:
    """Catat transaksi penugasan evakuasi nyata ke SQLite, memperbarui okupansi shelter dan status armada."""
    return handle_catat_penugasan_evakuasi(
        danger_point=danger_point,
        shelter_id=shelter_id,
        evacuee_count=evacuee_count,
        truck_ids=truck_ids,
        notes=notes,
    )


@mcp.tool()
def cek_log_penugasan(limit: int = 10) -> str:
    """Ambil riwayat log transaksi penugasan evakuasi terbaru dari database operasional BPBD."""
    return handle_cek_log_penugasan(limit=limit)


@mcp.tool()
def cek_gempa_bmkg_live() -> str:
    """Ambil data gempa terkini resmi BMKG (TEWS autogempa) lengkap dengan jarak ke Banda Aceh & status Aceh."""
    return handle_cek_gempa_bmkg_live()


@mcp.tool()
def hitung_rute_osm_riil(
    origin_lat: float,
    origin_lon: float,
    target_shelter_id: Optional[str] = None,
    blocked_lat: Optional[float] = None,
    blocked_lon: Optional[float] = None,
    blocked_radius_m: float = 250.0,
    congestion_factor: float = 1.0,
) -> str:
    """Hitung rute evakuasi jalan raya asli OpenStreetMap Banda Aceh dari koordinat GPS menuju shelter aman."""
    return handle_hitung_rute_osm_riil(
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        target_shelter_id=target_shelter_id,
        blocked_lat=blocked_lat,
        blocked_lon=blocked_lon,
        blocked_radius_m=blocked_radius_m,
        congestion_factor=congestion_factor,
    )


def _warmup_mcp_runtime() -> None:
    """Preload heavy ML retriever & OSM graph in background thread after stdio startup."""
    try:
        _get_retriever()
    except Exception:
        pass
    try:
        from src.osm_router import get_cached_banda_aceh_graph

        get_cached_banda_aceh_graph()
    except Exception:
        pass


if __name__ == "__main__":
    _resolve_db()
    threading.Thread(target=_warmup_mcp_runtime, daemon=True).start()
    mcp.run(transport="stdio", show_banner=False)
