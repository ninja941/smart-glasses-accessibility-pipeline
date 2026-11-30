"""Draw detected object boxes onto inventory-section images."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw

BOX_COLORS = (
    "#E53935",
    "#1E88E5",
    "#43A047",
    "#FB8C00",
    "#8E24AA",
    "#00897B",
    "#F4511E",
    "#3949AB",
    "#C0CA33",
    "#6D4C41",
    "#00ACC1",
    "#D81B60",
)


def draw_bounding_boxes(
    source_image: Path,
    items: list[dict],
    output_path: Path,
) -> Path:
    """Draw normalized boxes from catalog entries onto the crop source image.

    Each item needs ``bounding_box`` with ``x_min``, ``y_min``, ``x_max``,
    and ``y_max`` in 0–1 coordinates relative to ``source_image``. Boxes are
    drawn as stored (already padded), with no titles or labels.
    """
    image = Image.open(source_image).convert("RGB")
    draw = ImageDraw.Draw(image)
    width, height = image.size
    stroke = max(2, round(min(width, height) / 350))

    for index, item in enumerate(items):
        box = item.get("bounding_box")
        if not box:
            continue
        color = BOX_COLORS[index % len(BOX_COLORS)]
        left = int(float(box["x_min"]) * width)
        top = int(float(box["y_min"]) * height)
        right = int(float(box["x_max"]) * width)
        bottom = int(float(box["y_max"]) * height)
        left = max(0, min(left, width - 1))
        top = max(0, min(top, height - 1))
        right = max(left + 1, min(right, width))
        bottom = max(top + 1, min(bottom, height))

        draw.rectangle([left, top, right, bottom], outline=color, width=stroke)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="PNG")
    return output_path


def annotate_saved_catalog(manual_dir: Path) -> list[Path]:
    """Write one boxed overview per page into ``manual_dir/catalog``."""
    manual_dir = Path(manual_dir)
    catalog_path = manual_dir / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    grouped: dict[tuple[int | None, str], list[dict]] = defaultdict(list)
    for item in (
        catalog.get("parts", [])
        + catalog.get("hardware", [])
        + catalog.get("tools", [])
    ):
        if not item.get("bounding_box") or not item.get("crop_source"):
            continue
        grouped[(item.get("page"), item["crop_source"])].append(item)

    outputs: list[Path] = []
    for (page, crop_source), items in grouped.items():
        source = manual_dir / crop_source
        if not source.exists():
            continue
        page_label = page if page is not None else "unknown"
        output_path = manual_dir / "catalog" / f"page_{page_label}_bounding_boxes.png"
        outputs.append(draw_bounding_boxes(source, items, output_path))
    return outputs
