"""Unit and real-stdio integration tests for FastMCP server & client (Milestone 4)."""

import asyncio
import json
from pathlib import Path
from typing import List, Optional

import pytest

from src.knowledge_base.retriever import QueryStatus, RetrievalResult, SearchMode
from src.knowledge_base.vector_store import SearchResultItem


class _StubRetriever:
    """In-memory stub for SemanticRetriever so tool unit tests stay fast and offline."""

    def __init__(self, status: QueryStatus = QueryStatus.ACCEPTED):
        self.status = status
        self.last_call = None

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        doc_type: Optional[str] = None,
        source_file: Optional[str] = None,
        mode: SearchMode = SearchMode.HYBRID,
    ) -> RetrievalResult:
        self.last_call = {
            "query": query,
            "top_k": top_k,
            "doc_type": doc_type,
            "mode": mode,
        }
        if self.status == QueryStatus.REJECTED_OOD:
            return RetrievalResult(
                query=query,
                status=QueryStatus.REJECTED_OOD,
                items=[],
                top_score=0.28,
                threshold=0.50,
                mode=mode,
                rejection_reason="Skor di bawah ambang batas domain kebencanaan.",
            )
        items: List[SearchResultItem] = [
            SearchResultItem(
                chunk_id="chunk-01",
                text="Tempat Evakuasi Sementara (TES) wajib berada di luar zona rendaman berat dan tahan gempa.",
                source_file="Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
                doc_title="Perencanaan Tempat Evakuasi Sementara Tsunami",
                doc_type="Pedoman Teknis",
                page_number=14,
                chunk_index=3,
                similarity_score=0.8123,
                distance=0.1877,
                section_heading="BAB II KRITERIA LOKASI TES",
            )
        ]
        return RetrievalResult(
            query=query,
            status=QueryStatus.ACCEPTED,
            items=items,
            top_score=0.8123,
            threshold=0.50,
            mode=mode,
        )


def test_cek_status_shelter_all_specific_and_typo_error(tmp_path: Path):
    from src.mcp_server import handle_cek_status_shelter

    db_path = tmp_path / "bpbd.db"
    all_res = json.loads(handle_cek_status_shelter(db_path=db_path))
    assert all_res["ok"] is True
    assert len(all_res["data"]["shelters"]) == 6

    one_res = json.loads(handle_cek_status_shelter(shelter_id="Museum_Tsunami", db_path=db_path))
    assert one_res["ok"] is True
    assert one_res["data"]["shelters"][0]["shelter_id"] == "Museum_Tsunami"

    err_res = json.loads(handle_cek_status_shelter(shelter_id="Museum Tsunam", db_path=db_path))
    assert err_res["ok"] is False
    assert err_res["error"]["code"] == "SHELTER_NOT_FOUND"
    assert "Museum_Tsunami" in err_res["error"]["valid_options"]
    assert "Museum_Tsunami" in err_res["error"]["suggestion"]


def test_cek_armada_evakuasi_valid_and_invalid_status(tmp_path: Path):
    from src.mcp_server import handle_cek_armada_evakuasi

    db_path = tmp_path / "bpbd.db"
    ok_res = json.loads(handle_cek_armada_evakuasi(status="READY", db_path=db_path))
    assert ok_res["ok"] is True
    assert ok_res["data"]["count"] == 6
    assert ok_res["data"]["total_ready_capacity"] == 3600

    bad_res = json.loads(handle_cek_armada_evakuasi(status="TERBANG", db_path=db_path))
    assert bad_res["ok"] is False
    assert bad_res["error"]["code"] == "VALIDATION_ERROR"
    assert set(bad_res["error"]["valid_options"]) == {"READY", "DEPLOYED", "MAINTENANCE"}


def test_hitung_rute_evakuasi_normal_reroute_and_errors():
    from src.mcp_server import handle_hitung_rute_evakuasi

    normal = json.loads(handle_hitung_rute_evakuasi(start_node="Ulee_Lheue"))
    assert normal["ok"] is True
    assert normal["data"]["target_shelter"] == "Escape_Building_Lambung"
    assert normal["data"]["path"] == ["Ulee_Lheue", "Lambung_Junction", "Escape_Building_Lambung"]

    rerouted = json.loads(
        handle_hitung_rute_evakuasi(
            start_node="Ulee_Lheue",
            blocked_edges=["Ulee_Lheue-Lambung_Junction"],
        )
    )
    assert rerouted["ok"] is True
    assert rerouted["data"]["path"] != normal["data"]["path"]
    assert rerouted["data"]["total_cost"] > normal["data"]["total_cost"]

    typo_err = json.loads(handle_hitung_rute_evakuasi(start_node="Ulee Leu"))
    assert typo_err["ok"] is False
    assert typo_err["error"]["code"] == "INVALID_NODE"
    assert "Ulee_Lheue" in typo_err["error"]["suggestion"]

    edge_err = json.loads(
        handle_hitung_rute_evakuasi(start_node="Ulee_Lheue", blocked_edges=["FORMAT_SALAH"])
    )
    assert edge_err["ok"] is False
    assert edge_err["error"]["code"] == "INVALID_EDGE_FORMAT"


