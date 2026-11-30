"""Verify catalog crops and suggest corrected bounding boxes."""

from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI

from src.schemas.crop_verification import CropVerification
from src.utils.log import log, log_step
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPT_PATH = PROJECT_ROOT / "prompts" / "crop_verify.txt"
SYSTEM_PROMPT = (
    "You are a precision crop quality inspector for assembly-manual inventory images. "
    "Return only valid JSON matching the requested schema."
)


class CropVerifier:
    """Check whether crops are complete and propose corrections when they are not."""

    def __init__(
        self,
        api_key: str,
        model: str = MODEL,
        prompt_path: Path | None = None,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.prompt_path = prompt_path or DEFAULT_PROMPT_PATH

    def _load_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def verify(
        self,
        section_image_path: Path,
        crop_image_path: Path,
        object_id: str,
        object_name: str,
    ) -> CropVerification:
        log(
            f"      Verifying crop for {object_id} ({object_name}) "
            f"using {crop_image_path.name}..."
        )

        with log_step(f"      Crop verify {object_id}"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"{self._load_prompt()}\n\n"
                                    f"Requested object ID: {object_id}\n"
                                    f"Requested object name: {object_name}\n\n"
                                    "Inventory-section source image:"
                                ),
                            },
                            build_image_message(section_image_path),
                            {
                                "type": "text",
                                "text": "Current crop to evaluate:",
                            },
                            build_image_message(crop_image_path),
                        ],
                    },
                ],
                response_format=CropVerification,
            )

        parsed = response.choices[0].message.parsed
        if parsed is None:
            return CropVerification(
                acceptable=False,
                object_matches=False,
                issues=["verification_failed"],
                corrected_bbox=None,
            )

        if parsed.acceptable:
            log(f"      {object_id}: crop acceptable")
        else:
            issue_text = ", ".join(parsed.issues) if parsed.issues else "unspecified"
            log(f"      {object_id}: crop rejected ({issue_text})")

        return parsed

    def save_result(
        self,
        log_dir: Path,
        page_number: int,
        object_id: str,
        pass_number: int,
        result: CropVerification,
    ) -> Path:
        log_dir.mkdir(parents=True, exist_ok=True)
        output_path = (
            log_dir / f"page_{page_number}_{object_id}_verify_pass_{pass_number}.json"
        )
        output_path.write_text(
            json.dumps(result.model_dump(), indent=2),
            encoding="utf-8",
        )
        return output_path
