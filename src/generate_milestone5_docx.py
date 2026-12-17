"""Generate the formal Indonesian Milestone 5 report (docs/Milestone 5/Grup18-Tugas05.docx + .pdf).

The report follows the Tugas 5 rubric: one chapter per rubric component (UX 30%, intelligent features &
transparency 40%, end-to-end stability 30%), with screenshots of the running dashboard as evidence and a
step-by-step local launch guide. Screenshots live in docs/Milestone 5/gambar/ and are taken from the real
application (no mockups).
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from src.docx_helpers import (
    BLACK_RGB,
    add_body_para,
    add_borderless_table,
    add_formal_table,
    add_mono_block,
    configure_a4_page,
    set_run_font,
)

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "src" / "assets" / "logo_itdel.png"
FIG_DIR = ROOT / "docs" / "Milestone 5" / "gambar"
DEFAULT_DOCX_PATH = ROOT / "docs" / "Milestone 5" / "Grup18-Tugas05.docx"
DEFAULT_PDF_PATH = ROOT / "docs" / "Milestone 5" / "Grup18-Tugas05.pdf"
GITHUB_URL = "https://github.com/boyharendy/Milestone-Certan-Projek.git"
# Isi dengan tautan YouTube (unlisted) / Google Drive setelah video demo diunggah.
VIDEO_DEMO_URL = ""

FONT = "Times New Roman"
STYLE_CHAPTER = "Judul Bab"
STYLE_FRONT = "Judul Depan"
STYLE_SECTION = "Subjudul"
STYLE_SUBSECTION = "Subjudul 2"
STYLE_FIG = "Keterangan Gambar"
STYLE_TAB = "Keterangan Tabel"


# ---------------------------------------------------------------------------
# Styles and small layout helpers
# ---------------------------------------------------------------------------
def _outline(style, level: int) -> None:
    pPr = style.element.get_or_add_pPr()
    el = OxmlElement("w:outlineLvl")
    el.set(qn("w:val"), str(level))
    pPr.append(el)


def _add_styles(doc: Document) -> None:
    """Named paragraph styles so Word can build the table of contents and lists of figures/tables."""

    def make(name, size, bold, align, before, after, spacing=1.15, outline=None, page_break=False, keep=True):
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
        st.quick_style = True
        st.font.name = FONT
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.color.rgb = BLACK_RGB
        pf = st.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = spacing
        pf.keep_with_next = keep
        pf.page_break_before = page_break
        pf.first_line_indent = Cm(0)
        if outline is not None:
            _outline(st, outline)
        rpr = st.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.insert(0, fonts)
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            fonts.set(qn(f"w:{attr}"), FONT)
        return st

    center, left = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    make(STYLE_CHAPTER, 14, True, center, 0, 18, outline=0, page_break=True)
    make(STYLE_FRONT, 14, True, center, 0, 18, page_break=True)
    make(STYLE_SECTION, 12, True, left, 12, 4, spacing=1.5, outline=1)
    make(STYLE_SUBSECTION, 12, True, left, 8, 3, spacing=1.5, outline=2)
    make(STYLE_FIG, 10.5, False, center, 2, 12, keep=False)
    make(STYLE_TAB, 10.5, False, center, 8, 4)

    # Table of contents entries: Times New Roman, black, right tab with dot leader.
    for level, indent in ((1, 0.0), (2, 0.6), (3, 1.2)):
        try:
            toc = doc.styles[f"TOC {level}"]
        except KeyError:
            toc = doc.styles.add_style(f"TOC {level}", WD_STYLE_TYPE.PARAGRAPH)
        toc.base_style = doc.styles["Normal"]
        toc.font.name = FONT
        toc.font.size = Pt(12)
        toc.font.color.rgb = BLACK_RGB
        toc.paragraph_format.left_indent = Cm(indent)
        toc.paragraph_format.space_after = Pt(2)
        toc.paragraph_format.line_spacing = 1.25


def _chapter(doc: Document, label: str, title: str) -> None:
    p = doc.add_paragraph(style=STYLE_CHAPTER)
    r = p.add_run(label.upper())
    set_run_font(r, FONT, size_pt=14, bold=True)
    r.add_break(WD_BREAK.LINE)
    r2 = p.add_run(title.upper())
    set_run_font(r2, FONT, size_pt=14, bold=True)


def _front_heading(doc: Document, title: str, in_toc: bool = True) -> None:
    p = doc.add_paragraph(style=STYLE_CHAPTER if in_toc else STYLE_FRONT)
    r = p.add_run(title.upper())
    set_run_font(r, FONT, size_pt=14, bold=True)


def _section(doc: Document, text: str) -> None:
    r = doc.add_paragraph(style=STYLE_SECTION).add_run(text)
    set_run_font(r, FONT, size_pt=12, bold=True)


def _subsection(doc: Document, text: str) -> None:
    r = doc.add_paragraph(style=STYLE_SUBSECTION).add_run(text)
    set_run_font(r, FONT, size_pt=12, bold=True)


def _para(doc: Document, text: str, **kw) -> None:
    add_body_para(doc, text, **kw)


def _items(doc: Document, items: Sequence[tuple[str, str]], numbered: bool = True) -> None:
    """List with its own numbering (restarts every list) and a hanging indent."""
    for i, (head, text) in enumerate(items, start=1):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(0.75)
        pf.first_line_indent = Cm(-0.75)
        pf.line_spacing = 1.5
        pf.space_after = Pt(3)
        pf.tab_stops.add_tab_stop(Cm(0.75))
        mark = p.add_run(f"{i}.\t" if numbered else "•\t")
        set_run_font(mark, FONT, size_pt=12)
        if head:
            rb = p.add_run(head)
            set_run_font(rb, FONT, size_pt=12, bold=True)
        rt = p.add_run(text)
        set_run_font(rt, FONT, size_pt=12)


def _table_caption(doc: Document, label: str, title: str) -> None:
    p = doc.add_paragraph(style=STYLE_TAB)
    rl = p.add_run(f"{label} ")
    set_run_font(rl, FONT, size_pt=10.5, bold=True)
    rt = p.add_run(title)
    set_run_font(rt, FONT, size_pt=10.5)


def _table(doc, label, title, headers, rows, widths, size=9.5, center_cols=()):
    _table_caption(doc, label, title)
    add_formal_table(doc, headers, rows, widths, font_size_pt=size, center_cols=center_cols)


def _figure(doc: Document, filename: str, label: str, caption: str, width_cm: float = 15.0) -> None:
    path = FIG_DIR / filename
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.0
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    # Thin neutral frame so dark screenshots sit cleanly on the white page.
    for spPr in run._r.iter(qn("pic:spPr")):
        spPr.append(parse_xml(
            '<a:ln xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="6350">'
            '<a:solidFill><a:srgbClr val="7F7F7F"/></a:solidFill></a:ln>'
        ))
    cap = doc.add_paragraph(style=STYLE_FIG)
    rl = cap.add_run(f"{label} ")
    set_run_font(rl, FONT, size_pt=10.5, bold=True)
    rc = cap.add_run(caption)
    set_run_font(rc, FONT, size_pt=10.5)


def _field(paragraph, instruction: str, placeholder: str) -> None:
    """Insert a Word field (TOC etc.); Word fills it in when the PDF is exported."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run._r.extend([begin, instr, sep])
    ph = paragraph.add_run(placeholder)
    set_run_font(ph, FONT, size_pt=12, italic=True)
    end_run = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run._r.append(end)


