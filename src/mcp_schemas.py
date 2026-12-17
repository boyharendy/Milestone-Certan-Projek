"""Pydantic v2 input schemas and validation constants for the FastMCP tool server."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.bpbd_db import VALID_FLEET_STATUSES

VALID_DOC_TYPES = (
    "Regulasi_Hukum",
    "SOP_Operasional",
    "Pedoman_Teknis",
    "Rencana_Kerja",
    "Kajian_Akademik",
    "Dokumen_Umum",
)


class _CariDokumenInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(..., min_length=2, max_length=500)
    doc_type: Optional[str] = Field(default=None)
    top_k: int = Field(default=4, ge=1, le=8)
    threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("query")
    @classmethod
    def _strip_query(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("query tidak boleh kosong atau kurang dari 2 karakter.")
        return cleaned

    @field_validator("doc_type")
    @classmethod
    def _normalize_doc_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        normalized = v.strip().replace(" ", "_")
        if normalized not in VALID_DOC_TYPES:
            raise ValueError(f"doc_type '{v}' tidak valid. Pilihan: {', '.join(VALID_DOC_TYPES)}")
        return normalized


class _CekShelterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shelter_id: Optional[str] = Field(default=None)


class _CekArmadaInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Optional[str] = Field(default=None)

    @field_validator("status")
    @classmethod
    def _validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        upper = v.strip().upper()
        if upper not in VALID_FLEET_STATUSES:
            raise ValueError(f"status harus salah satu dari {', '.join(VALID_FLEET_STATUSES)}")
        return upper


class _HitungRuteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_node: str = Field(..., min_length=2, max_length=80)
    blocked_edges: Optional[List[str]] = Field(default=None)


class _HitungRuteOsmInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin_lat: float = Field(..., ge=5.40, le=5.70)
    origin_lon: float = Field(..., ge=95.15, le=95.50)
    target_shelter_id: Optional[str] = Field(default=None)
    blocked_lat: Optional[float] = Field(default=None, ge=5.40, le=5.70)
    blocked_lon: Optional[float] = Field(default=None, ge=95.15, le=95.50)
    blocked_radius_m: float = Field(default=250.0, ge=10.0, le=5000.0)
    congestion_factor: float = Field(default=1.0, ge=1.0, le=5.0)

    @model_validator(mode="after")
    def _validate_blocked_pair(self) -> "_HitungRuteOsmInput":
        if (self.blocked_lat is None) != (self.blocked_lon is None):
            raise ValueError("blocked_lat dan blocked_lon harus diisi berpasangan.")
        return self


class _OptimasiArmadaInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    num_trucks: int = Field(default=5, ge=1, le=20)
    truck_capacity: int = Field(default=600, ge=50, le=5000)
    seed: int = Field(default=42, ge=0, le=100000)


class _CatatPenugasanInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    danger_point: str = Field(..., min_length=2)
    shelter_id: str = Field(..., min_length=2)
    evacuee_count: int = Field(..., ge=1, le=50000)
    truck_ids: List[str] = Field(..., min_length=1, max_length=20)
    notes: str = Field(default="", max_length=300)


class _CekLogInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=10, ge=1, le=50)
