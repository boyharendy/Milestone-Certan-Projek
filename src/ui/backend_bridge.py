"""Unified backend facade composed from OperationsService, RoutingAndOptimizationService, and AgentChatService."""

from __future__ import annotations

from pathlib import Path
from typing import Any, AsyncIterator, Dict, Optional, Sequence

from src.ui.chat_service import AgentChatService, ChatStreamFrame
from src.ui.ops_service import OperationsService

__all__ = ["ChatStreamFrame", "DashboardService"]


class DashboardService:
    """Cohesive operational backend facade unifying ReAct+MCP, real OSM routing, GA, RAG, DB, and BMKG."""

    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        api_key: Optional[str] = None,
        retriever: Any = None,
    ):
        self._ops = OperationsService(db_path=db_path, api_key=api_key, retriever=retriever)
        self._chat = AgentChatService(db_path=self._ops.db_path, api_key_fn=self._ops.effective_api_key)

    @property
    def db(self):
        return self._ops.db

    @property
    def _mcp_manager(self):
        return self._chat.mcp_manager

    async def ensure_mcp_ready(self) -> bool:
        return await self._chat.ensure_mcp_ready()

    def get_corpus_count(self) -> int:
        return self._ops.get_corpus_count()

    def get_bmkg_snapshot(self, force_refresh: bool = False) -> Dict[str, Any]:
        return self._ops.get_bmkg_snapshot(force_refresh=force_refresh)

    def get_operational_snapshot(
        self,
        refresh_bmkg: bool = False,
        *,
        skip_bmkg_network: bool = False,
        mcp_connected: Optional[bool] = None,
        section_title: str = "Pusat Komando",
    ) -> Dict[str, Any]:
        is_mcp = self._chat.mcp_manager.connected if mcp_connected is None else bool(mcp_connected)
        return self._ops.get_operational_snapshot(
            refresh_bmkg=refresh_bmkg,
            skip_bmkg_network=skip_bmkg_network,
            mcp_connected=is_mcp,
            section_title=section_title,
        )

    def run_route_comparison(
        self,
        start_node: str,
        blocked_edges: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        return self._ops.routing.run_route_comparison(start_node, blocked_edges)

    def run_real_osm_comparison(
        self,
        *,
        location_query: str = "",
        origin_lat: Optional[float] = None,
        origin_lon: Optional[float] = None,
        congestion_factor: float = 1.2,
    ) -> Dict[str, Any]:
        return self._ops.routing.run_real_osm_comparison(
            location_query=location_query,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            congestion_factor=congestion_factor,
        )

    def run_osm_gps_route(
        self,
        origin_preset: str,
        origin_lat: float,
        origin_lon: float,
        target_shelter_id: str,
        congestion_factor: float,
        block_zone: bool,
        blocked_lat: Optional[float],
        blocked_lon: Optional[float],
        blocked_radius_m: float,
        free_address_query: str = "",
    ) -> Dict[str, Any]:
        return self._ops.routing.run_osm_gps_route(
            origin_preset,
            origin_lat,
            origin_lon,
            target_shelter_id,
            congestion_factor,
            block_zone,
            blocked_lat,
            blocked_lon,
            blocked_radius_m,
            free_address_query=free_address_query,
        )

    def run_ga_optimization(
        self,
        num_trucks: int = 5,
        truck_capacity: int = 600,
        pop_size: int = 50,
        generations: int = 50,
        mutation_rate: float = 0.1,
        seed: int = 42,
        sync_live_db: bool = True,
    ) -> Dict[str, Any]:
        return self._ops.routing.run_ga_optimization(
            num_trucks=num_trucks,
            truck_capacity=truck_capacity,
            pop_size=pop_size,
            generations=generations,
            mutation_rate=mutation_rate,
            seed=seed,
            sync_live_db=sync_live_db,
        )

    def run_rag_search(
        self,
        query: str,
        mode: str = "hybrid",
        doc_type: str = "Semua",
        threshold: float = 0.50,
        alpha: float = 0.70,
        top_k: int = 4,
    ) -> Dict[str, Any]:
        return self._ops.run_rag_search(query, mode, doc_type, threshold, alpha, top_k)

    def submit_manual_dispatch(
        self,
        danger_point: str,
        shelter_id: str,
        evacuee_count: int,
        truck_ids: Sequence[str],
        notes: str = "",
    ) -> Dict[str, Any]:
        return self._ops.submit_manual_dispatch(danger_point, shelter_id, evacuee_count, truck_ids, notes)

    def add_blocked_zone_record(
        self,
        label: str,
        lat: float,
        lon: float,
        radius_m: float = 250.0,
        reason: str = "",
    ) -> Dict[str, Any]:
        return self._ops.add_blocked_zone_record(label, lat, lon, radius_m, reason)

    def remove_blocked_zone_record(self, selection_label: str) -> Dict[str, Any]:
        return self._ops.remove_blocked_zone_record(selection_label)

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
        return self._ops.update_field_condition(
            danger_point=danger_point,
            evacuee_estimate=evacuee_estimate,
            shelter_id=shelter_id,
            shelter_status=shelter_status,
            truck_id=truck_id,
            fleet_status=fleet_status,
        )

    def reset_simulation_db(self, confirmed: bool) -> Dict[str, Any]:
        return self._ops.reset_simulation_db(confirmed)

    async def stream_chat(
        self,
        user_message: str,
        chat_history: Optional[Sequence[Dict[str, Any]]],
        *,
        require_confirmation: bool = True,
        max_steps: int = 8,
        ood_threshold: float = 0.50,
        prior_rag_chunks: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> AsyncIterator[ChatStreamFrame]:
        async for frame in self._chat.stream_chat(
            user_message,
            chat_history,
            require_confirmation=require_confirmation,
            max_steps=max_steps,
            ood_threshold=ood_threshold,
            prior_rag_chunks=prior_rag_chunks,
        ):
            yield frame

    async def resolve_confirmation(
        self,
        pending_confirmation: Optional[Dict[str, Any]],
        approved: bool,
        chat_history: Optional[Sequence[Dict[str, Any]]],
        max_steps: int = 8,
    ) -> AsyncIterator[ChatStreamFrame]:
        async for frame in self._chat.resolve_confirmation(
            pending_confirmation,
            approved,
            chat_history,
            max_steps=max_steps,
        ):
            yield frame