def _page_numbers(section, fmt: str, start: int | None = None) -> None:
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))
    sectPr.append(pg)


def _centered(doc, text, size=12.0, bold=False, italic=False, before=0.0, after=4.0, spacing=1.25):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = spacing
    r = p.add_run(text)
    set_run_font(r, FONT, size_pt=size, bold=bold, italic=italic)


# ---------------------------------------------------------------------------
# Cover and front matter
# ---------------------------------------------------------------------------
def _cover(doc: Document) -> None:
    _centered(
        doc,
        "PURWARUPA ANTARMUKA WEB INTERAKTIF\n"
        "BERBASIS GRADIO DAN INTEGRASI SISTEM AGEN\n"
        "CERDAS KEBENCANAAN BPBD KOTA BANDA ACEH",
        size=14, bold=True, before=8, after=14, spacing=1.35,
    )
    _centered(doc, "LAPORAN TUGAS 5 — MILESTONE 5 (W13)", bold=True)
    _centered(doc, "Diajukan untuk Memenuhi Tugas Mata Kuliah 10S3001 – Kecerdasan Buatan (+P)", italic=True, after=24)
    if LOGO_PATH.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(22)
        p.add_run().add_picture(str(LOGO_PATH), width=Cm(4.2))
    _centered(doc, "Disusun oleh:")
    _centered(doc, "Kelompok 18", bold=True, after=10)
    add_borderless_table(
        doc,
        [
            ("12S24010", ":", "Artha Liebe Siregar"),
            ("12S24016", ":", "Boy Harendy Simamora"),
            ("12S24044", ":", "Dianita Lorensia Br Ginting"),
            ("Repositori", ":", GITHUB_URL),
            ("Video Demo", ":", VIDEO_DEMO_URL or "................................................................"),
        ],
        [2.8, 0.5, 11.2],
        font_size_pt=12.0,
        bold_cols=(0,),
    )
    _centered(doc, "Dosen Pengampu: Samuel Indra Gunawan Situmeang, S.T.I., M.Sc.", before=16, after=28)
    _centered(
        doc,
        "PROGRAM STUDI SARJANA SISTEM INFORMASI\nFAKULTAS INFORMATIKA DAN TEKNIK ELEKTRO\n"
        "INSTITUT TEKNOLOGI DEL\n2026/2027",
        bold=True, spacing=1.35,
    )


def _front_matter(doc: Document, total_tests: int) -> None:
    _front_heading(doc, "ABSTRAK")
    _para(
        doc,
        "Milestone 5 menuntaskan purwarupa perangkat lunak utuh sistem pendukung keputusan evakuasi tsunami "
        "BPBD Kota Banda Aceh. Seluruh pipeline kecerdasan buatan dari Milestone 1 sampai Milestone 4, yaitu "
        "pencarian rute UCS dan A* pada graf jalan OpenStreetMap, optimasi alokasi armada dengan Genetic "
        "Algorithm, basis pengetahuan hybrid ChromaDB + BM25, serta agen ReAct berbasis Gemini yang memanggil "
        "sembilan alat Model Context Protocol (FastMCP), dikemas ke dalam dashboard web interaktif Gradio 6 "
        "(gr.Blocks dan gr.Chatbot) yang diluncurkan melalui perintah python app.py.",
    )
    _para(
        doc,
        "Antarmuka dirancang dengan tema gelap Liquid Glass yang ringkas: beranda hanya berisi orb animasi, satu "
        "pertanyaan pembuka, kotak pesan, dan tiga pintasan. Transparansi ditampilkan melalui streaming token "
        "jawaban, kutipan dokumen yang dapat diperiksa, accordion jejak penalaran ReAct berbasis <details>, dan "
        "status langsung sembilan alat MCP. Operator memegang kendali melalui tombol Hentikan, gerbang "
        "persetujuan Human-in-the-Loop sebelum penulisan ke basis data SQLite, serta pengaturan batas langkah dan "
        "ambang domain. Stabilitas dijaga oleh sesi FastMCP persisten, pemanasan indeks di latar belakang, dan "
        f"penanganan galat terstruktur. Seluruh {total_tests} kasus uji otomatis lulus, "
        "dan antarmuka diverifikasi langsung "
        "di peramban pada lima ukuran layar dari 1920×1080 sampai 390×844.",
    )
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    rb = p.add_run("Kata kunci: ")
    set_run_font(rb, FONT, size_pt=12, bold=True)
    rt = p.add_run("Gradio, agen ReAct, Model Context Protocol, RAG, Human-in-the-Loop, evakuasi tsunami.")
    set_run_font(rt, FONT, size_pt=12, italic=True)

    _front_heading(doc, "DAFTAR ISI", in_toc=False)
    _field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "Daftar isi diperbarui saat ekspor PDF.")
    _front_heading(doc, "DAFTAR GAMBAR", in_toc=False)
    _field(doc.add_paragraph(), f'TOC \\h \\z \\t "{STYLE_FIG},1"', "Daftar gambar diperbarui saat ekspor PDF.")
    _front_heading(doc, "DAFTAR TABEL", in_toc=False)
    _field(doc.add_paragraph(), f'TOC \\h \\z \\t "{STYLE_TAB},1"', "Daftar tabel diperbarui saat ekspor PDF.")


# ---------------------------------------------------------------------------
# Chapters
# ---------------------------------------------------------------------------
def _bab1(doc: Document) -> None:
    _chapter(doc, "BAB I", "PENDAHULUAN")
    _section(doc, "1.1 Latar Belakang")
    _para(
        doc,
        "Kemampuan kecerdasan buatan yang telah dibangun pada milestone sebelumnya hanya bermanfaat bagi petugas "
        "Pusdalops PB BPBD Kota Banda Aceh apabila dapat dipakai dengan mudah pada saat tanggap darurat. Dalam "
        "situasi peringatan tsunami, operator perlu jawaban yang cepat, bukti sumber yang dapat diperiksa, dan "
        "kendali penuh sebelum sistem mencatat keputusan penugasan armada. Antarmuka yang membingungkan, lambat, "
        "atau tidak transparan akan membuat sistem tidak dipercaya, secanggih apa pun model di belakangnya.",
    )
    _para(
        doc,
        "Milestone 5 karena itu berfokus pada pengemasan seluruh subsistem ke dalam satu dashboard web yang "
        "elegan, responsif, dan siap didemonstrasikan secara langsung, dengan prinsip Human-in-the-Loop sebagai "
        "pusat interaksi.",
    )
    _section(doc, "1.2 Tujuan")
    _items(doc, [
        ("Integrasi ujung-ke-ujung: ", "menyatukan rute UCS/A*, rute jalan raya OSM, optimasi armada GA, "
         "basis pengetahuan hybrid, telemetri BMKG, basis data SQLite, dan agen ReAct FastMCP dalam satu "
         "aplikasi Gradio."),
        ("Transparansi penalaran: ", "menampilkan streaming jawaban, kutipan dokumen terverifikasi, jejak "
         "Thought–Action–Observation, dan status setiap alat MCP."),
        ("Kendali operator: ", "menyediakan dialog multi-turn, tombol Hentikan, dan gerbang persetujuan "
         "sebelum penulisan transaksi ke basis data."),
        ("Kesiapan demo: ", "memastikan aplikasi stabil, cepat, dan mudah dijalankan secara lokal."),
    ])
    _section(doc, "1.3 Luaran Tugas")
    _para(doc, "Tabel 1.1 memetakan luaran yang diminta pada Tugas 5 ke artefak yang dihasilkan kelompok.",
          space_after_pt=2)
    _table(
        doc, "Tabel 1.1", "Luaran Tugas 5 dan Artefak yang Dihasilkan",
        ["No", "Luaran yang Diminta", "Artefak pada Repositori"],
        [
            ("1", "Aplikasi web Gradio (app.py) yang dapat diluncurkan lokal", "app.py dan paket src/ui/; dijalankan dengan python app.py (Bab VI)."),
            ("2", "Fitur transparansi lengkap", "Streaming jawaban, panel referensi dokumen, accordion Jejak ReAct, dan status 9 alat MCP pada Inspektor AI (Bab IV)."),
            ("3", "Manajemen sesi multi-turn", "Riwayat percakapan dan kutipan terverifikasi dibawa ke giliran berikutnya (Subbab 4.5)."),
            ("4", "Video demo maksimal 3 menit", "Skenario demo pada Subbab 6.6; tautan video tercantum di halaman sampul."),
            ("5", "Laporan PDF dan petunjuk peluncuran di GitHub", "Grup18-Tugas05.pdf dan bagian cara menjalankan pada README.md."),
        ],
        [1.0, 5.2, 8.8], center_cols=(0,),
    )


