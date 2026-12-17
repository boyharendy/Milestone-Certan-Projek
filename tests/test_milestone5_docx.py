"""TDD tests validating formal monochrome academic formatting of Grup18-Tugas05.docx."""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import docx

ROOT = Path(__file__).resolve().parent.parent
DOCX_PATH = ROOT / "docs" / "Milestone 5" / "Grup18-Tugas05.docx"
PDF_PATH = ROOT / "docs" / "Milestone 5" / "Grup18-Tugas05.pdf"


def _is_neutral_or_black(hex_color: str) -> bool:
    cleaned = (hex_color or "").strip().lstrip("#").upper()
    if cleaned in ("", "AUTO", "000000", "FFFFFF"):
        return True
    if len(cleaned) != 6:
        return False
    return cleaned[0:2] == cleaned[2:4] == cleaned[4:6]


def test_m5_docx_exists_and_uses_formal_monochrome_palette() -> None:
    assert DOCX_PATH.exists(), f"Missing generated report at {DOCX_PATH}"
    doc = docx.Document(str(DOCX_PATH))

    normal = doc.styles["Normal"]
    assert normal.font.name == "Times New Roman"
    assert normal.paragraph_format.line_spacing == 1.5

    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        xml_parts = [
            zf.read(name)
            for name in zf.namelist()
            if name == "word/document.xml"
            or (name.startswith(("word/header", "word/footer")) and name.endswith(".xml"))
        ]

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    non_monochrome_colors = []
    for raw_xml in xml_parts:
        root = ET.fromstring(raw_xml)
        for elem in root.iter():
            for attr in ("color", "fill"):
                val = elem.attrib.get(f"{{{ns['w']}}}{attr}") or elem.attrib.get(attr)
                if val and not _is_neutral_or_black(val):
                    non_monochrome_colors.append((elem.tag.split("}")[-1], attr, val))

    assert not non_monochrome_colors, f"Found non-monochrome AI colors: {non_monochrome_colors[:10]}"


def test_m5_docx_contains_formal_sections_and_rubric_evidence() -> None:
    doc = docx.Document(str(DOCX_PATH))
    full_text = "\n".join(p.text for p in doc.paragraphs)
    # Code listings (launch commands) and tables are laid out in table cells.
    full_text += "\n" + "\n".join(c.text for t in doc.tables for row in t.rows for c in row.cells)
    for required in (
        "INSTITUT TEKNOLOGI DEL",
        "ABSTRAK",
        "BAB I",
        "BAB II",
        "BAB III",
        "BAB IV",
        "BAB V",
        "BAB VI",
        "BAB VII",
        "DAFTAR ISI",
        "DAFTAR GAMBAR",
        "DAFTAR TABEL",
        "DAFTAR PUSTAKA",
        "Desain Interaksi Human-AI & UX",
        "Kelengkapan Fitur Cerdas & Transparansi",
        "Stabilitas Integrasi Sistem Ujung-ke-Ujung",
        "uv run python app.py",
        "Gradio",
        "Human-in-the-Loop",
        "streaming",
        "python app.py",
    ):
        assert required in full_text, f"Missing required Milestone 5 token: {required}"

    for forbidden in ("streamlit", "TODO"):
        assert forbidden.lower() not in full_text.lower(), f"Forbidden token found: {forbidden}"

    section = doc.sections[0]
    assert round(section.left_margin.cm, 2) >= 3.0
    assert round(section.top_margin.cm, 2) >= 2.5
    assert section.different_first_page_header_footer is True
    assert len(doc.tables) >= 4
    # Screenshots of the real dashboard back every rubric chapter.
    assert len(doc.inline_shapes) >= 15
    for i in range(1, 9):
        assert f"Gambar 4.{i}" in full_text

    import pypdf

    assert PDF_PATH.exists(), f"Missing official PDF deliverable at {PDF_PATH}"
    reader = pypdf.PdfReader(str(PDF_PATH))
    assert len(reader.pages) >= 20
    first_page_txt = (reader.pages[0].extract_text() or "").upper()
    assert "INSTITUT TEKNOLOGI DEL" in first_page_txt
    assert "TUGAS 5" in first_page_txt and "KELOMPOK 18" in first_page_txt
    # Word filled in the table of contents and the lists of figures and tables.
    front = " ".join((reader.pages[i].extract_text() or "") for i in range(1, 7))
    assert "BAB I PENDAHULUAN" in front and "Gambar 3.1" in front and "Tabel 1.1" in front
    assert "No table of" not in front
