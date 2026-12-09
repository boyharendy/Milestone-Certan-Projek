"""Tests validating formal Indonesian monochrome academic formatting of Grup18-Tugas04.docx."""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import docx

ROOT = Path(__file__).resolve().parent.parent
DOCX_PATH = ROOT / "docs" / "Milestone 4" / "Grup18-Tugas04.docx"


def _is_neutral_or_black(hex_color: str) -> bool:
    """Allow empty, auto, pure black, white, or neutral grayscale (R == G == B)."""
    cleaned = (hex_color or "").strip().lstrip("#").upper()
    if cleaned in ("", "AUTO", "000000", "FFFFFF"):
        return True
    if len(cleaned) != 6:
        return False
    return cleaned[0:2] == cleaned[2:4] == cleaned[4:6]


def test_docx_exists_and_uses_formal_monochrome_palette() -> None:
    assert DOCX_PATH.exists(), f"Missing generated report at {DOCX_PATH}"
    doc = docx.Document(str(DOCX_PATH))

    # Normal style must use Times New Roman and 1.5 formal line spacing
    normal = doc.styles["Normal"]
    assert normal.font.name == "Times New Roman"
    assert normal.paragraph_format.line_spacing == 1.5

    # Inspect raw document.xml, headers, and footers for any colored text, fills, or borders
    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        xml_parts = [
            zf.read(name)
            for name in zf.namelist()
            if name == "word/document.xml"
            or (name.startswith(("word/header", "word/footer")) and name.endswith(".xml"))
        ]
        media = [n for n in zf.namelist() if n.startswith("word/media/")]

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
    # Cover logo + 5 figures = 6 embedded media images
    assert len(media) >= 6


def test_docx_contains_formal_sections_and_clean_tables() -> None:
    doc = docx.Document(str(DOCX_PATH))
    full_text = "\n".join(p.text for p in doc.paragraphs)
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
        "DAFTAR PUSTAKA",
        "Tabel 1.1",
        "Tabel 3.1",
        "Tabel 5.1",
        "Tabel 7.1",
        "Gambar 2.1",
        "Gambar 5.1",
    ):
        assert required in full_text, f"Missing required formal section/caption: {required}"

    cover_text = "\n".join(c.text for r in doc.tables[0].rows for c in r.cells)
    assert "Milestone-Certan-Projek.git" in cover_text

    for forbidden in ("streamlit", "TODO", "localhost"):
        assert forbidden.lower() not in full_text.lower(), f"Forbidden token found: {forbidden}"

    section = doc.sections[0]
    assert round(section.left_margin.cm, 2) >= 3.0
    assert round(section.top_margin.cm, 2) >= 2.5
    assert section.different_first_page_header_footer is True
    assert len(doc.tables) >= 8