def _bab2(doc: Document) -> None:
    _chapter(doc, "BAB II", "ARSITEKTUR SISTEM DAN INTEGRASI")
    _section(doc, "2.1 Gambaran Arsitektur")
    _para(
        doc,
        "Aplikasi tersusun atas empat lapisan. Lapisan antarmuka (Gradio) hanya mengurus tampilan dan peristiwa "
        "pengguna; lapisan layanan menjembatani antarmuka ke backend; lapisan agen menjalankan siklus ReAct "
        "dengan Gemini; dan lapisan alat serta data menyediakan kemampuan nyata melalui server FastMCP. Alur "
        "datanya diringkas pada diagram berikut.",
        space_after_pt=2,
    )
    add_mono_block(doc, [
        "Operator (peramban)",
        "   |  klik, ketik, setujui/tolak",
        "   v",
        "app.py  -- Gradio 6: gr.Blocks, gr.Chatbot, Inspektor AI, halaman Peta/Pengetahuan/Operasional",
        "   |  generator streaming (ChatStreamFrame)",
        "   v",
        "src/ui/chat_service.py + ops_service.py  -- PersistentMCPManager, memori multi-turn, HITL",
        "   |",
        "   v",
        "src/react_loop.py  -- agen ReAct (Gemini gemini-3.5-flash-lite) + verifikasi grounding",
        "   |  panggilan alat via stdio",
        "   v",
        "src/mcp_server.py  -- FastMCP 'bpbd-banda-aceh-mcp' (9 alat)",
        "   |",
        "   +--> SQLite bpbd_operations.db   (shelter, armada, blokade, log penugasan)",
        "   +--> ChromaDB + BM25             (korpus regulasi & SOP kebencanaan)",
        "   +--> Graf OSM Banda Aceh         (UCS / A*, 25.497 simpul) + Genetic Algorithm",
        "   +--> BMKG TEWS                   (gempa terkini)",
    ])
    _section(doc, "2.2 Struktur Modul")
    _table(
        doc, "Tabel 2.1", "Modul Utama Dashboard Milestone 5",
        ["Berkas", "Tanggung Jawab"],
        [
            ("app.py", "Titik masuk python app.py: merakit gr.Blocks (rel navigasi, header, empat halaman), dialog, panel HITL, serta pengikatan event streaming dan pembatalan (cancels)."),
            ("src/ui/chat_service.py", "PersistentMCPManager (satu sesi FastMCP stdio per event loop), pemancar ChatStreamFrame, riwayat multi-turn, dan lanjutan setelah persetujuan operator."),
            ("src/ui/ops_service.py, route_ops.py", "Fasade operasional: kapasitas shelter, armada, blokade, UCS vs A* pada graf OSM, GA, pencarian hybrid, feed BMKG, dan SQLite."),
            ("src/ui/tabs.py, ops_tab.py", "Halaman Peta & Rute, Basis Pengetahuan, serta Operasional & Log."),
            ("src/ui/cards.py, components.py", "Renderer HTML aman XSS (html.escape): header, beranda, kartu <details> jejak penalaran, panel sitasi, dan daftar status alat MCP."),
            ("src/ui/theme.py, glass.py, liquid.py", "Tema Gradio, lapisan kaca, dan lapisan Liquid Glass: latar animasi, orb WebGL, kotak pesan, kapsul, indikator navigasi, transisi, dan mode responsif."),
            ("src/ui/real_map.py", "Peta Leaflet multi-layer dalam iframe srcdoc dengan cadangan SVG offline."),
            ("src/react_loop.py, react_types.py", "Ekstensi agen ReAct: riwayat multi-turn, event on_event per langkah, dekoder JSON parsial untuk streaming, dan jeda awaiting_confirmation."),
            ("src/mcp_server.py", "Server FastMCP dengan sembilan alat (Tabel 2.2)."),
        ],
        [4.6, 10.4], size=9.5,
    )
    _section(doc, "2.3 Alat Model Context Protocol")
    _table(
        doc, "Tabel 2.2", "Sembilan Alat FastMCP yang Dapat Dipanggil Agen",
        ["Alat (MCP)", "Label di Antarmuka", "Fungsi", "Akses"],
        [
            ("cari_dokumen_sop", "Pencarian Dokumen & SOP", "Pencarian hybrid regulasi dan SOP dengan ambang luar domain", "Baca"),
            ("cek_status_shelter", "Pantau Kapasitas Shelter", "Sisa kapasitas dan status shelter", "Baca"),
            ("cek_armada_evakuasi", "Cek Armada Evakuasi", "Status armada (siap, bertugas, perawatan)", "Baca"),
            ("hitung_rute_evakuasi", "Analisis Rute Graf Darurat", "Rute UCS/A* pada graf evakuasi dengan ruas terblokir", "Baca"),
            ("hitung_rute_osm_riil", "Navigasi Jalan Raya OSM", "Rute jalan raya nyata pada graf OSM Banda Aceh", "Baca"),
            ("optimasi_alokasi_armada", "Optimasi Alokasi Armada", "Genetic Algorithm untuk penugasan armada ke zona", "Baca"),
            ("catat_penugasan_evakuasi", "Catat Penugasan Armada", "Menulis penugasan ke SQLite", "Tulis (HITL)"),
            ("cek_log_penugasan", "Audit Log Penugasan", "Riwayat penugasan terbaru", "Baca"),
            ("cek_gempa_bmkg_live", "Monitor Gempa BMKG", "Gempa terkini dari BMKG TEWS", "Baca"),
        ],
        [4.1, 3.9, 5.0, 2.0], size=9.0,
    )
    _section(doc, "2.4 Alur Satu Pertanyaan")
    _items(doc, [
        ("", "Operator mengetik pertanyaan atau memilih pintasan; kapsul hanya mengisi kotak pesan, tidak langsung mengirim."),
        ("", "Saat dikirim, kotak pesan dikunci, tombol kirim berubah menjadi tombol Hentikan, dan strip status menampilkan fase agen."),
        ("", "Agen ReAct memilih alat; setiap langkah dikirim ke antarmuka sebagai event sehingga kartu jejak penalaran dan status alat diperbarui saat itu juga."),
        ("", "Jawaban akhir dialirkan token demi token dari Gemini, lalu diverifikasi terhadap teks dokumen asli sebelum dikunci."),
        ("", "Bila agen mengusulkan penulisan ke basis data, siklus berhenti pada status menunggu persetujuan sampai operator menekan Setujui atau Tolak."),
    ])


