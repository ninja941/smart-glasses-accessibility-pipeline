import json
from pathlib import Path
from typing import Literal

from openai import OpenAI
from pydantic import ValidationError

from src.schemas.instructions import ManualInstructions, flatten_assembly_steps
from src.utils.log import log, log_step
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPT_PATH = PROJECT_ROOT / "prompts" / "extraction.txt"

ImageMode = Literal["auto", "none", "all"]


class InstructionExtractor:
    """Merge per-page manifest content into accessible instructions."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = MODEL,
        prompt_path: Path | None = None,
        image_mode: ImageMode = "auto",
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.prompt_path = prompt_path or DEFAULT_PROMPT_PATH
        self.image_mode = image_mode

    def _load_system_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def _load_manifest(self, manifest_path: Path) -> dict:
        manifest_path = Path(manifest_path)
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    def _page_needs_image(self, content: dict) -> bool:
        """Heuristic: attach an image only when structured data likely missed assembly steps."""
        steps = content.get("steps") or []
        parts = content.get("parts") or []
        hardware = content.get("hardware") or []
        text = (content.get("text") or "").upper()

        for step in steps:
            if not step.get("instructions"):
                return True

        looks_like_assembly = "STEP" in text or bool(parts or hardware)
        if looks_like_assembly and not steps:
            return True

        return False

    def _image_pages(self, manifest: dict) -> list[dict]:
        pages = manifest.get("pages", [])
        if self.image_mode == "all":
            return pages
        if self.image_mode == "none":
            return []
        return [page for page in pages if self._page_needs_image(page.get("content") or {})]

    def _build_user_content(self, manifest_path: Path, manifest: dict) -> list[dict]:
        manual_dir = manifest_path.parent
        page_payload = [
            {
                "page_number": page["page_number"],
                "content": page["content"],
            }
            for page in manifest.get("pages", [])
        ]

        image_pages = self._image_pages(manifest)
        image_page_numbers = [page["page_number"] for page in image_pages]

        if image_page_numbers:
            image_note = (
                f"Page images for pages {image_page_numbers} follow. "
                "Use them only to complete diagram-only steps missing from the structured data."
            )
        else:
            image_note = (
                "No page images are included. Build instructions from the structured data only."
            )

        content: list[dict] = [
            {
                "type": "text",
                "text": (
                    f"Manual ID: {manifest['manual_id']}\n"
                    f"Source file: {manifest['source_file']}\n"
                    f"Page count: {manifest['page_count']}\n\n"
                    "Per-page extracted content:\n"
                    f"{json.dumps(page_payload, indent=2)}\n\n"
                    f"{image_note}"
                ),
            }
        ]

        for page in image_pages:
            page_number = page["page_number"]
            page_image = manual_dir / page["page_image"]
            content.append({"type": "text", "text": f"Page {page_number} image:"})
            content.append(build_image_message(page_image))

        return content

    def extract(self, manifest_path: Path) -> ManualInstructions:
        manifest_path = Path(manifest_path)
        manifest = self._load_manifest(manifest_path)
        page_count = manifest.get("page_count", len(manifest.get("pages", [])))
        image_pages = self._image_pages(manifest)

        log(
            f"  Building instruction prompt for {manifest['manual_id']} "
            f"({page_count} page(s), image_mode={self.image_mode}, "
            f"{len(image_pages)} image(s))..."
        )
        if image_pages:
            page_nums = ", ".join(str(page["page_number"]) for page in image_pages)
            log(f"  Attaching images for pages: {page_nums}")
        else:
            log("  Text-only extraction (no images attached)")

        log(f"  Calling {self.model} to merge manifest into instructions...")

        with log_step(f"  {manifest['manual_id']}: {self.model} instruction extraction"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._load_system_prompt()},
                    {"role": "user", "content": self._build_user_content(manifest_path, manifest)},
                ],
                response_format=ManualInstructions,
            )

        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError(f"Model returned no parsed instructions for {manifest_path}")

        domain = (parsed.domain or "assembly").strip() or "assembly"
        ammo_steps = flatten_assembly_steps(parsed.assembly_steps)
        result = parsed.model_copy(
            update={
                "doc_id": str(manifest["manual_id"]),
                "domain": domain,
                "source_file": manifest["source_file"],
                "steps": ammo_steps,
            }
        )
        log(
            f"  Extracted {len(result.steps)} AMMO steps "
            f"({len(result.assembly_steps)} grouped), "
            f"{len(result.parts)} parts, {len(result.hardware)} hardware"
        )
        return result

    def extract_and_save(self, manifest_path: Path, output_path: Path | None = None) -> Path:
        manifest_path = Path(manifest_path)
        output_path = output_path or (manifest_path.parent / "instructions.json")

        try:
            instructions = self.extract(manifest_path)
        except ValidationError as exc:
            raise ValueError(f"Invalid instructions schema for {manifest_path}: {exc}") from exc

        output_path.write_text(
            json.dumps(instructions.model_dump(), indent=2),
            encoding="utf-8",
        )
        return output_path
