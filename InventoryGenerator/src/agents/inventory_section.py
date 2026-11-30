"""GPT-based inventory section detection on full manual pages."""

from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI

from src.schemas.item_location import InventorySectionLocation
from src.schemas.visual_element import BoundingBox
from src.utils.crop import INVENTORY_SECTION_PADDING, crop_relative
from src.utils.log import log, log_step
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_PROMPT_PATH = PROJECT_ROOT / "prompts" / "inventory_section.txt"


class InventorySectionDetector:
    """Find and crop the inventory/parts-list region from a manual page."""

    def __init__(
        self,
        api_key: str,
        model: str = MODEL,
        prompt_path: Path | None = None,
        padding: float = INVENTORY_SECTION_PADDING,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.prompt_path = prompt_path or INVENTORY_PROMPT_PATH
        self.padding = padding

    def _load_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def detect(
        self,
        source_image: Path,
        page_number: int,
    ) -> InventorySectionLocation:
        log(
            f"    Page {page_number}: calling {self.model} to find inventory section "
            f"on {source_image.name} (may take 30–60s)..."
        )
        with log_step(f"    Page {page_number}: inventory section detection"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._load_prompt()},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"Page {page_number}\n\n"
                                    "Identify every inventory object on this page, "
                                    "compute the union of those objects, and return "
                                    "one tight bounding box around that union."
                                ),
                            },
                            build_image_message(source_image),
                        ],
                    },
                ],
                response_format=InventorySectionLocation,
            )

        parsed = response.choices[0].message.parsed
        if parsed is None:
            log(f"    Page {page_number}: no inventory section returned")
            return InventorySectionLocation(page=page_number, found=False, bounding_box=None)
        result = parsed.model_copy(update={"page": page_number})
        if result.found:
            log(f"    Page {page_number}: inventory section found")
        else:
            log(f"    Page {page_number}: inventory section not found")
        return result

    def load_saved_section(
        self,
        response_path: Path,
        page_number: int,
    ) -> InventorySectionLocation | None:
        response_path = Path(response_path)
        if not response_path.exists():
            return None
        text = response_path.read_text(encoding="utf-8")
        start = text.find("{")
        if start < 0:
            return None
        try:
            data = json.loads(text[start:])
            return InventorySectionLocation.model_validate(data)
        except (json.JSONDecodeError, ValueError):
            return None

    def save_response(
        self,
        log_dir: Path,
        page_number: int,
        result: InventorySectionLocation,
    ) -> Path:
        log_dir.mkdir(parents=True, exist_ok=True)
        output_path = log_dir / f"page_{page_number}_inventory_section_response.txt"
        content = (
            f"Page {page_number} — GPT inventory section response\n"
            f"{'=' * 60}\n\n"
            f"{json.dumps(result.model_dump(), indent=2)}\n"
        )
        output_path.write_text(content, encoding="utf-8")
        return output_path

    def crop_section(
        self,
        source_image: Path,
        bounding_box: BoundingBox,
        output_path: Path,
    ) -> Path:
        cropped = crop_relative(source_image, bounding_box, padding=self.padding)
        if cropped.mode != "RGB":
            cropped = cropped.convert("RGB")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cropped.save(output_path, format="PNG")
        log(f"    Saved inventory section with {self.padding:.0%} margin: {output_path.name}")
        return output_path