def _bab3(doc: Document) -> None:
    _chapter(doc, "BAB III", "DESAIN INTERAKSI HUMAN-AI DAN UX")
    _para(
        doc,
        "Bab ini menjawab komponen rubrik Desain Interaksi Human-AI & UX (bobot 30%): antarmuka yang elegan, "
        "estetis, responsif, intuitif bagi pengguna bisnis, dan menerapkan prinsip human-agency.",
    )
    _section(doc, "3.1 Prinsip Desain")
    _items(doc, [
        ("Sedikit teks, satu fokus: ", "beranda hanya memuat orb, pertanyaan pembuka, kotak pesan, dan tiga pintasan. Penjelasan tambahan dipindah ke tooltip."),
        ("Konsisten di semua halaman: ", "satu latar animasi, panel kaca gelap, tipografi, ikon garis, dan radius yang sama dipakai di seluruh halaman."),
        ("Status selalu terlihat: ", "header menampilkan koneksi MCP dan penanda Mode simulasi; strip status menampilkan fase agen; warna selalu disertai label teks."),
        ("Operator yang memutuskan: ", "tidak ada tulisan ke basis data tanpa persetujuan, agen dapat dihentikan kapan saja, dan parameter agen dapat diatur."),
        ("Gerak yang bermakna: ", "animasi hanya memakai transform dan opacity, berhenti saat tab tersembunyi, dan dinonaktifkan bila pengguna memilih prefers-reduced-motion."),
    ])
    _section(doc, "3.2 Sistem Desain")
    _table(
        doc, "Tabel 3.1", "Token Desain Antarmuka Liquid Glass",
        ["Elemen", "Nilai", "Penggunaan"],
        [
            ("Latar dasar", "#070B16, #0A1424", "Latar aplikasi navy gelap"),
            ("Aksen utama", "#15C8FF, #65E4FF", "Tombol kirim, indikator navigasi aktif, ikon kapsul"),
            ("Aurora", "#12548B, #087D80, #433B86", "Cahaya biru, teal, dan ungu yang bergerak 26–32 detik per siklus"),
            ("Teks", "#F5F7FA / #94A3B8", "Teks utama / teks sekunder"),
            ("Tipografi", "Plus Jakarta Sans (cadangan Segoe UI)", "Judul beranda 32–48 px, bobot 650"),
            ("Kaca", "blur 24 px, tepi cyan tipis", "Kotak pesan radius 32 px, panel, dialog"),
            ("Gerak", "cubic-bezier(0.22, 1, 0.36, 1)", "Transisi halaman 0,32 detik; masuk bertahap maksimal 0,9 detik"),
        ],
        [3.2, 4.8, 7.0], size=9.5,
    )
    _section(doc, "3.3 Halaman Pusat Komando")
    _para(
        doc,
        "Halaman pertama mengikuti pola asisten percakapan modern (Gambar 3.1). Orb dirender dengan WebGL: "
        "gelombang di dalam bola bergerak sementara tepinya tetap, dan orb berubah sesuai status agen (diam, "
        "berpikir, mengalirkan jawaban, selesai, atau galat). Bila WebGL tidak tersedia, gambar statis dengan "
        "animasi CSS dipakai sebagai cadangan. Rel kiri berisi navigasi empat halaman dengan indikator aktif "
        "yang bergeser, serta tombol Bantuan dan Pengaturan.",
    )
    _figure(doc, "g01-beranda.jpg", "Gambar 3.1", "Beranda Pusat Komando: orb, pertanyaan pembuka, kotak pesan, dan tiga pintasan")
    _para(
        doc,
        "Tombol ⋯ pada kotak pesan membuka menu alat berisi Semua skenario, Kendali agen, Inspektor AI, dan "
        "Pengaturan penalaran, sehingga fitur lanjutan tersedia tanpa memenuhi layar. Setiap kapsul pintasan "
        "memiliki tooltip berisi penjelasan singkat dan hanya mengisi kotak pesan, sehingga operator dapat "
        "menyunting pertanyaan sebelum mengirim.",
    )
    _section(doc, "3.4 Halaman Peta & Rute")
    _para(
        doc,
        "Halaman Peta & Rute memiliki tiga tab: UCS vs A*, Alamat & GPS, dan Optimasi armada. Gambar 3.2 "
        "memperlihatkan perbandingan UCS dan A* dari Pelabuhan Ulee Lheue pada graf jalan nyata Banda Aceh, "
        "lengkap dengan rute pada peta Leaflet dan tabel biaya, simpul diekspansi, serta waktu komputasi. "
        "Gambar 3.3 memperlihatkan hasil Genetic Algorithm beserta rencana penugasan dan grafik konvergensinya.",
    )
    _figure(doc, "g11-peta-ucs-astar.jpg", "Gambar 3.2", "Perbandingan UCS dan A* pada graf jalan OSM Banda Aceh", width_cm=13.5)
    _figure(doc, "g12-optimasi-armada.jpg", "Gambar 3.3", "Optimasi alokasi armada dengan Genetic Algorithm", width_cm=11.5)
    _section(doc, "3.5 Halaman Basis Pengetahuan")
    _para(
        doc,
        "Operator dapat menelusuri korpus regulasi secara langsung tanpa melalui agen (Gambar 3.4). Metode "
        "pencarian (hybrid, semantik, atau BM25), bobot semantik, jumlah hasil, dan ambang luar domain dapat "
        "diatur. Memilih salah satu hasil menampilkan kutipan asli beserta judul dokumen dan halamannya.",
    )
    _figure(doc, "g13-basis-pengetahuan.jpg", "Gambar 3.4", "Pencarian hybrid dan kutipan sumber pada Basis Pengetahuan", width_cm=13.5)
    _section(doc, "3.6 Halaman Operasional & Log")
    _para(
        doc,
        "Halaman ini menampilkan ringkasan shelter terbuka, sisa kapasitas, armada siap, dan blokade aktif dari "
        "basis data SQLite (Gambar 3.5), serta formulir blokade jalan, penugasan manual, kondisi lapangan, dan "
        "log transaksi (Gambar 3.6). Semua perubahan langsung dipakai oleh router OSM, GA, dan alat MCP.",
    )
    _figure(doc, "g15-operasional.jpg", "Gambar 3.5", "Ringkasan operasional dan pengelolaan blokade jalan", width_cm=13.5)
    _figure(doc, "g16-log-aktivitas.jpg", "Gambar 3.6", "Log transaksi penugasan dari basis data operasional", width_cm=13.5)
    _section(doc, "3.7 Kendali Operator (Human Agency)")
    _table(
        doc, "Tabel 3.2", "Kontrol yang Menjaga Kendali Operator",
        ["Kontrol", "Letak", "Fungsi"],
        [
            ("Hentikan", "Kotak pesan (menggantikan tombol kirim saat agen bekerja)", "Membatalkan tugas agen seketika dan menutup jejak penalaran dengan label dihentikan operator"),
            ("Setujui / Tolak", "Panel Persetujuan operator", "Penulisan penugasan ke SQLite hanya terjadi setelah operator menyetujui"),
            ("Minta persetujuan", "Dialog Pengaturan agen", "Mengaktifkan atau menonaktifkan gerbang HITL (aktif secara bawaan)"),
            ("Batas langkah penalaran", "Dialog Pengaturan agen", "Membatasi jumlah langkah ReAct (2–10, bawaan 8)"),
            ("Ambang kemiripan domain", "Dialog Pengaturan agen", "Mengatur ketatnya penolakan pertanyaan luar domain (0,35–0,65)"),
            ("Percakapan baru", "Kepala percakapan", "Mengosongkan konteks dan kembali ke beranda"),
            ("Inspektor AI", "Menu alat / tombol tutup", "Menampilkan atau menyembunyikan panel transparansi"),
            ("Mode simulasi", "Header", "Menegaskan bahwa data operasional adalah data simulasi"),
        ],
        [3.6, 4.6, 6.8], size=9.5,
    )
    _figure(doc, "g10-pengaturan-agen.jpg", "Gambar 3.7", "Dialog Pengaturan agen: kendali HITL, batas langkah, dan ambang domain")
    _section(doc, "3.8 Responsivitas dan Aksesibilitas")
    _para(
        doc,
        "Antarmuka diperiksa langsung di peramban pada lima ukuran layar: 1920×1080, 1536×864, 1366×768, "
        "768×1024, dan 390×844. Pada semua ukuran tidak ada gulir horizontal maupun konten yang terpotong. Di "
        "bawah lebar 900 px rel navigasi berpindah menjadi navigasi bawah, dan pada ponsel kapsul pintasan "
        "membungkus ke baris berikutnya (Gambar 3.8). Tombol memiliki nama aksesibel dan tooltip, dialog dapat "
        "ditutup dengan Esc, strip status memakai aria-live, dan fokus keyboard terlihat jelas.",
    )
    _figure(doc, "g17-responsif.jpg", "Gambar 3.8", "Tampilan responsif pada ponsel 390×844 (kiri) dan tablet 768×1024 (kanan)", width_cm=13.0)


