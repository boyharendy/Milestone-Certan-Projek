"""Unit tests for the operational BPBD Banda Aceh SQLite database (Milestone 4)."""

from pathlib import Path

import pytest

from src.bpbd_db import (
    BPBDDatabase,
    BPBDDatabaseError,
    VALID_DANGER_POINTS,
)


def test_initialize_seeds_six_real_shelters_and_eight_fleet_units(tmp_path: Path):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)

    shelters = db.list_shelters()
    assert len(shelters) == 6
    by_id = {s["shelter_id"]: s for s in shelters}

    assert by_id["Escape_Building_Lambung"]["capacity"] == 1000
    assert by_id["Escape_Building_Lambung"]["current_occupancy"] == 250
    assert by_id["Escape_Building_Lambung"]["remaining_capacity"] == 750
    assert by_id["Escape_Building_Lambung"]["status"] == "OPEN"
    assert by_id["Escape_Building_Lambung"]["lat"] == pytest.approx(5.55467, abs=1e-4)
    assert by_id["Escape_Building_Lambung"]["lon"] == pytest.approx(95.29271, abs=1e-4)

    assert by_id["Escape_Building_Alue_Deah"]["capacity"] == 1000
    assert by_id["Escape_Building_Alue_Deah"]["current_occupancy"] == 180
    assert by_id["Escape_Building_Deah_Glumpang"]["capacity"] == 1000
    assert by_id["Escape_Building_Deah_Glumpang"]["current_occupancy"] == 150
    assert by_id["TDMRC_Ulee_Lheue"]["capacity"] == 1200
    assert by_id["TDMRC_Ulee_Lheue"]["current_occupancy"] == 200
    assert by_id["Museum_Tsunami"]["capacity"] == 3500
    assert by_id["Museum_Tsunami"]["current_occupancy"] == 600
    assert by_id["Dataran_Tinggi_Mata_Ie"]["capacity"] == 20000
    assert by_id["Dataran_Tinggi_Mata_Ie"]["current_occupancy"] == 1200

    fleet = db.list_fleet()
    assert len(fleet) == 8
    ready = db.list_fleet(status="READY")
    assert len(ready) == 6
    assert sum(u["capacity"] for u in ready) == 3600
    deployed = db.list_fleet(status="DEPLOYED")
    assert [u["truck_id"] for u in deployed] == ["TRK-07"]
    maintenance = db.list_fleet(status="MAINTENANCE")
    assert [u["truck_id"] for u in maintenance] == ["TRK-08"]


def test_initialize_is_idempotent_without_reset(tmp_path: Path):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)
    db.create_dispatch(
        danger_point="Ulee_Lheue",
        shelter_id="Escape_Building_Lambung",
        evacuee_count=200,
        truck_ids=["TRK-01"],
        notes="Batch awal",
    )

    # Re-calling initialize() without reset must preserve existing state
    db.initialize(reset=False)
    lambung = db.list_shelters("Escape_Building_Lambung")[0]
    assert lambung["current_occupancy"] == 450


def test_list_shelters_returns_empty_for_unknown_id(tmp_path: Path):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)

    assert db.list_shelters("Shelter_Fiktif") == []


def test_create_dispatch_atomically_updates_shelter_fleet_and_logs(tmp_path: Path):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)

    receipt = db.create_dispatch(
        danger_point="Ulee_Lheue",
        shelter_id="Escape_Building_Lambung",
        evacuee_count=400,
        truck_ids=["TRK-01"],
        notes="Gelombang pertama Ulee Lheue",
    )

    assert receipt["dispatch_id"] >= 1
    assert receipt["danger_point"] == "Ulee_Lheue"
    assert receipt["shelter_id"] == "Escape_Building_Lambung"
    assert receipt["evacuee_count"] == 400
    assert receipt["truck_ids"] == ["TRK-01"]
    assert receipt["shelter_remaining_capacity"] == 350

    lambung = db.list_shelters("Escape_Building_Lambung")[0]
    assert lambung["current_occupancy"] == 650
    assert lambung["remaining_capacity"] == 350

    ready_ids = {u["truck_id"] for u in db.list_fleet(status="READY")}
    assert "TRK-01" not in ready_ids
    deployed_ids = {u["truck_id"] for u in db.list_fleet(status="DEPLOYED")}
    assert "TRK-01" in deployed_ids

    logs = db.list_dispatch_logs(limit=5)
    assert len(logs) == 1
    assert logs[0]["notes"] == "Gelombang pertama Ulee Lheue"
    assert logs[0]["truck_ids"] == ["TRK-01"]


@pytest.mark.parametrize(
    ("kwargs", "expected_code", "expected_hint"),
    [
        (
            {
                "danger_point": "Ulee Leu",
                "shelter_id": "Escape_Building_Lambung",
                "evacuee_count": 200,
                "truck_ids": ["TRK-01"],
            },
            "INVALID_DANGER_POINT",
            "Ulee_Lheue",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Museum Tsunam",
                "evacuee_count": 200,
                "truck_ids": ["TRK-01"],
            },
            "SHELTER_NOT_FOUND",
            "Museum_Tsunami",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Escape_Building_Lambung",
                "evacuee_count": 0,
                "truck_ids": ["TRK-01"],
            },
            "INVALID_EVACUEE_COUNT",
            "positif",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Escape_Building_Alue_Deah",
                "evacuee_count": 900,
                "truck_ids": ["TRK-01", "TRK-02"],
            },
            "SHELTER_CAPACITY_EXCEEDED",
            "820",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Museum_Tsunami",
                "evacuee_count": 400,
                "truck_ids": ["TRK-07"],
            },
            "TRUCK_UNAVAILABLE",
            "READY",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Museum_Tsunami",
                "evacuee_count": 400,
                "truck_ids": ["TRK-01", "TRK-01"],
            },
            "DUPLICATE_TRUCK_IDS",
            "unik",
        ),
        (
            {
                "danger_point": "Ulee_Lheue",
                "shelter_id": "Museum_Tsunami",
                "evacuee_count": 700,
                "truck_ids": ["TRK-01"],
            },
            "TRUCK_CAPACITY_EXCEEDED",
            "600",
        ),
    ],
)
def test_create_dispatch_validation_errors_do_not_mutate_db(
    tmp_path: Path, kwargs: dict, expected_code: str, expected_hint: str
):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)

    with pytest.raises(BPBDDatabaseError) as exc_info:
        db.create_dispatch(**kwargs)

    err = exc_info.value
    assert err.code == expected_code
    assert expected_hint in err.suggestion or expected_hint in err.message
    # DB must remain untouched
    assert db.list_dispatch_logs() == []
    assert len(db.list_fleet(status="READY")) == 6


def test_road_closures_roundtrip(tmp_path: Path):
    db = BPBDDatabase(tmp_path / "bpbd.db")
    db.initialize(reset=True)

    assert db.list_road_closures() == []
    db.set_road_closure("Ulee_Lheue", "Lambung_Junction", is_closed=True, reason="Retak gempa")
    closures = db.list_road_closures()
    assert len(closures) == 1
    assert closures[0]["origin"] == "Ulee_Lheue"
    assert closures[0]["destination"] == "Lambung_Junction"
    assert closures[0]["reason"] == "Retak gempa"

    db.set_road_closure("Ulee_Lheue", "Lambung_Junction", is_closed=False)
    assert db.list_road_closures() == []
    assert set(VALID_DANGER_POINTS) == {"Ulee_Lheue", "Lampulo", "Peunayong", "Cut_Mutia", "Gampong_Pande"}
