import os
import re
from pathlib import Path
from typing import List, Tuple, Optional

from pdf2image import convert_from_path
import pytesseract
from langdetect import detect_langs, LangDetectException


class PDFProcessor:
    """
    Optimized OCR + English-only extraction.

    Key optimizations:
    - Convert pages one-by-one (first_page/last_page) so you don't hold all images in memory.
    - Early, cheap "is this page English?" check using a SMALL, fast OCR pass.
    - Only do FULL OCR on pages that pass the English gate.
    - Stream output to disk (no huge in-memory concatenation).
    """

    def __init__(
        self,
        pdf_path: str = "../samples/tn300.ashx.pdf",
        out_dir: str = "Outputs/extracted_txt/",
        poppler_path: Optional[str] = None,     # set if poppler isn't on PATH
        tesseract_lang: str = "eng",
        en_prob_threshold: float = 0.80,
        # Language detection is noisy on short text—require enough letters before detecting.
        min_letters_for_langdetect: int = 60,
        # PDF rendering / performance knobs:
        fast_dpi: int = 120,   # fast "gate" render DPI
        full_dpi: int = 220,   # full OCR render DPI
        fmt: str = "png",
        grayscale: bool = True,
    ):
        self.pdf_path = Path(pdf_path)
        self.out_dir = Path(out_dir)
        self.poppler_path = poppler_path

        self.tesseract_lang = tesseract_lang
        self.en_prob_threshold = en_prob_threshold
        self.min_letters_for_langdetect = min_letters_for_langdetect

        self.fast_dpi = fast_dpi
        self.full_dpi = full_dpi
        self.fmt = fmt
        self.grayscale = grayscale

        # Tesseract configs: tune for manuals (mostly blocks of text)
        # - fast_config: faster, lower effort; enough for language detection
        # - full_config: better accuracy for saved output
        self.fast_config = r"--oem 1 --psm 6"
        self.full_config = r"--oem 1 --psm 6"

    # -------------------------
    # Utilities
    # -------------------------
    def _count_letters(self, text: str) -> int:
        return sum(ch.isalpha() for ch in text)

    def _normalize_for_langdetect(self, text: str, max_chars: int = 1500) -> str:
        """
        Clean OCR noise and keep only a prefix (langdetect gets slower/noisier on huge text).
        """
        text = text.replace("\x0c", " ")  # tesseract form-feed
        text = re.sub(r"\s+", " ", text).strip()
        return text[:max_chars]

    def _english_prob(self, text: str) -> float:
        """
        Returns probability for English according to langdetect (0..1). 0 if unknown.
        """
        if self._count_letters(text) < self.min_letters_for_langdetect:
            return 0.0

        try:
            langs = detect_langs(text)
        except LangDetectException:
            return 0.0

        for lp in langs:
            if lp.lang == "en":
                return float(lp.prob)
        return 0.0

    def _render_page(self, page_num: int, dpi: int):
        """
        Render a single PDF page to a PIL Image (no giant list in memory).
        """
        images = convert_from_path(
            str(self.pdf_path),
            dpi=dpi,
            first_page=page_num,
            last_page=page_num,
            fmt=self.fmt,
            grayscale=self.grayscale,
            poppler_path=self.poppler_path,
            thread_count=1,  # keep stable per-page; overall loop controls memory
        )
        return images[0] if images else None

    def _ocr_image(self, img, config: str) -> str:
        return pytesseract.image_to_string(img, lang=self.tesseract_lang, config=config)

    def _page_is_english(self, page_num: int) -> Tuple[bool, float]:
        """
        Fast gate:
        - render at low DPI
        - do quick OCR
        - langdetect on cleaned prefix
        """
        img = self._render_page(page_num, dpi=self.fast_dpi)
        if img is None:
            return False, 0.0

        text = self._ocr_image(img, config=self.fast_config)
        text = self._normalize_for_langdetect(text)
        prob = self._english_prob(text)
        return prob >= self.en_prob_threshold, prob

    # -------------------------
    # Public API
    # -------------------------
    def process_pdf(self) -> dict:
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")

        self.out_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.out_dir / f"{self.pdf_path.stem}_EN.txt"

        # First find number of pages cheaply:
        # convert_from_path doesn't expose page count directly without rendering;
        # but rendering 1 page at low dpi is cheap, then keep incrementing until no image.
        # If you already have page count elsewhere, pass it in and skip this scan.
        page_num = 1
        english_pages = 0
        total_pages = 0

        with out_path.open("w", encoding="utf-8") as f:
            while True:
                # Try render at low DPI to see if page exists
                img_probe = self._render_page(page_num, dpi=self.fast_dpi)
                if img_probe is None:
                    break  # no more pages

                total_pages += 1

                # Gate: is this page English?
                is_en, prob = self._page_is_english(page_num)

                if is_en:
                    # Full OCR only for English pages
                    img_full = self._render_page(page_num, dpi=self.full_dpi)
                    if img_full is not None:
                        page_text = self._ocr_image(img_full, config=self.full_config).strip()
                        if page_text:
                            english_pages += 1
                            f.write(f"\n\n===== PAGE {page_num} (en_prob≈{prob:.2f}) =====\n")
                            f.write(page_text)
                            f.write("\n")

                page_num += 1

        if english_pages == 0:
            # Remove empty file to avoid clutter
            try:
                out_path.unlink(missing_ok=True)
            except TypeError:
                # Python < 3.8 compatibility
                if out_path.exists():
                    out_path.unlink()

            return {
                "status": "no_english_found",
                "pdf": str(self.pdf_path),
                "txt": None,
                "pages_total": total_pages,
                "pages_english": 0,
            }

        return {
            "status": "saved",
            "pdf": str(self.pdf_path),
            "txt": str(out_path),
            "pages_total": total_pages,
            "pages_english": english_pages,
        }


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    input_dir = repo_root / "Datasets" / "Inputs"
    output_dir = repo_root / "Datasets" / "Outputs" / "AMMOOutputs"
    pdfs = sorted(path for path in input_dir.glob("*.pdf") if path.is_file())
    if not pdfs:
        raise FileNotFoundError(f"No PDFs found in {input_dir}")
    for pdf_path in pdfs:
        processor = PDFProcessor(
            pdf_path=str(pdf_path),
            out_dir=str(output_dir),
            poppler_path=None,
            en_prob_threshold=0.80,
            fast_dpi=120,
            full_dpi=220,
        )
        print(processor.process_pdf())