def _bab4(doc: Document) -> None:
    _chapter(doc, "BAB IV", "FITUR CERDAS DAN TRANSPARANSI")
    _para(
        doc,
        "Bab ini menjawab komponen rubrik Kelengkapan Fitur Cerdas & Transparansi (bobot 40%): chat, streaming "
        "respons, sitasi grounding interaktif, accordion thought trace, dan status alat MCP. Semua gambar pada "
        "bab ini diambil dari satu sesi nyata yang terhubung ke Gemini, ChromaDB, dan server FastMCP.",
    )
    _section(doc, "4.1 Chat dan Agen yang Bekerja")
    _para(
        doc,
        "Setelah pesan pertama dikirim, orb mengecil menjadi avatar asisten, kotak pesan pindah ke bawah, dan "
        "Inspektor AI masuk dari kanan. Gambar 4.1 menunjukkan agen saat menjalankan alat Pencarian Dokumen & "
        "SOP: kartu Agen Sedang Menalar & Memanggil Alat MCP memuat pertimbangan langkah pertama, strip status "
        "menyebut alat yang sedang berjalan, dan tombol Hentikan tersedia.",
    )
    _figure(doc, "g03-agen-bekerja.jpg", "Gambar 4.1", "Agen menjalankan alat MCP dengan status langsung dan tombol Hentikan")
    _section(doc, "4.2 Streaming Respons")
    _para(
        doc,
        "Jawaban akhir dialirkan token demi token langsung dari Gemini (generate_content_stream). Dekoder JSON "
        "parsial extract_streaming_final_answer mengambil isi final_answer selagi model masih menulis, sehingga "
        "teks tampil bertahap seperti pada Gambar 4.2. Strip status berganti menjadi Mengalirkan respons "
        "terverifikasi, dan bila stream terputus agen otomatis beralih ke panggilan non-streaming.",
    )
    _figure(doc, "g04-streaming.jpg", "Gambar 4.2", "Jawaban sedang dialirkan token demi token")
    _section(doc, "4.3 Sitasi Grounding Interaktif")
    _para(
        doc,
        "Setiap jawaban berbasis dokumen diaudit oleh verifikator grounding. Penanda [n] pada jawaban dapat "
        "diklik dan langsung membuka kutipan yang sesuai di panel Referensi dokumen (Gambar 4.3). Panel "
        "menampilkan jumlah kutipan terverifikasi, judul dokumen, halaman PDF, potongan teks asli, sub-bab, dan "
        "skor kemiripan. Bila kutipan tidak lolos verifikasi, status berubah menjadi Perlu tinjauan operator.",
    )
    _figure(doc, "g05-jawaban-sitasi.jpg", "Gambar 4.3", "Jawaban selesai dengan tiga kutipan terverifikasi dan panel sumber")
    _section(doc, "4.4 Jejak Penalaran ReAct dan Status Alat MCP")
    _para(
        doc,
        "Inspektor AI memuat accordion Jejak ReAct dan Status alat MCP (Gambar 4.4). Setiap langkah ditampilkan "
        "sebagai kartu <details> berisi Pertimbangan (thought), Observasi, Latensi, parameter alat dalam JSON, "
        "dan hasil observasi mentah. Daftar sembilan alat menampilkan status yang terbaca: Siaga, Berjalan, "
        "Selesai beserta latensi, Koreksi, Menunggu izin, atau Ditolak Operator, ditambah nama model yang dipakai.",
    )
    _figure(doc, "g06-inspektor-react-mcp.jpg", "Gambar 4.4", "Accordion jejak ReAct dengan detail alat dan status sembilan alat MCP", width_cm=5.6)
    _section(doc, "4.5 Percakapan Multi-Turn")
    _para(
        doc,
        "Riwayat percakapan dikirim ulang ke agen sebagai conversation_history tanpa kartu metadata, dan kutipan "
        "terverifikasi dari giliran sebelumnya dibawa sebagai observasi sumber_terverifikasi_sebelumnya. "
        "Akibatnya permintaan lanjutan seperti Ringkas jawaban tadi menjadi 2 poin saja dan sebutkan halaman "
        "sumbernya tetap dijawab dengan kutipan yang diverifikasi terhadap teks asli (Gambar 4.5).",
    )
    _figure(doc, "g07-multiturn.jpg", "Gambar 4.5", "Pertanyaan lanjutan yang memakai konteks giliran sebelumnya")
    _section(doc, "4.6 Gerbang Persetujuan Human-in-the-Loop")
    _para(
        doc,
        "Ketika operator meminta Tugaskan 1 armada READY untuk 150 pengungsi dari Peunayong ke Museum Tsunami "
        "Aceh, agen memeriksa armada lalu mengusulkan alat catat_penugasan_evakuasi. Siklus ReAct berhenti pada "
        "status awaiting_confirmation dan panel Persetujuan operator menampilkan asal, tujuan, armada, jumlah "
        "pengungsi, dan catatan (Gambar 4.6). Pada uji ini operator menekan Tolak, sehingga agen melaporkan "
        "bahwa tidak ada perubahan yang dicatat dan status alat menjadi Ditolak Operator (Gambar 4.7).",
    )
    _figure(doc, "g08-hitl.jpg", "Gambar 4.6", "Panel Persetujuan operator sebelum penulisan ke basis data")
    _figure(doc, "g09-hitl-ditolak.jpg", "Gambar 4.7", "Hasil setelah operator menolak usulan penugasan")
    _section(doc, "4.7 Penolakan Pertanyaan Luar Domain")
    _para(
        doc,
        "Pertanyaan yang tidak berkaitan dengan kebencanaan ditolak secara aman bila skor kemiripan terbaik "
        "berada di bawah ambang. Gambar 4.8 menunjukkan uji luar domain pada Basis Pengetahuan: sistem tidak "
        "mengarang jawaban dan menyebut skor serta ambang yang dipakai.",
    )
    _figure(doc, "g14-luar-domain.jpg", "Gambar 4.8", "Penolakan aman untuk pertanyaan di luar domain kebencanaan")
    _section(doc, "4.8 Ringkasan Kelengkapan Fitur")
    _table(
        doc, "Tabel 4.1", "Kelengkapan Fitur Cerdas terhadap Rubrik",
        ["Fitur Rubrik", "Komponen Gradio", "Bukti", "Status"],
        [
            ("Chat", "gr.Chatbot #cmd-chatbot, gr.Textbox", "Gambar 4.1, 4.5", "Berfungsi"),
            ("Streaming respons", "Generator Python + gr.Chatbot", "Gambar 4.2", "Berfungsi"),
            ("Sitasi grounding interaktif", "#citation-accordion, penanda [n] yang dapat diklik", "Gambar 4.3", "Berfungsi"),
            ("Accordion thought trace", "#reasoning-trace-accordion, kartu <details>", "Gambar 4.4", "Berfungsi"),
            ("Status alat MCP", "#mcp-accordion, status per alat", "Gambar 4.4, 4.6", "Berfungsi"),
            ("Multi-turn", "gr.State riwayat percakapan", "Gambar 4.5", "Berfungsi"),
            ("Human-in-the-Loop", "#hitl-panel, Setujui / Tolak", "Gambar 4.6, 4.7", "Berfungsi"),
        ],
        [3.6, 5.6, 3.3, 2.5], size=9.5,
    )


