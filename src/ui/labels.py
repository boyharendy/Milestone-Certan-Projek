"""Centralized human-readable Indonesian UI display labels (eliminating raw code underscores)."""

from __future__ import annotations

import re
from typing import List, Tuple

TOOL_LABELS: dict[str, str] = {
    "cari_dokumen_sop": "Pencarian Dokumen & SOP",
    "cek_status_shelter": "Pantau Kapasitas Shelter",
    "cek_armada_evakuasi": "Cek Armada Evakuasi",
    "hitung_rute_evakuasi": "Analisis Rute Graf Darurat",
    "hitung_rute_osm_riil": "Navigasi Jalan Raya OSM",
    "optimasi_alokasi_armada": "Optimasi Alokasi Armada",
    "catat_penugasan_evakuasi": "Catat Penugasan Armada",
    "cek_log_penugasan": "Audit Log Penugasan",
    "cek_gempa_bmkg_live": "Monitor Gempa BMKG",
}

SHELTER_LABELS: dict[str, str] = {
    "Escape_Building_Lambung": "TES Gampong Lambung (JICA)",
    "Escape_Building_Alue_Deah": "TES Alue Deah Teungoh (JICA)",
    "Escape_Building_Deah_Glumpang": "TES Deah Glumpang (JICA)",
    "TDMRC_Ulee_Lheue": "Gedung TDMRC Ulee Lheue",
    "Museum_Tsunami": "Museum Tsunami Aceh",
    "Dataran_Tinggi_Mata_Ie": "Dataran Tinggi Mata Ie",
}

DANGER_LABELS: dict[str, str] = {
    "Ulee_Lheue": "Pelabuhan Ulee Lheue",
    "Lampulo": "Pelabuhan Perikanan Lampulo",
    "Peunayong": "Kawasan Pasar Peunayong",
    "Cut_Mutia": "Koridor Jalan Cut Mutia",
    "Gampong_Pande": "Gampong Pande (Kuta Raja)",
}

DOC_TYPE_LABELS: dict[str, str] = {
    "Semua": "Semua Kategori",
    "Regulasi_Hukum": "Regulasi Hukum",
    "SOP_Operasional": "SOP Operasional",
    "Pedoman_Teknis": "Pedoman Teknis",
    "Rencana_Kerja": "Rencana Kerja",
    "Kajian_Akademik": "Kajian Akademik",
    "Dokumen_Umum": "Dokumen Umum",
}

FLEET_STATUS_LABELS: dict[str, str] = {
    "READY": "Siap Tugas",
    "DEPLOYED": "Sedang Bertugas",
    "MAINTENANCE": "Dalam Perawatan",
}

SHELTER_STATUS_LABELS: dict[str, str] = {
    "OPEN": "Tersedia",
    "FULL": "Penuh",
    "CLOSED": "Ditutup",
}

BMKG_ALERT_LABELS: dict[str, str] = {
    "SIAGA_TSUNAMI": "Siaga Tsunami",
    "WASPADA": "Waspada Gempa",
    "AMAN": "Situasi Aman",
    "TIDAK_TERHUBUNG": "Mode Pemantauan Lokal",
    "MEMUAT...": "Menyinkronkan...",
}

DOCUMENT_TITLE_OVERRIDES: dict[str, str] = {
    "a02_buku_2_provinsi_aceh_sops1.pdf": "SOP Penanganan Darurat Tsunami Provinsi Aceh (Buku 2)",
    "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf": "Kajian Aceh Pasca Lima Belas Tahun Tsunami (TDMRC USK)",
    "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf": "Jurnal Tata Ruang Wilayah Pesisir Aceh (Meydinafa et al.)",
    "In_Pres No.1 Tahun 2005.pdf": "Instruksi Presiden No. 1 Tahun 2005 (Darurat & Rekonstruksi Aceh)",
    "Pedoman_Sosialisasi_Penanggulangan_Bencana.pdf": "Pedoman Sosialisasi Penanggulangan Bencana",
    "Perencanaan Tempat Evakuasi Sementara Sunami.pdf": "Pedoman Perencanaan Tempat Evakuasi Sementara Tsunami",
    "Pergub Provinsi Aceh Nomor 54 Tahun 2023.pdf": "Pergub Aceh Nomor 54 Tahun 2023 tentang Penanggulangan Bencana",
    "Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf": "Qanun Aceh Nomor 5 Tahun 2010 tentang Penanggulangan Bencana",
    "perka-15-tahun-2012-tentang-pedoman-pengendalian-operasi-penanggulangan-bencana-pusdalops-pb.pdf": "Perka BNPB No. 15 Tahun 2012 (Pedoman Operasi Pusdalops PB)",
    "perka-2-tahun-2012-tentang-pedoman-umum-pengkajian-resiko-bencana.pdf": "Perka BNPB No. 2 Tahun 2012 (Pengkajian Risiko Bencana)",
}


def humanize_token(raw: str) -> str:
    cleaned = re.sub(r"[_+]+", " ", str(raw or "")).strip()
    return re.sub(r"\s+", " ", cleaned)


def humanize_tool_name(tool_id: str) -> str:
    return TOOL_LABELS.get(tool_id, humanize_token(tool_id).title())


def humanize_shelter_id(shelter_id: str) -> str:
    return SHELTER_LABELS.get(shelter_id, humanize_token(shelter_id))


def humanize_danger_id(danger_id: str) -> str:
    return DANGER_LABELS.get(danger_id, humanize_token(danger_id))


def humanize_doc_type(doc_type: str) -> str:
    return DOC_TYPE_LABELS.get(doc_type, humanize_token(doc_type))


def humanize_fleet_status(status: str) -> str:
    return FLEET_STATUS_LABELS.get(str(status).upper(), humanize_token(status).title())


def humanize_shelter_status(status: str) -> str:
    return SHELTER_STATUS_LABELS.get(str(status).upper(), humanize_token(status).title())


def humanize_bmkg_alert(level: str) -> str:
    return BMKG_ALERT_LABELS.get(str(level).upper(), humanize_token(level).title())


def humanize_truck_label(truck_id: str) -> str:
    match = re.match(r"^Truck_(\d+)$", str(truck_id or "").strip(), re.IGNORECASE)
    if match:
        return f"Armada #{int(match.group(1)) + 1}"
    return humanize_token(truck_id)


def format_document_name(source_file: str) -> str:
    raw = str(source_file or "").strip()
    if raw in DOCUMENT_TITLE_OVERRIDES:
        return DOCUMENT_TITLE_OVERRIDES[raw]
    stem = re.sub(r"\.pdf$", "", raw, flags=re.IGNORECASE)
    return humanize_token(stem)


def format_citation_tag(source_file: str, page_number: int) -> str:
    return f"{format_document_name(source_file)} · Hal. {int(page_number)}"


def danger_dropdown_choices() -> List[Tuple[str, str]]:
    return [(label, cid) for cid, label in DANGER_LABELS.items()]


def shelter_dropdown_choices() -> List[Tuple[str, str]]:
    return [(label, cid) for cid, label in SHELTER_LABELS.items()]


def doc_type_dropdown_choices() -> List[Tuple[str, str]]:
    return [(label, cid) for cid, label in DOC_TYPE_LABELS.items()]


def fleet_status_choices() -> List[Tuple[str, str]]:
    return [(label, cid) for cid, label in FLEET_STATUS_LABELS.items()]


def shelter_status_choices() -> List[Tuple[str, str]]:
    return [(label, cid) for cid, label in SHELTER_STATUS_LABELS.items()]