def test_optimasi_alokasi_armada_feasible_infeasible_and_validation(tmp_path: Path):
    from src.mcp_server import handle_optimasi_alokasi_armada

    db_path = tmp_path / "ga_bpbd.db"
    feasible = json.loads(
        handle_optimasi_alokasi_armada(num_trucks=5, truck_capacity=600, seed=42, db_path=db_path)
    )
    assert feasible["ok"] is True
    assert feasible["data"]["is_feasible"] is True
    assert feasible["data"]["total_penalty"] == 0.0

    infeasible = json.loads(
        handle_optimasi_alokasi_armada(num_trucks=2, truck_capacity=300, seed=42, db_path=db_path)
    )
    assert infeasible["ok"] is False
    assert infeasible["error"]["code"] == "INFEASIBLE_ALLOCATION"
    assert "cek_armada_evakuasi" in infeasible["error"]["suggestion"]
    assert "num_trucks >= 5" not in infeasible["error"]["suggestion"]
    assert "truck_capacity >= 600" not in infeasible["error"]["suggestion"]
    assert infeasible["error"]["details"]["is_feasible"] is False
    assert infeasible["error"]["details"]["total_demand"] == 2000
    assert infeasible["error"]["details"]["total_provided_capacity"] == 600
    assert infeasible["error"]["details"]["num_danger_zones"] == 5

    neg_err = json.loads(handle_optimasi_alokasi_armada(num_trucks=-1, truck_capacity=600, db_path=db_path))
    assert neg_err["ok"] is False
    assert neg_err["error"]["code"] == "VALIDATION_ERROR"


def test_catat_penugasan_and_cek_log_penugasan(tmp_path: Path):
    from src.mcp_server import handle_catat_penugasan_evakuasi, handle_cek_log_penugasan

    db_path = tmp_path / "bpbd.db"
    res = json.loads(
        handle_catat_penugasan_evakuasi(
            danger_point="Ulee_Lheue",
            shelter_id="Escape_Building_Lambung",
            evacuee_count=400,
            truck_ids=["TRK-01"],
            notes="Gelombang evakuasi 1",
            db_path=db_path,
        )
    )
    assert res["ok"] is True
    assert res["data"]["shelter_new_occupancy"] == 650

    logs = json.loads(handle_cek_log_penugasan(limit=5, db_path=db_path))
    assert logs["ok"] is True
    assert logs["data"]["count"] == 1
    assert logs["data"]["logs"][0]["danger_point"] == "Ulee_Lheue"

    bad = json.loads(
        handle_catat_penugasan_evakuasi(
            danger_point="Ulee_Lheue",
            shelter_id="Escape_Building_Lambung",
            evacuee_count=9999,
            truck_ids=["TRK-02"],
            db_path=db_path,
        )
    )
    assert bad["ok"] is False
    assert bad["error"]["code"] == "SHELTER_CAPACITY_EXCEEDED"


def test_cari_dokumen_sop_accepted_ood_and_validation():
    from src.mcp_server import handle_cari_dokumen_sop

    ok = json.loads(
        handle_cari_dokumen_sop(
            query="kriteria tempat evakuasi sementara tsunami",
            doc_type="Pedoman Teknis",
            top_k=3,
            retriever=_StubRetriever(QueryStatus.ACCEPTED),
        )
    )
    assert ok["ok"] is True
    assert ok["data"]["status"] == "accepted"
    assert ok["data"]["results"][0]["source_file"] == "Perencanaan Tempat Evakuasi Sementara Sunami.pdf"
    assert ok["data"]["results"][0]["page_number"] == 14
    assert ok["data"]["results"][0]["section_heading"] == "BAB II KRITERIA LOKASI TES"
    assert "Perencanaan Tempat Evakuasi Sementara Sunami.pdf#14" in ok["data"]["citation_keys"]

    ood = json.loads(
        handle_cari_dokumen_sop(
            query="resep membuat mie aceh kepiting",
            retriever=_StubRetriever(QueryStatus.REJECTED_OOD),
        )
    )
    assert ood["ok"] is True
    assert ood["data"]["status"] == "rejected_out_of_domain"
    assert ood["data"]["results"] == []

    empty = json.loads(handle_cari_dokumen_sop(query="   ", retriever=_StubRetriever()))
    assert empty["ok"] is False
    assert empty["error"]["code"] == "VALIDATION_ERROR"

    bad_type = json.loads(
        handle_cari_dokumen_sop(
            query="kriteria tes",
            doc_type="Tipe Fiktif",
            retriever=_StubRetriever(),
        )
    )
    assert bad_type["ok"] is False
    assert bad_type["error"]["code"] == "VALIDATION_ERROR"


