"""Formal Indonesian academic monochrome XML styling helpers for python-docx."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

BLACK_HEX = "000000"
WHITE_HEX = "FFFFFF"
BLACK_RGB = RGBColor(0x00, 0x00, 0x00)
PRINTABLE_WIDTH_CM = 15.0  # A4 21.0 cm - 3.5 cm left - 2.5 cm right


def set_run_font(
    target,
    font_name: str = "Times New Roman",
    size_pt: Optional[float] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
) -> None:
    """Apply consistent font face across ASCII, HAnsi, CS, and EastAsia slots."""
    target.font.name = font_name
    target.font.color.rgb = BLACK_RGB
    if size_pt is not None:
        target.font.size = Pt(size_pt)
    if bold is not None:
        target.bold = bold
    if italic is not None:
        target.italic = italic

    el = getattr(target, "_r", None)
    if el is None:
        el = getattr(target, "_element", None)
    if el is None:
        return
    rPr = el.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), font_name)


def configure_a4_page(doc: Document) -> None:
    """Configure A4 formal campus margins, Times New Roman 12pt 1.5 spacing, and plain PAGE footer."""
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(3.0)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.5)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    set_run_font(normal, "Times New Roman", size_pt=12.0)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    # Clear first-page header/footer and keep clean page-numbered footer on content pages
    ftr_para = section.footer.paragraphs[0]
    ftr_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ftr_para.paragraph_format.space_before = Pt(0)
    ftr_para.paragraph_format.space_after = Pt(0)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r_pg = ftr_para.add_run()
    set_run_font(r_pg, "Times New Roman", size_pt=11.0)
    r_pg._r.extend([fld_begin, instr, fld_sep, fld_end])


def add_chapter_heading(doc: Document, chapter_label: str, title_text: Optional[str] = None) -> None:
    """Add formal centered bold ALL-CAPS Times New Roman 14pt chapter heading."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4 if title_text else 14)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    r1 = p.add_run(chapter_label.upper())
    set_run_font(r1, "Times New Roman", size_pt=14.0, bold=True)

    if title_text:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(14)
        p2.paragraph_format.line_spacing = 1.15
        p2.paragraph_format.keep_with_next = True
        r2 = p2.add_run(title_text.upper())
        set_run_font(r2, "Times New Roman", size_pt=14.0, bold=True)


def add_sub_heading(doc: Document, text: str) -> None:
    """Add formal left-aligned bold Times New Roman 12pt section heading."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", size_pt=12.0, bold=True)


def add_sub_sub_heading(doc: Document, text: str) -> None:
    """Add left-aligned bold Times New Roman 12pt subsection heading."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", size_pt=12.0, bold=True)


def add_body_para(
    doc: Document,
    text: str,
    bold_prefix: str = "",
    italic_prefix: str = "",
    justify: bool = True,
    indent_cm: float = 1.0,
    line_spacing: float = 1.5,
    space_after_pt: float = 6.0,
) -> None:
    """Add formal justified academic paragraph in Times New Roman 12pt black."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(indent_cm)
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.space_after = Pt(space_after_pt)

    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font(rb, "Times New Roman", size_pt=12.0, bold=True)
    if italic_prefix:
        ri = p.add_run(italic_prefix)
        set_run_font(ri, "Times New Roman", size_pt=12.0, bold=True, italic=True)
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", size_pt=12.0)


def add_bullet(doc: Document, bold_prefix: str, text: str, numbered: bool = False) -> None:
    """Add formal justified list item in Times New Roman 12pt black."""
    style = "List Number" if numbered else "List Bullet"
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font(rb, "Times New Roman", size_pt=12.0, bold=True)
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", size_pt=12.0)


def add_table_caption(doc: Document, label: str, title: str) -> None:
    """Place formal table caption ABOVE the table (centered, Times New Roman 10.5pt black)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    rl = p.add_run(f"{label} ")
    set_run_font(rl, "Times New Roman", size_pt=10.5, bold=True)
    rt = p.add_run(title.rstrip("."))
    set_run_font(rt, "Times New Roman", size_pt=10.5)


