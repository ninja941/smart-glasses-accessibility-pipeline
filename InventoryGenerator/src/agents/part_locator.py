"""GPT-based per-object bounding box detection in inventory section images."""

from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI
from PIL import Image, ImageDraw

from src.schemas.instructions import HardwareItem, Part
from src.schemas.item_location import DetectedInventoryObject, InventoryDetection
from src.schemas.visual_element import BoundingBox
from src.utils.crop import OBJECT_CROP_PADDING, crop_relative_image, expand_bbox
from src.utils.log import log, log_step
from src.utils.slug import slugify
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
CROP_PADDING = OBJECT_CROP_PADDING
SYSTEM_PROMPT = (
    "You are a precision vision localization model. "
    "Follow the user instructions exactly. "
    "Reason through each object's geometry internally before assigning coordinates. "
    "Return only valid JSON matching the requested schema — no prose, no markdown, no reasoning fields."
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DETECTION_PROMPT_PATH = PROJECT_ROOT / "prompts" / "inventory_detection.txt"


class PartLocator:
    """Locate inventory object illustrations with GPT vision."""

    def __init__(
        self,
        api_key: str,
        model: str = MODEL,
        prompt_path: Path | None = None,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.prompt_path = prompt_path or DETECTION_PROMPT_PATH

    def _load_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def _object_list(
        self,
        parts: list[Part],
        hardware: list[HardwareItem],
    ) -> list[dict]:
        return [
            {"id": part.id, "name": part.name, "item_type": "part"} for part in parts
        ] + [
            {"id": item.id, "name": item.name, "item_type": "hardware"}
            for item in hardware
        ]

    def _detect_objects_in_image(
        self,
        section_image_path: Path,
        object_list: list[dict],
        log_label: str,
    ) -> InventoryDetection:
        object_list_json = json.dumps(object_list, indent=2)
        log(
            f"    Calling {self.model} to locate {len(object_list)} object(s) "
            f"in {section_image_path.name} ({log_label})..."
        )

        with log_step(f"    {log_label} on {section_image_path.name}"):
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
                                    "Locate every requested object in the attached "
                                    "inventory-section image.\n\n"
                                    f"Requested objects:\n{object_list_json}"
                                ),
                            },
                            build_image_message(section_image_path),
                        ],
                    },
                ],
                response_format=InventoryDetection,
            )

        parsed = response.choices[0].message.parsed
        if parsed is None:
            return InventoryDetection(objects=[])
        return parsed

    def detect_objects(
        self,
        section_image_path: Path,
        parts: list[Part],
        hardware: list[HardwareItem],
    ) -> InventoryDetection:
        object_list = self._object_list(parts, hardware)
        return self._detect_objects_in_image(
            section_image_path,
            object_list,
            log_label="Part detection",
        )

    def detect_single_object(
        self,
        section_image_path: Path,
        object_id: str,
        object_name: str,
        item_type: str,
    ) -> InventoryDetection:
        object_list = [
            {"id": object_id, "name": object_name, "item_type": item_type},
        ]
        return self._detect_objects_in_image(
            section_image_path,
            object_list,
            log_label=f"Re-detect {object_id}",
        )

    def save_locations(
        self,
        log_dir: Path,
        page_number: int,
        detection: InventoryDetection,
    ) -> Path:
        log_dir.mkdir(parents=True, exist_ok=True)
        output_path = log_dir / f"page_{page_number}_part_locations.json"
        output_path.write_text(
            json.dumps(detection.model_dump(), indent=2),
            encoding="utf-8",
        )
        return output_path

    def draw_debug_image(
        self,
        section_image_path: Path,
        detection: InventoryDetection,
        output_path: Path,
    ) -> Path:
        image = Image.open(section_image_path).convert("RGB")
        draw = ImageDraw.Draw(image)
        width, height = image.size

        for obj in detection.objects:
            bbox = expand_bbox(obj.to_bounding_box(), CROP_PADDING)
            left = int(bbox.x_min * width)
            top = int(bbox.y_min * height)
            right = int(bbox.x_max * width)
            bottom = int(bbox.y_max * height)
            draw.rectangle([left, top, right, bottom], outline="red", width=2)
            draw.text((left + 2, top + 2), obj.id, fill="red")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(output_path, format="PNG")
        return output_path

    def _item_type_for_id(
        self,
        obj_id: str,
        parts: list[Part],
        hardware: list[HardwareItem],
    ) -> str:
        if any(part.id == obj_id for part in parts):
            return "part"
        if any(item.id == obj_id for item in hardware):
            return "hardware"
        return "part"

    def _bbox_from_values(self, bbox_values: list[float]) -> BoundingBox:
        return DetectedInventoryObject(
            id="tmp",
            bbox=bbox_values,
            label="tmp",
        ).to_bounding_box()

    def crop_object_at_bbox(
        self,
        section_image_path: Path,
        obj_id: str,
        bbox: BoundingBox,
        parts: list[Part],
        hardware: list[HardwareItem],
        catalog_dir: Path,
        manual_dir: Path,
        crop_source: Path,
        existing_image_path: Path | None = None,
    ) -> dict | None:
        image = Image.open(section_image_path).convert("RGB")
        name_by_id = {
            **{part.id: part.name for part in parts},
            **{item.id: item.name for item in hardware},
        }
        item_name = name_by_id.get(obj_id)
        if item_name is None:
            return None

        item_type = self._item_type_for_id(obj_id, parts, hardware)
        expanded = expand_bbox(bbox, CROP_PADDING)
        cropped = crop_relative_image(image, expanded)
        subfolder = "parts" if item_type == "part" else "hardware"
        output_dir = catalog_dir / subfolder
        output_dir.mkdir(parents=True, exist_ok=True)

        if existing_image_path is not None:
            output_path = existing_image_path
        else:
            safe_id = slugify(obj_id, max_length=20)
            slug = slugify(item_name)
            filename = f"{item_type}_{safe_id}_{slug}.png"
            output_path = output_dir / filename

        cropped.save(output_path, format="PNG")
        crop_width, crop_height = cropped.size
        return {
            "id": obj_id,
            "item_type": item_type,
            "name": item_name,
            "image": str(output_path.relative_to(manual_dir)),
            "crop_source": str(crop_source.relative_to(manual_dir)),
            "bounding_box": expanded.model_dump(),
            "width": crop_width,
            "height": crop_height,
        }

    def crop_detected_objects(
        self,
        section_image_path: Path,
        detection: InventoryDetection,
        catalog_dir: Path,
        parts: list[Part],
        hardware: list[HardwareItem],
        manual_dir: Path,
        crop_source: Path,
    ) -> list[dict]:
        results: list[dict] = []

        for obj in detection.objects:
            try:
                bbox = obj.to_bounding_box()
            except ValueError:
                continue
            crop = self.crop_object_at_bbox(
                section_image_path=section_image_path,
                obj_id=obj.id,
                bbox=bbox,
                parts=parts,
                hardware=hardware,
                catalog_dir=catalog_dir,
                manual_dir=manual_dir,
                crop_source=crop_source,
            )
            if crop is not None:
                results.append(crop)

        return results