def test_cek_gempa_bmkg_live_online_and_offline_envelope():
    from src.mcp_server import handle_cek_gempa_bmkg_live

    ok_payload = json.loads(
        handle_cek_gempa_bmkg_live(
            fetcher=lambda: {
                "ok": True,
                "source": "bmkg_tews_live",
                "magnitude": 5.2,
                "wilayah": "Aceh Besar",
                "aceh_alert_level": "WASPADA",
                "distance_to_banda_aceh_km": 48.0,
            }
        )
    )
    assert ok_payload["ok"] is True
    assert ok_payload["data"]["aceh_alert_level"] == "WASPADA"

    off_payload = json.loads(
        handle_cek_gempa_bmkg_live(
            fetcher=lambda: {
                "ok": False,
                "source": "bmkg_offline_fallback",
                "error_message": "Timeout BMKG",
            }
        )
    )
    assert off_payload["ok"] is False
    assert off_payload["error"]["code"] == "BMKG_OFFLINE"


def test_hitung_rute_osm_riil_valid_and_validation_bounds(tmp_path: Path):
    from src.mcp_server import handle_hitung_rute_osm_riil

    db_path = tmp_path / "osm_bpbd.db"
    ok_res = json.loads(
        handle_hitung_rute_osm_riil(origin_lat=5.56080, origin_lon=95.28650, db_path=db_path)
    )
    assert ok_res["ok"] is True
    assert ok_res["data"]["distance_km"] > 0.1
    assert "polyline" not in ok_res["data"]
    assert ok_res["data"]["target_shelter"] == "TDMRC_Ulee_Lheue"

    oob_res = json.loads(
        handle_hitung_rute_osm_riil(origin_lat=-6.2000, origin_lon=106.8166, db_path=db_path)
    )
    assert oob_res["ok"] is False
    assert oob_res["error"]["code"] == "VALIDATION_ERROR"

    bad_shelter = json.loads(
        handle_hitung_rute_osm_riil(
            origin_lat=5.56080,
            origin_lon=95.28650,
            target_shelter_id="Shelter_Palsu",
            db_path=db_path,
        )
    )
    assert bad_shelter["ok"] is False
    assert bad_shelter["error"]["code"] == "SHELTER_NOT_FOUND"


def test_real_mcp_stdio_roundtrip(tmp_path: Path):
    from src.mcp_client import MCPToolClient

    async def _run():
        async with MCPToolClient(db_path=tmp_path / "stdio_bpbd.db") as client:
            tools = await client.list_tools()
            names = {t["name"] for t in tools}
            assert names == {
                "cari_dokumen_sop",
                "cek_status_shelter",
                "cek_armada_evakuasi",
                "hitung_rute_evakuasi",
                "optimasi_alokasi_armada",
                "catat_penugasan_evakuasi",
                "cek_log_penugasan",
                "cek_gempa_bmkg_live",
                "hitung_rute_osm_riil",
            }

            shelter_res = await client.call_tool("cek_status_shelter", {})
            assert shelter_res["ok"] is True
            assert len(shelter_res["data"]["shelters"]) == 6

            route_res = await client.call_tool(
                "hitung_rute_evakuasi",
                {"start_node": "Ulee_Lheue"},
            )
            assert route_res["ok"] is True
            assert route_res["data"]["target_shelter"] == "Escape_Building_Lambung"

            dispatch_res = await client.call_tool(
                "catat_penugasan_evakuasi",
                {
                    "danger_point": "Ulee_Lheue",
                    "shelter_id": "Escape_Building_Lambung",
                    "evacuee_count": 300,
                    "truck_ids": ["TRK-01"],
                    "notes": "Uji MCP stdio",
                },
            )
            assert dispatch_res["ok"] is True
            assert dispatch_res["data"]["shelter_new_occupancy"] == 550

    asyncio.run(_run())