def add_formal_table(
    doc: Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths_cm: Sequence[float],
    font_size_pt: float = 9.5,
    center_cols: Tuple[int, ...] = (),
) -> None:
    """Add standard formal black-and-white academic Table Grid (white fill, solid black gridlines)."""
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:color="{BLACK_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:color="{BLACK_HEX}"/>'
            f'<w:left w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:right w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:insideV w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f"</w:tblBorders>"
        )
    )

    def _style_cell(cell, width_cm: float, text: str, is_header: bool, col_idx: int) -> None:
        cell.width = Cm(width_cm)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{WHITE_HEX}"/>'))
        if is_header:
            tcPr.append(
                parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    f'<w:bottom w:val="single" w:sz="8" w:color="{BLACK_HEX}"/>'
                    f"</w:tcBorders>"
                )
            )
        tcPr.append(
            parse_xml(
                f'<w:tcMar {nsdecls("w")}>'
                '<w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
                '<w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/>'
                "</w:tcMar>"
            )
        )
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_header or col_idx in center_cols) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        set_run_font(r, "Times New Roman", size_pt=font_size_pt, bold=is_header)

    hdr_row = tbl.rows[0]
    hdr_row._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    hdr_row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    for j, title in enumerate(headers):
        _style_cell(hdr_row.cells[j], col_widths_cm[j], str(title), is_header=True, col_idx=j)

    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, val in enumerate(row_vals):
            _style_cell(row.cells[j], col_widths_cm[j], str(val), is_header=False, col_idx=j)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_borderless_table(
    doc: Document,
    rows: Sequence[Sequence[str]],
    col_widths_cm: Sequence[float],
    font_size_pt: float = 12.0,
    bold_cols: Tuple[int, ...] = (),
) -> None:
    """Add borderless aligned table (used cleanly on cover pages like M2 report)."""
    tbl = doc.add_table(rows=len(rows), cols=len(col_widths_cm))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:bottom w:val="none"/>'
            '<w:left w:val="none"/><w:right w:val="none"/>'
            '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    for i, row_vals in enumerate(rows):
        row = tbl.rows[i]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(
                parse_xml(
                    f'<w:tcMar {nsdecls("w")}>'
                    '<w:top w:w="30" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/>'
                    '<w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/>'
                    "</w:tcMar>"
                )
            )
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.25
            r = p.add_run(str(val))
            set_run_font(r, "Times New Roman", size_pt=font_size_pt, bold=(j in bold_cols))


def add_figure(
    doc: Document,
    image_path: Path,
    label: str,
    caption: str,
    width_cm: float = 14.4,
) -> None:
    """Add centered figure with formal Times New Roman 10.5pt black caption BELOW."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(image_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.line_spacing = 1.15
    p_cap.paragraph_format.space_after = Pt(10)
    rl = p_cap.add_run(f"{label} ")
    set_run_font(rl, "Times New Roman", size_pt=10.5, bold=True)
    rc = p_cap.add_run(caption.rstrip("."))
    set_run_font(rc, "Times New Roman", size_pt=10.5)


def add_mono_block(doc: Document, lines: Iterable[str]) -> None:
    """Add clean monochrome bordered Courier New listing box for terminal/thought trace."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Cm(PRINTABLE_WIDTH_CM)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{WHITE_HEX}"/>'))
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:left w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f'<w:right w:val="single" w:sz="4" w:color="{BLACK_HEX}"/>'
            f"</w:tcBorders>"
        )
    )
    tcPr.append(
        parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            '<w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/>'
            '<w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/>'
            "</w:tcMar>"
        )
    )
    first = True
    for line in lines:
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(line)
        set_run_font(r, "Courier New", size_pt=8.3)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)
