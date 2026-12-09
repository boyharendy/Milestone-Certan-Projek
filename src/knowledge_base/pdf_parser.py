"""Modul ekstraksi teks dan pembersihan dokumen PDF kebencanaan.

Menyediakan pipeline pemrosesan teks dokumen:
- Ekstraksi teks per halaman dengan pypdf.
- Pembersihan noise (whitespace, hyphenated line break, unprintable chars).
- Inferensi metadata (tipe dokumen, judul, jumlah halaman, statistik kata).
"""

from collections import Counter
from dataclasses import dataclass
import math
from pathlib import Path
import re
import unicodedata
from typing import List, Optional
from pypdf import PdfReader


@dataclass(frozen=True)
class ExtractedPage:
    """Representasi data satu halaman PDF yang telah diekstrak dan dibersihkan."""

    page_number: int
    raw_text: str
    clean_text: str
    char_count: int
    word_count: int


@dataclass(frozen=True)
class DocumentMetadata:
    """Metadata struktural dokumen PDF."""

    file_path: str
    file_name: str
    title: str
    doc_type: str
    total_pages: int
    total_words: int


@dataclass(frozen=True)
class ParsedDocument:
    """Hasil akhir pemrosesan dokumen PDF utuh."""

    metadata: DocumentMetadata
    pages: List[ExtractedPage]
    full_clean_text: str


_NOISE_LINE_PATTERNS = (
    re.compile(r"^\d{1,4}$"),
    re.compile(r"^[-–—]\s*\d{1,4}\s*[-–—]$"),
    re.compile(r"^[ivxlcdmIVXLCDM]{1,6}$"),
    re.compile(r"^[IVX]{1,4}-\d{1,3}$"),
    re.compile(r"^(?:hal(?:aman)?\.?\s*)\d{1,4}$", re.IGNORECASE),
    re.compile(r"^[^\w]+$"),
)


def _is_noise_line(line: str) -> bool:
    """Mengidentifikasi baris noise seperti nomor halaman berdiri sendiri atau artefak simbol OCR."""
    stripped = line.strip()
    if not stripped:
        return False
    return any(pattern.match(stripped) for pattern in _NOISE_LINE_PATTERNS)


def _normalize_chrome_signature(line: str) -> str:
    """Menormalisasi header/footer kandidat dengan mengganti angka menjadi '#' agar pola berulang terdeteksi."""
    return re.sub(r"\d+", "#", line.strip().lower())


def strip_running_headers_footers(
    pages_texts: List[str],
    min_pages: int = 3,
    min_ratio: float = 0.5,
) -> List[str]:
    """Menghapus header dan footer yang berulang pada sebagian besar halaman dokumen."""
    if len(pages_texts) < min_pages:
        return list(pages_texts)

    top_counter: Counter[str] = Counter()
    bottom_counter: Counter[str] = Counter()
    split_pages: List[List[str]] = []

    for page_text in pages_texts:
        non_empty = [ln for ln in page_text.splitlines() if ln.strip()]
        split_pages.append(page_text.splitlines())
        if non_empty:
            top_sig = _normalize_chrome_signature(non_empty[0])
            bottom_sig = _normalize_chrome_signature(non_empty[-1])
            if len(top_sig) <= 120:
                top_counter[top_sig] += 1
            if len(non_empty) > 1 and len(bottom_sig) <= 120:
                bottom_counter[bottom_sig] += 1

    threshold = max(min_pages, math.ceil(len(pages_texts) * min_ratio))
    repeated_tops = {sig for sig, cnt in top_counter.items() if cnt >= threshold}
    repeated_bottoms = {sig for sig, cnt in bottom_counter.items() if cnt >= threshold}

    cleaned_pages: List[str] = []
    for lines in split_pages:
        non_empty_indices = [i for i, ln in enumerate(lines) if ln.strip()]
        drop_indices = set()
        if non_empty_indices:
            first_idx = non_empty_indices[0]
            last_idx = non_empty_indices[-1]
            if _normalize_chrome_signature(lines[first_idx]) in repeated_tops:
                drop_indices.add(first_idx)
            if last_idx != first_idx and _normalize_chrome_signature(lines[last_idx]) in repeated_bottoms:
                drop_indices.add(last_idx)

        kept = [ln for i, ln in enumerate(lines) if i not in drop_indices]
        cleaned_pages.append(re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip())

    return cleaned_pages


