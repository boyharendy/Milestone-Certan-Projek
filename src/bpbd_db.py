"""Operational SQLite database for BPBD Banda Aceh emergency dispatch and shelter status."""

from __future__ import annotations

import difflib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT / "data" / "bpbd_operations.db"

VALID_DANGER_POINTS: Tuple[str, ...] = (
    "Ulee_Lheue",
    "Lampulo",
    "Peunayong",
    "Cut_Mutia",
    "Gampong_Pande",
)
VALID_FLEET_STATUSES: Tuple[str, ...] = ("READY", "DEPLOYED", "MAINTENANCE")

_SEED_SHELTERS: Tuple[Tuple[str, str, int, int, str, float, float], ...] = (
    ("Escape_Building_Lambung", "Gedung Evakuasi Tsunami (TES) Gampong Lambung (JICA)", 1000, 250, "OPEN", 5.55467, 95.29271),
    ("Escape_Building_Alue_Deah", "Gedung Evakuasi Tsunami (TES) Alue Deah Teungoh (JICA)", 1000, 180, "OPEN", 5.56370, 95.30305),
    ("Escape_Building_Deah_Glumpang", "Gedung Evakuasi Tsunami (TES) Deah Glumpang (JICA)", 1000, 150, "OPEN", 5.55942, 95.29344),
    ("TDMRC_Ulee_Lheue", "Gedung TDMRC / Escape Building Ulee Lheue (USK-BRR)", 1200, 200, "OPEN", 5.55388, 95.28573),
    ("Museum_Tsunami", "Museum Tsunami Aceh (Escape Hill)", 3500, 600, "OPEN", 5.54772, 95.31508),
    ("Dataran_Tinggi_Mata_Ie", "Zona Dataran Tinggi Mata Ie (Darul Imarah)", 20000, 1200, "OPEN", 5.51250, 95.30180),
)

_SEED_FLEET: Tuple[Tuple[str, str, int, str], ...] = (
    ("TRK-01", "Truk Evakuasi Hino 500 A", 600, "READY"),
    ("TRK-02", "Truk Evakuasi Hino 500 B", 600, "READY"),
    ("TRK-03", "Bus Evakuasi BPBD 01", 600, "READY"),
    ("TRK-04", "Bus Evakuasi BPBD 02", 600, "READY"),
    ("TRK-05", "Truk Rescue Medan Berat 01", 600, "READY"),
    ("TRK-06", "Truk Rescue Medan Berat 02", 600, "READY"),
    ("TRK-07", "Truk Logistik Siaga", 600, "DEPLOYED"),
    ("TRK-08", "Truk Tanggap Darurat Bengkel", 400, "MAINTENANCE"),
)