def _bab5(doc: Document, total_tests: int) -> None:
    _chapter(doc, "BAB V", "STABILITAS INTEGRASI UJUNG-KE-UJUNG")
    _para(
        doc,
        "Bab ini menjawab komponen rubrik Stabilitas Integrasi Sistem Ujung-ke-Ujung (bobot 30%): integrasi "
        "frontend ke LLM, ChromaDB, dan server MCP yang kokoh, tanpa lag berlebih, dan bebas unhandled exception.",
    )
    _section(doc, "5.1 Strategi Menjaga Responsivitas")
    _items(doc, [
        ("Sesi MCP persisten: ", "PersistentMCPManager mempertahankan satu proses server FastMCP per event loop dengan asyncio.Lock dan pemulihan otomatis, sehingga tidak ada jeda membuka subprocess pada setiap pertanyaan."),
        ("Pemanasan di latar belakang: ", "demo.load memanaskan sesi MCP, indeks ChromaDB, dan graf OSM tanpa memblokir halaman; header menampilkan MCP terhubung begitu siap."),
        ("Indeks dimuat sekali: ", "SemanticRetriever dan graf OSM memakai penguncian thread (double-checked lock), sehingga pencarian SOP pertama turun dari sekitar 20 detik menjadi sekitar 4 detik."),
        ("Model cepat: ", "gemini-3.5-flash-lite dipakai sebagai bawaan karena latensinya sekitar 3 detik per keputusan; nilainya dapat diubah melalui GEMINI_MODEL."),
        ("Antarmuka ringan: ", "animasi memakai transform/opacity dan requestAnimationFrame, berhenti saat tab tersembunyi, dan satu MutationObserver dibatasi per frame."),
    ])
    _section(doc, "5.2 Penanganan Galat")
    _table(
        doc, "Tabel 5.1", "Kondisi Gangguan dan Perilaku Sistem",
        ["Kondisi", "Perilaku Sistem"],
        [
            ("GEMINI_API_KEY kosong", "Pesan operasional yang jelas; peta, GA, basis pengetahuan, dan log tetap berjalan."),
            ("Kuota/server LLM (HTTP 429/503)", "Percobaan ulang dengan backoff, lalu pesan aman bila tetap gagal."),
            ("Respons JSON model rusak", "Dicoba ulang otomatis (MALFORMED_RESPONSE)."),
            ("Stream terputus", "Beralih ke panggilan non-streaming tanpa kehilangan jawaban."),
            ("LLM gagal setelah alat berjalan", "Hasil alat tetap disajikan kepada operator."),
            ("Batas langkah tercapai", "Agen diminta menyusun jawaban dari observasi yang ada; bila gagal, ringkasan observasi ditampilkan."),
            ("Zona terisolasi blokade", "GA mengoptimalkan zona lain dan menandai zona itu Perlu Tindakan Manual."),
            ("Operator menekan Hentikan / reset", "Sesi MCP ditutup oleh task pemiliknya sehingga tidak muncul galat cancel scope."),
            ("BMKG tidak dapat dihubungi", "Cache terakhir dipakai dan halaman tetap dimuat."),
            ("Port 7860 sedang dipakai", "Aplikasi otomatis berpindah ke port kosong berikutnya dan mencetak alamatnya."),
        ],
        [5.0, 10.0], size=9.5,
    )
    _section(doc, "5.3 Verifikasi Langsung di Peramban")
    _para(
        doc,
        "Selain pengujian otomatis, aplikasi dijalankan dan diperiksa langsung: tiga percakapan nyata (pertanyaan "
        "SOP, pertanyaan lanjutan, dan penugasan dengan HITL) selesai tanpa galat; status agen berpindah dengan "
        "benar dari diam, berpikir, mengalirkan, selesai, lalu diam kembali; perbandingan UCS/A*, GA, pencarian "
        "dokumen, dan halaman operasional berjalan; log server tidak memuat galat; dan tidak ada gulir horizontal "
        "pada kelima ukuran layar yang diuji.",
    )
    _section(doc, "5.4 Pengujian Otomatis")
    _para(doc, f"Seluruh suite pytest proyek (Milestone 1–5) dijalankan dengan hasil {total_tests} dari {total_tests} kasus uji lulus. "
          "Tabel 5.2 merangkum berkas uji yang berkaitan langsung dengan Milestone 5.", space_after_pt=2)
    _table(
        doc, "Tabel 5.2", "Ringkasan Pengujian Otomatis Milestone 5",
        ["Berkas Uji", "Cakupan", "Jumlah"],
        [
            ("test_app_gradio.py", "Perakitan gr.Blocks, tema, transaksi SQLite, rute OSM, header halaman, streaming multi-turn via FastMCP nyata", "6"),
            ("test_ui_backend.py", "Multi-turn ReAct, jeda dan lanjutan HITL, sanitasi XSS, peta SVG, galat tanpa API key", "7"),
            ("test_token_streaming_and_agency.py", "Dekoder JSON parsial, streaming token, tombol Hentikan, strip status, siklus hidup sesi MCP, grounding multi-turn", "21"),
            ("test_ui_labels_and_shell.py", "Label tanpa garis bawah, token desain, struktur beranda Liquid Glass, font dan reduced motion", "6"),
            ("test_real_world_upgrade.py", "Blokade dan estimasi pengungsi, UCS vs A* OSM, geocoder, peta Leaflet, sinkronisasi GA/MCP", "5"),
            ("test_geolocation_feature.py, test_real_map_and_bmkg.py", "Lokasi GPS peramban, peta nyata, dan feed BMKG", "6"),
            ("test_milestone5_docx.py", "Format laporan, kelengkapan bab, gambar, dan PDF", "2"),
            ("Seluruh suite proyek", "Milestone 1 sampai Milestone 5", f"{total_tests}"),
        ],
        [5.2, 7.8, 2.0], size=9.0, center_cols=(2,),
    )