def clean_text(text: Optional[str]) -> str:
    """Membersihkan teks mentah hasil ekstraksi PDF.

    Langkah pembersihan:
    1. Menangani input None/kosong.
    2. Normalisasi Unicode (NFKC).
    3. Menghapus karakter unprintable dan control characters (kecuali newline & tab).
    4. Menyambung kata yang terpotong tanda hubung di akhir baris (hyphenation).
    5. Menghilangkan spasi/tab berlebih serta baris noise nomor halaman/simbol OCR.
    6. Menjaga batas paragraf (maksimal dua baris baru berurutan).
    """
    if not text:
        return ""

    # 1. Normalisasi Unicode
    normalized = unicodedata.normalize("NFKC", text)

    # 2. Hapus control characters yang anomali (ASCII 0-8, 11-12, 14-31)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", normalized)

    # 3. Standardisasi newline ke format Unix (\n)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

    # 4. Perbaiki kata bersambung akibat pemenggalan baris: pe-\nrencanaan -> perencanaan
    cleaned = re.sub(r"(\b\w+)-\s*\n\s*(\w+\b)", r"\1\2", cleaned)

    # 5. Bersihkan spasi/tab horizontal ganda per baris dan buang baris noise
    lines = []
    for raw_line in cleaned.split("\n"):
        line = re.sub(r"[ \t]+", " ", raw_line).strip()
        if _is_noise_line(line):
            continue
        lines.append(line)

    # 6. Gabungkan kembali baris, membatasi maksimal 2 newline berturut-turut
    merged = "\n".join(lines)
    merged = re.sub(r"\n{3,}", "\n\n", merged)

    return merged.strip()


def infer_doc_type(file_name: str) -> str:
    """Mengidentifikasi tipe dokumen berdasarkan nama file."""
    lower_name = file_name.lower()

    if "sop" in lower_name:
        return "SOP_Operasional"
    if any(k in lower_name for k in ["pergub", "qanun", "perka", "in_pres", "inpres"]):
        return "Regulasi_Hukum"
    if any(k in lower_name for k in ["pedoman", "perencanaan"]):
        return "Pedoman_Teknis"
    if "rencana_kerja" in lower_name:
        return "Rencana_Kerja"
    if any(k in lower_name for k in ["buku", "journal", "meydinafa"]):
        return "Kajian_Akademik"

    return "Dokumen_Umum"


def infer_doc_title(file_name: str) -> str:
    """Menghasilkan judul dokumen yang rapi dari nama file."""
    base = Path(file_name).stem
    # Ganti underscore dan tanda plus dengan spasi
    cleaned = re.sub(r"[_+]+", " ", base)
    # Rapikan spasi ganda
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class PDFParser:
    """Ekstraktor dan pembersih dokumen PDF untuk basis pengetahuan."""

    def parse_file(self, file_path: str | Path) -> ParsedDocument:
        """Mengekstrak dan memproses sebuah file PDF."""
        path = Path(file_path).resolve()

        if not path.exists():
            raise FileNotFoundError(f"File PDF tidak ditemukan: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Harus berupa file PDF: {path}")

        reader = PdfReader(str(path))
        raw_pages = [page.extract_text() or "" for page in reader.pages]
        precleaned_pages = [clean_text(raw) for raw in raw_pages]
        stripped_pages = strip_running_headers_footers(precleaned_pages)

        extracted_pages: List[ExtractedPage] = []
        full_text_parts: List[str] = []
        total_words = 0

        for idx, (raw, clean) in enumerate(zip(raw_pages, stripped_pages)):
            words = len(clean.split()) if clean else 0
            total_words += words

            page_obj = ExtractedPage(
                page_number=idx + 1,
                raw_text=raw,
                clean_text=clean,
                char_count=len(clean),
                word_count=words,
            )
            extracted_pages.append(page_obj)

            if clean:
                full_text_parts.append(clean)

        full_text = "\n\n".join(full_text_parts)
        metadata = DocumentMetadata(
            file_path=str(path),
            file_name=path.name,
            title=infer_doc_title(path.name),
            doc_type=infer_doc_type(path.name),
            total_pages=len(extracted_pages),
            total_words=total_words,
        )

        return ParsedDocument(
            metadata=metadata,
            pages=extracted_pages,
            full_clean_text=full_text,
        )

    def parse_directory(
        self, dir_path: str | Path, recursive: bool = False
    ) -> List[ParsedDocument]:
        """Mengekstrak seluruh file PDF dalam suatu direktori."""
        target_dir = Path(dir_path).resolve()
        if not target_dir.exists() or not target_dir.is_dir():
            raise FileNotFoundError(f"Direktori tidak ditemukan: {target_dir}")

        pattern = "**/*.pdf" if recursive else "*.pdf"
        pdf_files = sorted(list(target_dir.glob(pattern)))

        parsed_docs: List[ParsedDocument] = []
        for pdf_file in pdf_files:
            parsed = self.parse_file(pdf_file)
            parsed_docs.append(parsed)

        return parsed_docs

