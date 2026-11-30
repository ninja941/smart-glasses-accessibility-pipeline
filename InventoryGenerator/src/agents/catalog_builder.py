"""Build part/hardware catalogs using GPT vision."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from src.agents.crop_verifier import CropVerifier
from src.agents.inventory_section import InventorySectionDetector
from src.agents.part_locator import PartLocator
from src.schemas.instructions import HardwareItem, ManualInstructions, Part
from src.schemas.crop_verification import CropVerification
from src.schemas.visual_element import BoundingBox
from src.utils.annotate import draw_bounding_boxes
from src.utils.grid import apply_grid_to_crops, write_grid_crop
from src.utils.log import log
from src.utils.slug import slugify

INVENTORY_MODEL = "gpt-5-nano"
DETECTION_MODEL = "gpt-5-nano"
VERIFY_MODEL = "gpt-5-nano"
MAX_VERIFY_PASSES = 3
_TOOL_PATTERN = re.compile(
    r"^(?P<name>.+?)\s*\((?P<id>[A-Za-z0-9][A-Za-z0-9-]*)\)"
    r"(?:\s*,\s*(?P<qty>\d+)\s*pcs?)?\s*$",
    re.IGNORECASE,
)


class CatalogBuilder:
    """Detect inventory sections and part illustrations with GPT."""

    def __init__(
        self,
        api_key: str,
        inventory_model: str = INVENTORY_MODEL,
        detection_model: str = DETECTION_MODEL,
        verify_model: str = VERIFY_MODEL,
        verify_crops: bool = True,
        max_verify_passes: int = MAX_VERIFY_PASSES,
    ):
        self.inventory_model = inventory_model
        self.detection_model = detection_model
        self.verify_model = verify_model
        self.verify_crops = verify_crops
        self.max_verify_passes = max_verify_passes
        self.section_detector = InventorySectionDetector(
            api_key=api_key, model=inventory_model
        )
        self.part_locator = PartLocator(api_key=api_key, model=detection_model)
        self.crop_verifier = CropVerifier(api_key=api_key, model=verify_model)

    def _load_json(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def _page_image_path(self, manual_dir: Path, manifest: dict, page_number: int) -> Path:
        page_data = next(
            page for page in manifest["pages"] if page["page_number"] == page_number
        )
        return manual_dir / page_data["page_image"]

    def _group_inventory_by_page(
        self, instructions: ManualInstructions
    ) -> tuple[dict[int, list[Part]], dict[int, list[HardwareItem]]]:
        parts_by_page: dict[int, list[Part]] = defaultdict(list)
        hardware_by_page: dict[int, list[HardwareItem]] = defaultdict(list)
        for part in instructions.parts:
            parts_by_page[part.page or 1].append(part)
        for item in instructions.hardware:
            hardware_by_page[item.page or 1].append(item)
        return parts_by_page, hardware_by_page

    def _parse_tools(self, instructions: ManualInstructions) -> list[HardwareItem]:
        known_ids = {part.id for part in instructions.parts} | {
            item.id for item in instructions.hardware
        }
        tools: list[HardwareItem] = []
        for text in instructions.tools_required:
            match = _TOOL_PATTERN.match(text.strip())
            if match is None or match.group("id") in known_ids:
                continue
            quantity = match.group("qty")
            tools.append(
                HardwareItem(
                    id=match.group("id"),
                    name=match.group("name").strip(),
                    quantity=int(quantity) if quantity else None,
                )
            )
        return tools

    def _place_tool_in_empty_cell(
        self,
        tool: HardwareItem,
        cell: BoundingBox,
        page_number: int,
        section_image_path: Path,
        catalog_dir: Path,
        manual_dir: Path,
    ) -> dict:
        filename = f"tool_{slugify(tool.id, max_length=20)}_{slugify(tool.name)}.png"
        output_path = catalog_dir / "tools" / filename
        width, height = write_grid_crop(section_image_path, cell, output_path)
        log(f"    Placed tool {tool.id} ({tool.name}) in the empty parts-list cell")
        return {
            "id": tool.id,
            "item_type": "tool",
            "name": tool.name,
            "quantity": tool.quantity,
            "page": page_number,
            "image": str(output_path.relative_to(manual_dir)),
            "crop_source": str(section_image_path.relative_to(manual_dir)),
            "bounding_box": cell.model_dump(),
            "width": width,
            "height": height,
        }

    def _bbox_from_values(self, values: list[float]) -> BoundingBox:
        x1, y1, x2, y2 = (max(0.0, min(1.0, float(v))) for v in values)
        return BoundingBox(x_min=x1, y_min=y1, x_max=x2, y_max=y2)

    def _recrop_from_verification(
        self,
        crop: dict,
        verification: CropVerification,
        section_image_path: Path,
        parts_on_page: list[Part],
        hardware_on_page: list[HardwareItem],
        catalog_dir: Path,
        manual_dir: Path,
    ) -> dict | None:
        obj_id = crop["id"]
        item_type = crop["item_type"]
        existing_image_path = manual_dir / crop["image"]

        if verification.corrected_bbox is not None:
            bbox = self._bbox_from_values(verification.corrected_bbox)
            log(f"      {obj_id}: re-cropping with verifier bbox")
            return self.part_locator.crop_object_at_bbox(
                section_image_path=section_image_path,
                obj_id=obj_id,
                bbox=bbox,
                parts=parts_on_page,
                hardware=hardware_on_page,
                catalog_dir=catalog_dir,
                manual_dir=manual_dir,
                crop_source=section_image_path,
                existing_image_path=existing_image_path,
            )

        object_name = crop["name"]
        log(f"      {obj_id}: re-detecting object in section image")
        detection = self.part_locator.detect_single_object(
            section_image_path,
            obj_id,
            object_name,
            item_type,
        )
        detected = next((obj for obj in detection.objects if obj.id == obj_id), None)
        if detected is None and detection.objects:
            detected = detection.objects[0]

        if detected is None:
            log(f"      {obj_id}: re-detection failed; keeping previous crop")
            return crop

        return self.part_locator.crop_object_at_bbox(
            section_image_path=section_image_path,
            obj_id=obj_id,
            bbox=detected.to_bounding_box(),
            parts=parts_on_page,
            hardware=hardware_on_page,
            catalog_dir=catalog_dir,
            manual_dir=manual_dir,
            crop_source=section_image_path,
            existing_image_path=existing_image_path,
        )

    def _verify_and_refine_page_crops(
        self,
        crops: list[dict],
        page_number: int,
        section_image_path: Path,
        parts_on_page: list[Part],
        hardware_on_page: list[HardwareItem],
        catalog_dir: Path,
        manual_dir: Path,
        localization_dir: Path,
    ) -> list[dict]:
        if not self.verify_crops or not crops:
            return crops

        refined = list(crops)
        accepted_ids: set[str] = set()
        log(
            f"    Verifying {len(refined)} crop(s) "
            f"(up to {self.max_verify_passes} pass(es))..."
        )

        for pass_number in range(1, self.max_verify_passes + 1):
            pending = [crop for crop in refined if crop["id"] not in accepted_ids]
            if not pending:
                log(f"    Verification pass {pass_number}: all crops already acceptable")
                break

            skipped = len(refined) - len(pending)
            if skipped:
                log(
                    f"    Verification pass {pass_number}: skipping {skipped} acceptable, "
                    f"checking {len(pending)}"
                )
            else:
                log(f"    Verification pass {pass_number}: checking {len(pending)} crop(s)")

            failed: list[tuple[dict, CropVerification]] = []

            for crop in pending:
                crop_path = manual_dir / crop["image"]
                if not crop_path.exists():
                    failed.append(
                        (
                            crop,
                            CropVerification(
                                acceptable=False,
                                object_matches=False,
                                issues=["missing_crop_file"],
                            ),
                        )
                    )
                    continue

                result = self.crop_verifier.verify(
                    section_image_path=section_image_path,
                    crop_image_path=crop_path,
                    object_id=crop["id"],
                    object_name=crop["name"],
                )
                self.crop_verifier.save_result(
                    localization_dir,
                    page_number,
                    crop["id"],
                    pass_number,
                    result,
                )

                if result.acceptable:
                    accepted_ids.add(crop["id"])
                else:
                    failed.append((crop, result))

            if not failed:
                log(f"    Verification pass {pass_number}: all crops acceptable")
                break

            log(
                f"    Verification pass {pass_number}: "
                f"{len(failed)} crop(s) need correction"
            )

            for crop, result in failed:
                updated = self._recrop_from_verification(
                    crop,
                    result,
                    section_image_path,
                    parts_on_page,
                    hardware_on_page,
                    catalog_dir,
                    manual_dir,
                )
                if updated is not None:
                    for index, existing in enumerate(refined):
                        if existing["id"] == updated["id"]:
                            refined[index] = updated
                            break

            if pass_number == self.max_verify_passes and failed:
                still_bad: list[str] = []
                for crop, _previous in failed:
                    result = self.crop_verifier.verify(
                        section_image_path=section_image_path,
                        crop_image_path=manual_dir / crop["image"],
                        object_id=crop["id"],
                        object_name=crop["name"],
                    )
                    if not result.acceptable:
                        still_bad.append(crop["id"])
                if still_bad:
                    log(
                        f"    Verification finished with unresolved crops: "
                        f"{', '.join(still_bad)}"
                    )

        return refined

    def build_for_manual(
        self,
        manual_dir: Path,
        reuse_existing_sections: bool = True,
    ) -> dict:
        manual_dir = Path(manual_dir)
        instructions_path = manual_dir / "instructions.json"
        manifest_path = manual_dir / "manifest.json"

        if not instructions_path.exists():
            raise FileNotFoundError(f"instructions.json not found: {instructions_path}")
        if not manifest_path.exists():
            raise FileNotFoundError(f"manifest.json not found: {manifest_path}")

        instructions = ManualInstructions.model_validate(
            self._load_json(instructions_path)
        )
        manifest = self._load_json(manifest_path)

        localization_dir = manual_dir / "localization"
        catalog_dir = manual_dir / "catalog"
        (catalog_dir / "parts").mkdir(parents=True, exist_ok=True)
        (catalog_dir / "hardware").mkdir(parents=True, exist_ok=True)

        parts_by_page, hardware_by_page = self._group_inventory_by_page(instructions)
        tools = self._parse_tools(instructions)
        inventory_pages = sorted(set(parts_by_page) | set(hardware_by_page))
        crops_by_key: dict[tuple[str, str], dict] = {}
        placed_tool_ids: set[str] = set()

        log(
            f"  Catalog: {len(inventory_pages)} inventory page(s), "
            f"{len(instructions.parts)} parts, {len(instructions.hardware)} hardware"
        )
        if self.verify_crops:
            log(f"  Crop verification enabled (max {self.max_verify_passes} passes)")

        for page_index, page_number in enumerate(inventory_pages, start=1):
            source_image = self._page_image_path(manual_dir, manifest, page_number)
            parts_on_page = parts_by_page[page_number]
            hardware_on_page = hardware_by_page[page_number]
            log(
                f"  Page {page_number} [{page_index}/{len(inventory_pages)}]: "
                f"{len(parts_on_page)} parts, {len(hardware_on_page)} hardware"
            )

            section_image_path = (
                localization_dir / f"page_{page_number}_inventory_section.png"
            )
            response_path = (
                localization_dir / f"page_{page_number}_inventory_section_response.txt"
            )
            saved_section = self.section_detector.load_saved_section(
                response_path, page_number
            )

            if (
                saved_section
                and saved_section.found
                and saved_section.bounding_box is not None
            ):
                self.section_detector.crop_section(
                    source_image,
                    saved_section.bounding_box,
                    section_image_path,
                )
            elif reuse_existing_sections and section_image_path.exists():
                log(f"    Using existing inventory section: {section_image_path.name}")
            else:
                log(f"    Detecting inventory section on {source_image.name}...")
                section = self.section_detector.detect(source_image, page_number)
                self.section_detector.save_response(
                    localization_dir, page_number, section
                )

                if not section.found or section.bounding_box is None:
                    log("    Inventory section not found; skipping page.")
                    continue

                self.section_detector.crop_section(
                    source_image,
                    section.bounding_box,
                    section_image_path,
                )

            log(f"    Detecting part illustrations on {section_image_path.name}...")
            detection = self.part_locator.detect_objects(
                section_image_path,
                parts_on_page,
                hardware_on_page,
            )
            log(f"    Detected {len(detection.objects)} object(s)")

            if detection.objects:
                self.part_locator.save_locations(
                    localization_dir, page_number, detection
                )
                self.part_locator.draw_debug_image(
                    section_image_path,
                    detection,
                    localization_dir / f"page_{page_number}_gpt_locations_debug.png",
                )

            crops = self.part_locator.crop_detected_objects(
                section_image_path,
                detection,
                catalog_dir,
                parts_on_page,
                hardware_on_page,
                manual_dir,
                section_image_path,
            )
            crops = self._verify_and_refine_page_crops(
                crops,
                page_number,
                section_image_path,
                parts_on_page,
                hardware_on_page,
                catalog_dir,
                manual_dir,
                localization_dir,
            )
            crops, unused_cells = apply_grid_to_crops(
                section_image_path, crops, manual_dir
            )
            if unused_cells:
                log(f"    Snapped boxes to the parts-list grid ({len(unused_cells)} empty cell(s))")
            missing_tools = [
                tool
                for tool in tools
                if tool.id not in placed_tool_ids and tool.id not in {crop["id"] for crop in crops}
            ]
            if len(unused_cells) == 1 and len(missing_tools) == 1:
                tool_crop = self._place_tool_in_empty_cell(
                    missing_tools[0],
                    unused_cells[0],
                    page_number,
                    section_image_path,
                    catalog_dir,
                    manual_dir,
                )
                crops.append(tool_crop)
                placed_tool_ids.add(missing_tools[0].id)

            for crop in crops:
                crops_by_key[(crop["item_type"], crop["id"])] = crop
                log(f"    Saved {crop['item_type']} {crop['id']} ({crop['name']})")

            boxed = [crop for crop in crops if crop.get("bounding_box")]
            if boxed:
                overlay_path = catalog_dir / f"page_{page_number}_bounding_boxes.png"
                draw_bounding_boxes(section_image_path, boxed, overlay_path)
                log(f"    Wrote bounding-box overlay: {overlay_path.name}")

        catalog_parts = []
        for part in instructions.parts:
            saved = crops_by_key.get(("part", part.id))
            catalog_parts.append(
                {
                    **part.model_dump(),
                    "image": saved["image"] if saved else None,
                    "crop_source": saved["crop_source"] if saved else None,
                    "bounding_box": saved["bounding_box"] if saved else None,
                    "width": saved["width"] if saved else None,
                    "height": saved["height"] if saved else None,
                }
            )

        catalog_hardware = []
        for item in instructions.hardware:
            saved = crops_by_key.get(("hardware", item.id))
            catalog_hardware.append(
                {
                    **item.model_dump(),
                    "image": saved["image"] if saved else None,
                    "crop_source": saved["crop_source"] if saved else None,
                    "bounding_box": saved["bounding_box"] if saved else None,
                    "width": saved["width"] if saved else None,
                    "height": saved["height"] if saved else None,
                }
            )

        pipeline = "gpt_inventory+gpt_detection"
        if self.verify_crops:
            pipeline += f"+verify_x{self.max_verify_passes}"

        catalog_tools = []
        for tool in tools:
            saved = crops_by_key.get(("tool", tool.id))
            catalog_tools.append(
                {
                    **tool.model_dump(),
                    "page": saved["page"] if saved else tool.page,
                    "image": saved["image"] if saved else None,
                    "crop_source": saved["crop_source"] if saved else None,
                    "bounding_box": saved["bounding_box"] if saved else None,
                    "width": saved["width"] if saved else None,
                    "height": saved["height"] if saved else None,
                }
            )

        catalog = {
            "manual_id": instructions.manual_id,
            "source_file": instructions.source_file,
            "product_name": instructions.product_name,
            "detection_model": self.detection_model,
            "inventory_model": self.inventory_model,
            "verify_model": self.verify_model if self.verify_crops else None,
            "max_verify_passes": self.max_verify_passes if self.verify_crops else 0,
            "pipeline": pipeline,
            "parts": catalog_parts,
            "hardware": catalog_hardware,
            "tools": catalog_tools,
        }

        catalog_path = manual_dir / "catalog.json"
        catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
        log(f"  Wrote catalog: {catalog_path}")

        return {
            "manual_id": instructions.manual_id,
            "catalog": str(catalog_path),
            "parts_cropped": sum(1 for item in catalog_parts if item["image"]),
            "hardware_cropped": sum(1 for item in catalog_hardware if item["image"]),
        }