def _bab6(doc: Document, total_tests: int) -> None:
    _chapter(doc, "BAB VI", "PANDUAN MENJALANKAN APLIKASI")
    _section(doc, "6.1 Prasyarat")
    _table(
        doc, "Tabel 6.1", "Kebutuhan Perangkat Lunak",
        ["Kebutuhan", "Keterangan"],
        [
            ("Python 3.11 atau lebih baru", "Diatur otomatis oleh uv bila belum terpasang"),
            ("uv (Astral)", "Manajer dependensi dan lingkungan virtual proyek"),
            ("Git", "Untuk mengunduh repositori"),
            ("Peramban modern", "Chrome, Edge, atau Firefox dengan WebGL (bila tidak ada, orb memakai cadangan CSS)"),
            ("Google Gemini API key", "Diperlukan untuk percakapan agen; fitur lain tetap berjalan tanpa kunci"),
            ("Koneksi internet", "Untuk Gemini, ubin peta, BMKG, dan font Plus Jakarta Sans; tanpa internet font beralih ke Segoe UI"),
        ],
        [5.0, 10.0], size=9.5,
    )
    _section(doc, "6.2 Instalasi")
    _para(doc, "Jalankan perintah berikut di PowerShell (Windows) atau terminal (Linux/macOS):", indent_cm=0, space_after_pt=2)
    add_mono_block(doc, [
        "# 1. Unduh repositori",
        f"git clone {GITHUB_URL}",
        "cd Milestone-Certan-Projek",
        "",
        "# 2. Pasang seluruh dependensi (gradio>=6.33, fastmcp, chromadb, google-genai, dst.)",
        "uv sync",
        "",
        "# 3. Siapkan berkas konfigurasi",
        "Copy-Item .env.example .env        # Linux/macOS: cp .env.example .env",
    ])
    _para(doc, "Buka berkas .env lalu isi kunci API Gemini:", indent_cm=0, space_after_pt=2)
    add_mono_block(doc, [
        'GEMINI_API_KEY="isi-dengan-kunci-dari-aistudio.google.com"',
        'GEMINI_MODEL="gemini-3.5-flash-lite"',
    ])
    _section(doc, "6.3 Menjalankan Dashboard")
    add_mono_block(doc, [
        "uv run python app.py",
        "# atau, bila lingkungan virtual sudah aktif (.venv\\Scripts\\activate):",
        "python app.py",
    ])
    _para(doc, "Keluaran terminal ketika aplikasi siap:", indent_cm=0, space_after_pt=2)
    add_mono_block(doc, [
        "INFO     Starting MCP server 'bpbd-banda-aceh-mcp' with transport 'stdio'",
        "* Running on local URL:  http://127.0.0.1:7860",
        "* To create a public link, set `share=True` in `launch()`.",
        "Loading weights: 100%|##########| 199/199",
    ])
    _items(doc, [
        ("", "Buka http://127.0.0.1:7860 di peramban. Bila port 7860 sedang dipakai, aplikasi mencetak alamat pengganti (misalnya http://127.0.0.1:7861)."),
        ("", "Tunggu sampai header menampilkan MCP terhubung; pemanasan indeks pertama berlangsung beberapa detik di latar belakang."),
        ("", "Pilih salah satu pintasan atau ketik pertanyaan, lalu tekan Enter atau tombol kirim."),
        ("", "Hentikan server dengan Ctrl+C di terminal."),
    ])
    _section(doc, "6.4 Menjalankan Pengujian")
    add_mono_block(doc, [
        "uv run pytest -q                              # seluruh suite",
        "uv run pytest tests/test_app_gradio.py -v     # khusus dashboard",
        f"# hasil yang diharapkan: {total_tests} passed",
    ])
    _section(doc, "6.5 Pemecahan Masalah")
    _table(
        doc, "Tabel 6.2", "Masalah Umum dan Solusinya",
        ["Gejala", "Solusi"],
        [
            ("Tampilan lama masih muncul setelah pembaruan", "Muat ulang paksa dengan Ctrl+F5."),
            ("Header menampilkan MCP belum terhubung", "Tunggu pemanasan selesai; bila tetap, tekan tombol hubungkan ulang pada strip status."),
            ("Agen menjawab bahwa kunci API tidak ada", "Isi GEMINI_API_KEY di .env lalu jalankan ulang aplikasi."),
            ("Pesan kuota atau server LLM sibuk (429/503)", "Tunggu beberapa saat lalu kirim ulang; sistem sudah mencoba ulang otomatis."),
            ("Optimasi armada menandai zona Perlu Tindakan Manual", "Ada blokade aktif yang memutus zona; buka blokade di Operasional & Log."),
            ("Ingin mengembalikan data simulasi awal", "Gunakan Reset data simulasi pada Operasional & Log (tab Lapangan)."),
        ],
        [6.0, 9.0], size=9.5,
    )
    _section(doc, "6.6 Skenario Video Demo (Maksimal 3 Menit)")
    _table(
        doc, "Tabel 6.3", "Alur Video Demo dan Kaitannya dengan Rubrik",
        ["Waktu", "Adegan", "Rubrik"],
        [
            ("00:00–00:20", "Menjalankan uv run python app.py, membuka beranda, dan menunjukkan MCP terhubung", "UX, Stabilitas"),
            ("00:20–01:00", "Pintasan Kriteria TES: status agen, streaming jawaban, klik [n] untuk membuka kutipan, Jejak ReAct, status alat MCP", "Fitur cerdas"),
            ("01:00–01:25", "Pertanyaan lanjutan multi-turn dan tombol Hentikan pada kueri panjang", "Fitur cerdas, Human agency"),
            ("01:25–01:55", "Pintasan Tugaskan armada: panel Persetujuan operator, lalu Setujui atau Tolak", "Human agency"),
            ("01:55–02:30", "Peta & Rute (UCS vs A*), Basis Pengetahuan, dan uji luar domain", "Fitur cerdas"),
            ("02:30–03:00", "Operasional & Log serta tampilan ponsel", "UX, Stabilitas"),
        ],
        [2.6, 9.4, 3.0], size=9.5,
    )
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    rb = p.add_run("Tautan video demo: ")
    set_run_font(rb, FONT, size_pt=12, bold=True)
    rt = p.add_run(VIDEO_DEMO_URL or "........................................................................")
    set_run_font(rt, FONT, size_pt=12)