class BPBDDatabaseError(Exception):
    """Domain validation or persistence error carrying self-correction hints."""

    def __init__(
        self,
        code: str,
        message: str,
        valid_options: Optional[Sequence[str]] = None,
        suggestion: str = "",
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.valid_options = list(valid_options or [])
        self.suggestion = suggestion


def _closest_match_hint(value: str, candidates: Sequence[str], label: str) -> str:
    matches = difflib.get_close_matches(value, list(candidates), n=2, cutoff=0.45)
    if matches:
        return f"Gunakan {label} terdekat yang valid seperti '{matches[0]}'."
    return f"Pilih {label} dari daftar valid_options."


class BPBDDatabase:
    """Thread-safe SQLite wrapper for shelters, fleet units, road closures, and dispatch logs."""

    def __init__(self, db_path: Optional[Path | str] = None):
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self, reset: bool = False) -> None:
        """Create schema and seed initial data if empty (or wipe and re-seed when reset=True)."""
        with self._connect() as conn:
            if reset:
                conn.executescript(
                    """
                    DROP TABLE IF EXISTS dispatch_logs;
                    DROP TABLE IF EXISTS road_closures;
                    DROP TABLE IF EXISTS fleet_units;
                    DROP TABLE IF EXISTS shelters;
                    """
                )
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS shelters (
                    shelter_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    current_occupancy INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    lat REAL NOT NULL DEFAULT 0.0,
                    lon REAL NOT NULL DEFAULT 0.0
                );
                CREATE TABLE IF NOT EXISTS fleet_units (
                    truck_id TEXT PRIMARY KEY,
                    unit_name TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    status TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS road_closures (
                    origin TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (origin, destination)
                );
                CREATE TABLE IF NOT EXISTS dispatch_logs (
                    dispatch_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    danger_point TEXT NOT NULL,
                    shelter_id TEXT NOT NULL,
                    evacuee_count INTEGER NOT NULL,
                    truck_ids_json TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (shelter_id) REFERENCES shelters(shelter_id)
                );
                """
            )
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(shelters)").fetchall()}
            if "lat" not in cols:
                conn.execute("ALTER TABLE shelters ADD COLUMN lat REAL NOT NULL DEFAULT 0.0")
            if "lon" not in cols:
                conn.execute("ALTER TABLE shelters ADD COLUMN lon REAL NOT NULL DEFAULT 0.0")
            shelter_count = conn.execute("SELECT COUNT(*) FROM shelters").fetchone()[0]
            if shelter_count == 0:
                conn.executemany(
                    "INSERT INTO shelters (shelter_id, name, capacity, current_occupancy, status, lat, lon) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    _SEED_SHELTERS,
                )
            fleet_count = conn.execute("SELECT COUNT(*) FROM fleet_units").fetchone()[0]
            if fleet_count == 0:
                conn.executemany(
                    "INSERT INTO fleet_units (truck_id, unit_name, capacity, status) VALUES (?, ?, ?, ?)",
                    _SEED_FLEET,
                )

    def ensure_initialized(self) -> None:
        self.initialize(reset=False)

    def list_shelters(self, shelter_id: Optional[str] = None) -> List[Dict[str, Any]]:
        self.ensure_initialized()
        with self._connect() as conn:
            if shelter_id is not None:
                rows = conn.execute(
                    "SELECT shelter_id, name, capacity, current_occupancy, status, lat, lon FROM shelters WHERE shelter_id = ?",
                    (shelter_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT shelter_id, name, capacity, current_occupancy, status, lat, lon FROM shelters ORDER BY shelter_id"
                ).fetchall()
        return [
            {
                "shelter_id": r["shelter_id"],
                "name": r["name"],
                "capacity": int(r["capacity"]),
                "current_occupancy": int(r["current_occupancy"]),
                "remaining_capacity": int(r["capacity"]) - int(r["current_occupancy"]),
                "status": r["status"],
                "lat": float(r["lat"]),
                "lon": float(r["lon"]),
            }
            for r in rows
        ]

    def valid_shelter_ids(self) -> List[str]:
        return [s["shelter_id"] for s in self.list_shelters()]

    def list_fleet(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        self.ensure_initialized()
        if status is not None and status not in VALID_FLEET_STATUSES:
            raise BPBDDatabaseError(
                code="INVALID_FLEET_STATUS",
                message=f"Status armada '{status}' tidak dikenali.",
                valid_options=VALID_FLEET_STATUSES,
                suggestion=_closest_match_hint(status, VALID_FLEET_STATUSES, "status armada"),
            )
        with self._connect() as conn:
            if status is not None:
                rows = conn.execute(
                    "SELECT truck_id, unit_name, capacity, status FROM fleet_units WHERE status = ? ORDER BY truck_id",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT truck_id, unit_name, capacity, status FROM fleet_units ORDER BY truck_id"
                ).fetchall()
        return [
            {
                "truck_id": r["truck_id"],
                "unit_name": r["unit_name"],
                "capacity": int(r["capacity"]),
                "status": r["status"],
            }
            for r in rows
        ]

    def create_dispatch(
        self,
        danger_point: str,
        shelter_id: str,
        evacuee_count: int,
        truck_ids: Sequence[str],
        notes: str = "",
    ) -> Dict[str, Any]:
        """Atomically validate and record an evacuation dispatch transaction."""
        self.ensure_initialized()

        if danger_point not in VALID_DANGER_POINTS:
            raise BPBDDatabaseError(
                code="INVALID_DANGER_POINT",
                message=f"Titik bahaya '{danger_point}' tidak terdaftar.",
                valid_options=VALID_DANGER_POINTS,
                suggestion=_closest_match_hint(danger_point, VALID_DANGER_POINTS, "danger_point"),
            )
        if evacuee_count <= 0:
            raise BPBDDatabaseError(
                code="INVALID_EVACUEE_COUNT",
                message="Jumlah pengungsi harus bilangan bulat positif (> 0).",
                suggestion="Masukkan evacuee_count minimal 1 jiwa.",
            )
        cleaned_trucks = [t.strip() for t in truck_ids if t and t.strip()]
        if not cleaned_trucks:
            raise BPBDDatabaseError(
                code="EMPTY_TRUCK_IDS",
                message="Daftar truck_ids tidak boleh kosong.",
                suggestion="Panggil cek_armada_evakuasi(status='READY') lalu pilih minimal satu unit READY.",
            )
        if len(set(cleaned_trucks)) != len(cleaned_trucks):
            raise BPBDDatabaseError(
                code="DUPLICATE_TRUCK_IDS",
                message="Daftar truck_ids mengandung ID truk duplikat.",
                suggestion="Pastikan setiap truck_id pada truck_ids bersifat unik.",
            )

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            all_shelter_rows = conn.execute("SELECT shelter_id FROM shelters ORDER BY shelter_id").fetchall()
            all_shelter_ids = [r["shelter_id"] for r in all_shelter_rows]
            shelter = conn.execute(
                "SELECT shelter_id, name, capacity, current_occupancy, status FROM shelters WHERE shelter_id = ?",
                (shelter_id,),
            ).fetchone()
            if shelter is None:
                raise BPBDDatabaseError(
                    code="SHELTER_NOT_FOUND",
                    message=f"Shelter '{shelter_id}' tidak ditemukan.",
                    valid_options=all_shelter_ids,
                    suggestion=_closest_match_hint(shelter_id, all_shelter_ids, "shelter_id"),
                )
            if shelter["status"] != "OPEN":
                raise BPBDDatabaseError(
                    code="SHELTER_CLOSED",
                    message=f"Shelter '{shelter_id}' berstatus {shelter['status']}.",
                    valid_options=all_shelter_ids,
                    suggestion="Pilih shelter lain yang berstatus OPEN.",
                )

            remaining = int(shelter["capacity"]) - int(shelter["current_occupancy"])
            if evacuee_count > remaining:
                raise BPBDDatabaseError(
                    code="SHELTER_CAPACITY_EXCEEDED",
                    message=f"Sisa kapasitas {shelter_id} hanya {remaining} jiwa, tidak cukup untuk {evacuee_count} jiwa.",
                    valid_options=all_shelter_ids,
                    suggestion=f"Kurangi jumlah pengungsi <= {remaining} atau pilih shelter berkapasitas lebih besar.",
                )

            ready_rows = conn.execute("SELECT truck_id FROM fleet_units WHERE status = 'READY' ORDER BY truck_id").fetchall()
            ready_ids = [r["truck_id"] for r in ready_rows]

            placeholders = ",".join("?" for _ in cleaned_trucks)
            truck_rows = conn.execute(
                f"SELECT truck_id, capacity, status FROM fleet_units WHERE truck_id IN ({placeholders})",
                tuple(cleaned_trucks),
            ).fetchall()
            truck_map = {r["truck_id"]: r for r in truck_rows}
            for tid in cleaned_trucks:
                row = truck_map.get(tid)
                if row is None:
                    raise BPBDDatabaseError(
                        code="TRUCK_NOT_FOUND",
                        message=f"Armada '{tid}' tidak terdaftar.",
                        valid_options=ready_ids,
                        suggestion=_closest_match_hint(tid, ready_ids, "truck_id READY"),
                    )
                if row["status"] != "READY":
                    raise BPBDDatabaseError(
                        code="TRUCK_UNAVAILABLE",
                        message=f"Armada '{tid}' berstatus {row['status']}, bukan READY.",
                        valid_options=ready_ids,
                        suggestion="Pilih armada yang berstatus READY dari cek_armada_evakuasi(status='READY').",
                    )

            total_truck_cap = sum(int(truck_map[tid]["capacity"]) for tid in cleaned_trucks)
            if evacuee_count > total_truck_cap:
                raise BPBDDatabaseError(
                    code="TRUCK_CAPACITY_EXCEEDED",
                    message=f"Total kapasitas armada ({total_truck_cap} jiwa) kurang dari {evacuee_count} pengungsi.",
                    valid_options=ready_ids,
                    suggestion="Tambahkan unit truk READY lainnya agar kapasitas mencukupi.",
                )

            now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
            new_occupancy = int(shelter["current_occupancy"]) + int(evacuee_count)
            conn.execute(
                "UPDATE shelters SET current_occupancy = ? WHERE shelter_id = ?",
                (new_occupancy, shelter_id),
            )
            conn.executemany(
                "UPDATE fleet_units SET status = 'DEPLOYED' WHERE truck_id = ?",
                [(tid,) for tid in cleaned_trucks],
            )
            cur = conn.execute(
                """
                INSERT INTO dispatch_logs (danger_point, shelter_id, evacuee_count, truck_ids_json, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (danger_point, shelter_id, int(evacuee_count), json.dumps(cleaned_trucks), notes.strip(), now_iso),
            )
            dispatch_id = int(cur.lastrowid)

        return {
            "dispatch_id": dispatch_id,
            "danger_point": danger_point,
            "shelter_id": shelter_id,
            "evacuee_count": int(evacuee_count),
            "truck_ids": cleaned_trucks,
            "notes": notes.strip(),
            "created_at": now_iso,
            "shelter_new_occupancy": new_occupancy,
            "shelter_remaining_capacity": int(shelter["capacity"]) - new_occupancy,
        }

    def list_dispatch_logs(self, limit: int = 10) -> List[Dict[str, Any]]:
        self.ensure_initialized()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT dispatch_id, danger_point, shelter_id, evacuee_count, truck_ids_json, notes, created_at
                FROM dispatch_logs
                ORDER BY dispatch_id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [
            {
                "dispatch_id": int(r["dispatch_id"]),
                "danger_point": r["danger_point"],
                "shelter_id": r["shelter_id"],
                "evacuee_count": int(r["evacuee_count"]),
                "truck_ids": json.loads(r["truck_ids_json"]),
                "notes": r["notes"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def set_road_closure(self, origin: str, destination: str, is_closed: bool = True, reason: str = "") -> None:
        self.ensure_initialized()
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            if is_closed:
                conn.execute(
                    """
                    INSERT INTO road_closures (origin, destination, reason, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(origin, destination) DO UPDATE SET
                        reason = excluded.reason,
                        updated_at = excluded.updated_at
                    """,
                    (origin, destination, reason.strip(), now_iso),
                )
            else:
                conn.execute(
                    "DELETE FROM road_closures WHERE origin = ? AND destination = ?",
                    (origin, destination),
                )

    def list_road_closures(self) -> List[Dict[str, Any]]:
        self.ensure_initialized()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT origin, destination, reason, updated_at FROM road_closures ORDER BY origin, destination"
            ).fetchall()
        return [
            {
                "origin": r["origin"],
                "destination": r["destination"],
                "reason": r["reason"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
