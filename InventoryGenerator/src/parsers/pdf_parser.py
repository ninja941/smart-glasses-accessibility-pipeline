import json
from pathlib import Path

import fitz
from openai import OpenAI
from PIL import Image

from src.file_detector import FileType, detect_file_type
from src.schemas.page_content import PageContent
from src.utils.log import log, log_step
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPT_PATH = PROJECT_ROOT / "prompts" / "page_parsing.txt"


class PDFParser:
    """Render PDF or image pages and parse each page with GPT-5.5 vision."""

    def __init__(
        self,
        api_key: str,
        model: str = MODEL,
        dpi: int = 200,
        prompt_path: Path | None = None,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.dpi = dpi
        self.prompt_path = prompt_path or DEFAULT_PROMPT_PATH

    def _load_system_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def _parse_page_image(self, page_number: int, image_path: Path) -> PageContent:
        log(f"  Page {page_number}: calling {self.model} vision API (this may take 30–90s)...")
        with log_step(f"  Page {page_number}: {self.model} vision API"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._load_system_prompt()},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": f"Parse page {page_number} of the assembly manual.",
                            },
                            build_image_message(image_path),
                        ],
                    },
                ],
                response_format=PageContent,
            )

        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError(f"GPT returned no parsed content for page {page_number}")

        result = self._attach_page_number(parsed, page_number)
        log(
            f"  Page {page_number}: parsed "
            f"{len(result.parts)} parts, {len(result.hardware)} hardware, "
            f"{len(result.steps)} steps"
        )
        return result

    def _attach_page_number(self, content: PageContent, page_number: int) -> PageContent:
        parts = [part.model_copy(update={"page": page_number}) for part in content.parts]
        hardware = [item.model_copy(update={"page": page_number}) for item in content.hardware]
        steps = [step.model_copy(update={"page": page_number}) for step in content.steps]
        return content.model_copy(update={"parts": parts, "hardware": hardware, "steps": steps})

    def _render_pdf_pages(self, file_path: Path, pages_dir: Path) -> list[Path]:
        doc = fitz.open(file_path)
        page_count = len(doc)
        log(f"Opened {file_path.name}: {page_count} page(s) at {self.dpi} DPI")
        rendered = []
        for page_index, page in enumerate(doc):
            page_number = page_index + 1
            page_image_path = pages_dir / f"page_{page_number}.png"
            log(f"  Page {page_number}/{page_count}: rendering to {page_image_path.name}...")
            page.get_pixmap(dpi=self.dpi).save(page_image_path)
            rendered.append(page_image_path)
        doc.close()
        return rendered

    def _render_image_pages(self, file_path: Path, pages_dir: Path) -> list[Path]:
        image = Image.open(file_path)
        frame_count = getattr(image, "n_frames", 1) or 1
        log(f"Opened {file_path.name}: {frame_count} image page(s)")
        rendered = []
        for index in range(frame_count):
            if frame_count > 1:
                image.seek(index)
            page_number = index + 1
            page_image_path = pages_dir / f"page_{page_number}.png"
            log(f"  Page {page_number}/{frame_count}: saving {page_image_path.name}...")
            image.convert("RGB").save(page_image_path, format="PNG")
            rendered.append(page_image_path)
        image.close()
        return rendered

    def parse(self, file_path: Path, output_dir: Path) -> dict:
        file_path = Path(file_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        pages_dir = output_dir / "pages"
        pages_dir.mkdir(exist_ok=True)

        source_type = detect_file_type(file_path)
        file_type = source_type.value if source_type in {FileType.PDF, FileType.IMAGE} else "pdf"
        manual_id = file_path.stem

        if source_type == FileType.IMAGE:
            page_images = self._render_image_pages(file_path, pages_dir)
        else:
            page_images = self._render_pdf_pages(file_path, pages_dir)

        pages_data = []
        page_count = len(page_images)
        for page_number, page_image_path in enumerate(page_images, start=1):
            page_content = self._parse_page_image(page_number, page_image_path)
            pages_data.append(
                {
                    "page_number": page_number,
                    "page_image": str(page_image_path.relative_to(output_dir)),
                    "content": page_content.model_dump(),
                }
            )

        manifest = {
            "manual_id": manual_id,
            "source_file": file_path.name,
            "file_type": file_type,
            "page_count": page_count,
            "pages": pages_data,
        }

        manifest_path = output_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        log(f"Wrote manifest: {manifest_path}")

        return {
            "manual_id": manual_id,
            "file_type": file_type,
            "page_count": page_count,
            "output_dir": str(output_dir),
            "manifest": str(manifest_path),
        }