def _bab7_and_refs(doc: Document, total_tests: int) -> None:
    _chapter(doc, "BAB VII", "KESIMPULAN")
    _section(doc, "7.1 Pemetaan Capaian terhadap Rubrik")
    _table(
        doc, "Tabel 7.1", "Bukti Implementasi terhadap Rubrik Penilaian Tugas 5",
        ["Komponen (Bobot)", "Deskriptor Skor 100", "Bukti pada Laporan dan Repositori"],
        [
            ("Desain Interaksi Human-AI & UX (30%)",
             "Antarmuka sangat elegan, estetis, responsif, intuitif, dan menerapkan human-agency secara sempurna.",
             "Tema Liquid Glass konsisten (Gambar 3.1–3.6), kendali operator lengkap (Tabel 3.2, Gambar 3.7), responsif di lima ukuran layar (Gambar 3.8), dan aksesibilitas keyboard/aria-live."),
            ("Kelengkapan Fitur Cerdas & Transparansi (40%)",
             "Chat, streaming, sitasi grounding interaktif, accordion thought trace, dan status alat MCP berfungsi 100%.",
             "Seluruh fitur berfungsi pada sesi nyata (Gambar 4.1–4.8, Tabel 4.1), ditambah multi-turn ter-grounding, HITL, dan penolakan luar domain."),
            ("Stabilitas Integrasi Ujung-ke-Ujung (30%)",
             "Integrasi ke LLM, ChromaDB, dan MCP kokoh, tanpa lag berlebih, bebas unhandled exception.",
             f"Sesi MCP persisten dan pemanasan latar (Subbab 5.1), penanganan galat (Tabel 5.1), verifikasi langsung, dan {total_tests} uji otomatis lulus (Tabel 5.2)."),
        ],
        [3.6, 4.6, 6.8], size=9.0,
    )
    _section(doc, "7.2 Kesimpulan")
    _para(
        doc,
        "Seluruh pipeline agen cerdas kebencanaan BPBD Kota Banda Aceh dari Milestone 1 sampai Milestone 4 telah "
        "terintegrasi dalam dashboard web Gradio yang dapat diluncurkan dengan satu perintah. Antarmuka Liquid "
        "Glass menyajikan informasi secara ringkas dan konsisten, transparansi penalaran tersedia lengkap melalui "
        "Inspektor AI, dan operator tetap memegang keputusan akhir melalui tombol Hentikan dan gerbang "
        "persetujuan. Pengujian otomatis dan verifikasi langsung menunjukkan sistem stabil dan siap "
        "didemonstrasikan pada sesi Showcase Proyek Akhir.",
    )
    _section(doc, "7.3 Saran Pengembangan")
    _items(doc, [
        ("", "Menambahkan autentikasi operator dan jejak audit per pengguna sebelum dipakai di luar mode simulasi."),
        ("", "Menyediakan model bahasa lokal sebagai cadangan saat layanan Gemini tidak tersedia."),
        ("", "Mengemas aplikasi dalam kontainer agar mudah dipasang di komputer Pusdalops."),
    ])

    _front_heading(doc, "DAFTAR PUSTAKA")
    refs: Sequence[str] = (
        "Abid, A., Abdalla, A., Abid, A., Khan, D., Alfozan, A., & Zou, J. (2019). Gradio: Hassle-free sharing and testing of ML models in the wild. ICML Workshop on Human in the Loop Learning.",
        "Amershi, S., Weld, D., Vorvoreanu, M., Fourney, A., Nushi, B., Collisson, P., et al. (2019). Guidelines for human-AI interaction. Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems, 1–13.",
        "Anthropic. (2024). Model Context Protocol specification. https://modelcontextprotocol.io/",
        "Badan Meteorologi, Klimatologi, dan Geofisika. (2026). Data terbuka informasi gempabumi terkini (TEWS autogempa.json). https://data.bmkg.go.id/",
        "Badan Nasional Penanggulangan Bencana. (2012). Peraturan Kepala BNPB Nomor 15 Tahun 2012 tentang Pedoman Pusat Pengendalian Operasi Penanggulangan Bencana (Pusdalops PB).",
        "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. Advances in Neural Information Processing Systems, 33, 9459–9474.",
        "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. Proceedings of EMNLP-IJCNLP 2019, 3982–3992.",
        "Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. Foundations and Trends in Information Retrieval, 3(4), 333–389.",
        "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing reasoning and acting in language models. International Conference on Learning Representations.",
    )
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.line_spacing = 1.35
        p.paragraph_format.space_after = Pt(6)
        set_run_font(p.add_run(ref), FONT, size_pt=12.0)


# ---------------------------------------------------------------------------
# Build and export
# ---------------------------------------------------------------------------
def export_pdf_from_docx(docx_path: Path, pdf_path: Path = DEFAULT_PDF_PATH) -> Path:
    """Update the TOC / list-of-figures fields in Word, save the .docx, and export the PDF (Word COM)."""
    import win32com.client

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(str(docx_path.resolve()), ReadOnly=False)
        # Style lists in a TOC \t switch use the system list separator (";" on Indonesian Windows).
        sep = word.International(17)
        if sep != ",":
            for field in doc.Fields:
                code = field.Code.Text
                if "\\t \"" in code and ",1\"" in code:
                    field.Code.Text = code.replace(",1\"", f"{sep}1\"")
        for _ in range(2):  # second pass settles page numbers after the lists grow
            for i in range(1, doc.TablesOfContents.Count + 1):
                doc.TablesOfContents(i).Update()
            doc.Fields.Update()
        doc.Save()
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        doc.SaveAs2(str(pdf_path.resolve()), FileFormat=17)
    finally:
        if doc is not None:
            doc.Close(False)
        word.Quit()
    return pdf_path


def build_milestone5_docx(save_path: Path = DEFAULT_DOCX_PATH, total_tests: int = 173) -> Path:
    """Assemble and save the Milestone 5 Word report."""
    doc = Document()
    configure_a4_page(doc)
    _add_styles(doc)
    _cover(doc)
    _page_numbers(doc.sections[0], "lowerRoman", 1)
    _front_matter(doc, total_tests)
    body = doc.add_section(WD_SECTION.NEW_PAGE)
    body.different_first_page_header_footer = False
    _page_numbers(body, "decimal", 1)
    _bab1(doc)
    _bab2(doc)
    _bab3(doc)
    _bab4(doc)
    _bab5(doc, total_tests)
    _bab6(doc, total_tests)
    _bab7_and_refs(doc, total_tests)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(save_path))
    return save_path


if __name__ == "__main__":
    out_docx = build_milestone5_docx()
    out_pdf = export_pdf_from_docx(out_docx, DEFAULT_PDF_PATH)
    print("DOCX GENERATED:", out_docx)
    print("PDF GENERATED:", out_pdf)
