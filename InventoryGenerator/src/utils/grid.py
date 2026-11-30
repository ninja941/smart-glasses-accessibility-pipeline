"""Snap inventory boxes to parts-list cells, or fit them to each drawing."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

from src.schemas.visual_element import BoundingBox
from src.utils.crop import crop_relative_image

_MIN_LINE_RUN = 0.35
_MIN_CELLS = 4
_CELL_INSET_PX = 4
_INK_MAX = 190
_GROW_PX = 48
_BOX_MARGIN_PX = 3


def _is_grid_line(r: int, g: int, b: int) -> bool:
    average = (r + g + b) / 3
    spread = max(r, g, b) - min(r, g, b)
    return spread < 28 and 170 <= average <= 235


def _cluster_sorted(values: list[int], gap: int) -> list[int]:
    if not values:
        return []
    groups: list[list[int]] = [[values[0]]]
    for value in values[1:]:
        if value - groups[-1][-1] <= gap:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [group[len(group) // 2] for group in groups]


def _horizontal_lines(image: Image.Image) -> list[tuple[int, int, int]]:
    """Return (y, x0, x1) for each long horizontal grid stroke."""
    width, height = image.size
    pixels = image.load()
    min_run = width * _MIN_LINE_RUN
    rows: list[tuple[int, int, int]] = []
    for y in range(height):
        x = 0
        best: tuple[int, int] | None = None
        while x < width:
            if _is_grid_line(*pixels[x, y]):
                x0 = x
                while x < width and _is_grid_line(*pixels[x, y]):
                    x += 1
                if best is None or (x - x0) > (best[1] - best[0]):
                    best = (x0, x - 1)
            else:
                x += 1
        if best is not None and best[1] - best[0] >= min_run:
            rows.append((y, best[0], best[1]))

    if not rows:
        return []
    groups: list[list[tuple[int, int, int]]] = [[rows[0]]]
    for row in rows[1:]:
        if row[0] - groups[-1][-1][0] <= 4:
            groups[-1].append(row)
        else:
            groups.append([row])
    lines: list[tuple[int, int, int]] = []
    for group in groups:
        y = group[len(group) // 2][0]
        x0 = min(item[1] for item in group)
        x1 = max(item[2] for item in group)
        lines.append((y, x0, x1))
    return lines


def _vertical_segments(image: Image.Image) -> list[tuple[int, int, int]]:
    """Return (x, y0, y1) for vertical grid strokes longer than 80px."""
    width, height = image.size
    pixels = image.load()
    raw: list[tuple[int, int, int]] = []
    for x in range(width):
        y = 0
        while y < height:
            if _is_grid_line(*pixels[x, y]):
                y0 = y
                while y < height and _is_grid_line(*pixels[x, y]):
                    y += 1
                if y - y0 > 80:
                    raw.append((x, y0, y - 1))
            else:
                y += 1

    raw.sort()
    columns: list[list[tuple[int, int, int]]] = []
    for segment in raw:
        if columns and segment[0] - columns[-1][-1][0] <= 5:
            columns[-1].append(segment)
        else:
            columns.append([segment])

    merged: list[tuple[int, int, int]] = []
    for column in columns:
        x = column[len(column) // 2][0]
        spans = sorted((y0, y1) for _x, y0, y1 in column)
        y0, y1 = spans[0]
        for start, end in spans[1:]:
            if start <= y1 + 6:
                y1 = max(y1, end)
            else:
                if y1 - y0 > 80:
                    merged.append((x, y0, y1))
                y0, y1 = start, end
        if y1 - y0 > 80:
            merged.append((x, y0, y1))
    return merged


def _cells_in_span(
    y_top: int,
    y_bottom: int,
    x0: int,
    x1: int,
    verticals: list[tuple[int, int, int]],
) -> list[tuple[int, int, int, int]]:
    xs = [
        x
        for x, y0, y1 in verticals
        if y0 <= y_top + 12 and y1 >= y_bottom - 12 and x0 - 12 <= x <= x1 + 12
    ]
    xs = _cluster_sorted(xs, gap=8)
    cells: list[tuple[int, int, int, int]] = []
    for left, right in zip(xs, xs[1:]):
        if right - left < 50 or y_bottom - y_top < 40:
            continue
        cells.append((left, y_top, right, y_bottom))
    return cells


def detect_cells(image: Image.Image) -> list[tuple[int, int, int, int]]:
    """Return pixel rectangles for parts-list cells, or an empty list."""
    horizontals = _horizontal_lines(image)
    if len(horizontals) < 2:
        return []
    verticals = _vertical_segments(image)
    if len(verticals) < 2:
        return []

    cells: list[tuple[int, int, int, int]] = []
    for index, (y_top, hx0, hx1) in enumerate(horizontals):
        remaining = [(hx0, hx1)]
        for y_bottom, bx0, bx1 in horizontals[index + 1 :]:
            if y_bottom - y_top < 40 or not remaining:
                continue
            next_remaining: list[tuple[int, int]] = []
            for left, right in remaining:
                overlap_left = max(left, bx0)
                overlap_right = min(right, bx1)
                if overlap_right - overlap_left < 50:
                    next_remaining.append((left, right))
                    continue
                if overlap_left - left >= 50:
                    next_remaining.append((left, overlap_left))
                cells.extend(
                    _cells_in_span(y_top, y_bottom, overlap_left, overlap_right, verticals)
                )
                if right - overlap_right >= 50:
                    next_remaining.append((overlap_right, right))
            remaining = next_remaining
    if len(cells) < _MIN_CELLS:
        return []
    return cells


def _center_inside(box: BoundingBox, cell: tuple[float, float, float, float]) -> bool:
    cx = (box.x_min + box.x_max) / 2
    cy = (box.y_min + box.y_max) / 2
    left, top, right, bottom = cell
    return left <= cx <= right and top <= cy <= bottom


def align_boxes_to_grid(
    image: Image.Image,
    boxes: dict[str, BoundingBox],
) -> tuple[dict[str, BoundingBox], list[BoundingBox]]:
    """Replace each box with the table cell that contains its center.

    Returns the aligned boxes and any cells that no box landed in.
    When no parts-list grid is found, the original boxes are returned.
    """
    cells = detect_cells(image)
    if not cells:
        return dict(boxes), []

    width, height = image.size
    normalized = [
        (
            (left + _CELL_INSET_PX) / width,
            (top + _CELL_INSET_PX) / height,
            (right - _CELL_INSET_PX) / width,
            (bottom - _CELL_INSET_PX) / height,
        )
        for left, top, right, bottom in cells
    ]

    assigned: dict[int, str] = {}
    aligned = dict(boxes)
    for obj_id, box in boxes.items():
        matches = [
            index
            for index, cell in enumerate(normalized)
            if _center_inside(box, cell)
        ]
        if len(matches) != 1 or matches[0] in assigned:
            continue
        cell_index = matches[0]
        assigned[cell_index] = obj_id
        left, top, right, bottom = normalized[cell_index]
        aligned[obj_id] = BoundingBox(x_min=left, y_min=top, x_max=right, y_max=bottom)

    unused = [
        BoundingBox(x_min=left, y_min=top, x_max=right, y_max=bottom)
        for index, (left, top, right, bottom) in enumerate(normalized)
        if index not in assigned
    ]
    return aligned, unused


def _straight_line_pixels(pixels, width: int, height: int) -> set[tuple[int, int]]:
    """Thin horizontal or vertical strokes, such as leader lines and panel borders."""
    barriers: set[tuple[int, int]] = set()
    min_run = 36

    def is_ink(x: int, y: int) -> bool:
        return 0 <= x < width and 0 <= y < height and pixels[x, y] < _INK_MAX

    for y in range(height):
        run_start = None
        for x in range(width + 1):
            thin = is_ink(x, y) and not is_ink(x, y - 1) and not is_ink(x, y + 1)
            if thin and run_start is None:
                run_start = x
            elif not thin and run_start is not None:
                if x - run_start >= min_run:
                    barriers.update((xx, y) for xx in range(run_start, x))
                run_start = None
    for x in range(width):
        run_start = None
        for y in range(height + 1):
            thin = is_ink(x, y) and not is_ink(x - 1, y) and not is_ink(x + 1, y)
            if thin and run_start is None:
                run_start = y
            elif not thin and run_start is not None:
                if y - run_start >= min_run:
                    barriers.update((x, yy) for yy in range(run_start, y))
                run_start = None
    return barriers


def _distance_to_rect(px: float, py: float, rect: tuple[float, float, float, float]) -> float:
    x0, y0, x1, y1 = rect
    nearest_x = min(max(px, x0), x1)
    nearest_y = min(max(py, y0), y1)
    return ((px - nearest_x) ** 2 + (py - nearest_y) ** 2) ** 0.5


def _seed_boxes(
    section_image_path: Path,
    boxes: dict[str, BoundingBox],
) -> dict[str, BoundingBox]:
    """Use the detector's original boxes when they were saved.

    The catalog copies are padded, and that padding is what makes neighboring
    drawings share one rectangle.
    """
    location_path = section_image_path.with_name(
        section_image_path.name.replace("_inventory_section.png", "_part_locations.json")
    )
    if not location_path.exists():
        return boxes
    payload = json.loads(location_path.read_text(encoding="utf-8"))
    seeds = dict(boxes)
    for obj in payload.get("objects", []):
        obj_id = str(obj.get("id"))
        if obj_id not in seeds:
            continue
        values = obj.get("bbox") or []
        if len(values) != 4:
            continue
        x0, y0, x1, y1 = (max(0.0, min(1.0, float(value))) for value in values)
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if x1 <= x0 or y1 <= y0:
            continue
        seeds[obj_id] = BoundingBox(x_min=x0, y_min=y0, x_max=x1, y_max=y1)
    return seeds


def _dilate(mask: np.ndarray) -> np.ndarray:
    grown = mask.copy()
    grown[1:] |= mask[:-1]
    grown[:-1] |= mask[1:]
    grown[:, 1:] |= mask[:, :-1]
    grown[:, :-1] |= mask[:, 1:]
    return grown


def _erode(mask: np.ndarray) -> np.ndarray:
    shrunk = mask.copy()
    shrunk[1:] &= mask[:-1]
    shrunk[:-1] &= mask[1:]
    shrunk[:, 1:] &= mask[:, :-1]
    shrunk[:, :-1] &= mask[:, 1:]
    return shrunk


def _close(mask: np.ndarray, rounds: int = 2) -> np.ndarray:
    for _ in range(rounds):
        mask = _dilate(mask)
    for _ in range(rounds):
        mask = _erode(mask)
    return mask


def _label(mask: np.ndarray) -> np.ndarray:
    """4-connected component ids. Zero is background."""
    height, width = mask.shape
    labels = np.zeros((height, width), dtype=np.int32)
    component_id = 0
    ys, xs = np.where(mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        if labels[y, x]:
            continue
        component_id += 1
        stack = [(y, x)]
        labels[y, x] = component_id
        while stack:
            cy, cx = stack.pop()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if (
                    0 <= ny < height
                    and 0 <= nx < width
                    and mask[ny, nx]
                    and labels[ny, nx] == 0
                ):
                    labels[ny, nx] = component_id
                    stack.append((ny, nx))
    return labels


def _leader_pixels(mask: np.ndarray) -> np.ndarray:
    """Long thin strokes with no parallel line nearby: callout leaders."""
    height, width = mask.shape
    kill = np.zeros_like(mask)
    min_run = 22
    for y in range(height):
        x = 0
        while x < width:
            if not mask[y, x]:
                x += 1
                continue
            x0 = x
            while x < width and mask[y, x]:
                x += 1
            if x - x0 >= min_run:
                for xx in range(x0, x):
                    if int(mask[max(0, y - 2) : min(height, y + 3), xx].sum()) > 3:
                        continue
                    above = bool(mask[max(0, y - 36) : max(0, y - 4), xx].any()) if y > 4 else False
                    below = (
                        bool(mask[min(height, y + 5) : min(height, y + 37), xx].any())
                        if y + 5 < height
                        else False
                    )
                    if not above and not below:
                        kill[y, xx] = True
    for x in range(width):
        y = 0
        while y < height:
            if not mask[y, x]:
                y += 1
                continue
            y0 = y
            while y < height and mask[y, x]:
                y += 1
            if y - y0 >= min_run:
                for yy in range(y0, y):
                    if int(mask[yy, max(0, x - 2) : min(width, x + 3)].sum()) > 3:
                        continue
                    left = bool(mask[yy, max(0, x - 36) : max(0, x - 4)].any()) if x > 4 else False
                    right = (
                        bool(mask[yy, min(width, x + 5) : min(width, x + 37)].any())
                        if x + 5 < width
                        else False
                    )
                    if not left and not right:
                        kill[yy, x] = True
    return kill


def _column_runs(column: np.ndarray) -> list[tuple[int, int]]:
    indexes = np.where(column)[0]
    if indexes.size == 0:
        return []
    groups = [[int(indexes[0])]]
    for value in indexes[1:]:
        value = int(value)
        if value <= groups[-1][-1] + 2:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [(group[0], group[-1]) for group in groups]


def _seeds_share_component(ink: np.ndarray, rects: dict[str, tuple[int, int, int, int]]) -> bool:
    """True when leader lines join several detections into one drawing."""
    height, width = ink.shape
    labels = np.zeros((height, width), dtype=np.int32)
    component_id = 0
    centers: list[tuple[int, int]] = []
    for x0, y0, x1, y1 in rects.values():
        centers.append(((x0 + x1) // 2, (y0 + y1) // 2))
    owned: list[int] = []
    for cx, cy in centers:
        if not (0 <= cx < width and 0 <= cy < height) or not ink[cy, cx]:
            # Step to the nearest ink pixel inside a small neighborhood.
            found = None
            for radius in range(1, 8):
                y_slice = ink[max(0, cy - radius) : cy + radius + 1, max(0, cx - radius) : cx + radius + 1]
                if y_slice.any():
                    local_y, local_x = np.where(y_slice)
                    found = (max(0, cy - radius) + int(local_y[0]), max(0, cx - radius) + int(local_x[0]))
                    break
            if found is None:
                owned.append(0)
                continue
            cy, cx = found
        if labels[cy, cx]:
            owned.append(int(labels[cy, cx]))
            continue
        component_id += 1
        stack = [(cy, cx)]
        labels[cy, cx] = component_id
        while stack:
            y, x = stack.pop()
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < height and 0 <= nx < width and ink[ny, nx] and labels[ny, nx] == 0:
                    labels[ny, nx] = component_id
                    stack.append((ny, nx))
        owned.append(component_id)
    counts: dict[int, int] = {}
    for component in owned:
        if component:
            counts[component] = counts.get(component, 0) + 1
    return any(count >= 2 for count in counts.values())


def _enclosing_ring(
    ink: np.ndarray,
    cx: int,
    cy: int,
    seed: tuple[int, int, int, int],
    others: list[tuple[int, int]],
) -> tuple[int, int, int] | None:
    """Largest circle around this detection that does not contain another one."""
    height, width = ink.shape
    dilated = _dilate(_dilate(ink))
    angles = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    cosines, sines = np.cos(angles), np.sin(angles)
    sx0, sy0, sx1, sy1 = seed
    best: tuple[int, int, int] | None = None
    for offset_y in range(-28, 32, 4):
        for offset_x in range(-28, 32, 4):
            center_x, center_y = cx + offset_x, cy + offset_y
            radius = None
            for candidate in range(30, 190, 2):
                xs = np.clip((center_x + candidate * cosines).astype(int), 0, width - 1)
                ys = np.clip((center_y + candidate * sines).astype(int), 0, height - 1)
                if float(dilated[ys, xs].mean()) >= 0.72:
                    radius = candidate
            if radius is None:
                continue
            if (cx - center_x) ** 2 + (cy - center_y) ** 2 > (0.5 * radius) ** 2:
                continue
            if any((ox - center_x) ** 2 + (oy - center_y) ** 2 < (radius * 0.78) ** 2 for ox, oy in others):
                continue
            if sx0 < center_x - radius - 8 or sy0 < center_y - radius - 8:
                continue
            if sx1 > center_x + radius + 8 or sy1 > center_y + radius + 8:
                continue
            if best is None or radius > best[0]:
                best = (radius, int(center_x), int(center_y))
    return best


def _compact_protrusion(
    ink: np.ndarray,
    seed: tuple[int, int, int, int],
) -> tuple[int, int, int, int]:
    """Keep the small attached part and drop the larger shape it sticks out of."""
    height, width = ink.shape
    sx0, sy0, sx1, sy1 = seed
    pad = max(50, sx1 - sx0)
    x0, x1 = max(0, sx0 - pad), min(width, sx1 + pad)
    measured: list[tuple[int, int, int, int]] = []
    for x in range(x0, x1):
        best = None
        best_overlap = -1
        for top, bottom in _column_runs(ink[:, x]):
            overlap = min(bottom, sy1) - max(top, sy0)
            if overlap > best_overlap:
                best_overlap = overlap
                best = (top, bottom, overlap)
        if best is None or best[2] <= 0 or best[1] - best[0] <= 3:
            continue
        measured.append((best[1] - best[0], x - x0, best[0], best[1]))
    if not measured:
        return seed
    spans = np.array([item[0] for item in measured])
    cutoff = float(np.percentile(spans, 40))
    kept = measured if spans.max() <= cutoff * 1.8 else [item for item in measured if item[0] <= cutoff * 1.45]
    if not kept:
        kept = measured
    kept.sort(key=lambda item: item[1])
    groups = [[kept[0]]]
    for item in kept[1:]:
        if item[1] <= groups[-1][-1][1] + 3:
            groups[-1].append(item)
        else:
            groups.append([item])

    def _score(group: list[tuple[int, int, int, int]]) -> tuple[int, int]:
        xs = [x0 + item[1] for item in group]
        overlap = max(0, min(max(xs), sx1) - max(min(xs), sx0))
        return (overlap, len(group))

    group = max(groups, key=_score)
    return (
        x0 + group[0][1],
        min(item[2] for item in group),
        x0 + group[-1][1],
        max(item[3] for item in group),
    )


def _glyph_box(
    ink: np.ndarray,
    seed: tuple[int, int, int, int],
) -> tuple[tuple[int, int, int, int], str]:
    height, width = ink.shape
    sx0, sy0, sx1, sy1 = seed
    pad = max(46, int(max(sx1 - sx0, sy1 - sy0) * 1.2))
    x0, y0 = max(0, sx0 - pad), max(0, sy0 - pad)
    x1, y1 = min(width, sx1 + pad), min(height, sy1 + pad)
    window = ink[y0:y1, x0:x1].copy()
    window &= ~_leader_pixels(window)
    labels = _label(_close(window, 2))
    sub = labels[sy0 - y0 : sy1 - y0, sx0 - x0 : sx1 - x0]
    if sub.size == 0 or int(sub.max()) == 0:
        return seed, "seed"
    counts = np.bincount(sub.ravel())
    counts[0] = 0
    component = int(counts.argmax())
    ys, xs = np.where(labels == component)
    box = (x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()), y0 + int(ys.max()))
    seed_area = max(1, (sx1 - sx0) * (sy1 - sy0))
    grown = max(1, (box[2] - box[0]) * (box[3] - box[1]))
    if grown > seed_area * 3 or (box[2] - box[0]) > (sx1 - sx0) * 2.2:
        return _compact_protrusion(ink, seed), "compact"
    return box, "glyph"


def _fit_callout_boxes(
    image: Image.Image,
    boxes: dict[str, BoundingBox],
) -> dict[str, BoundingBox]:
    """Fit each detection on a leader-line diagram to its own symbol.

    A callout circle or dial is snapped to the ring that contains it. A small
    icon is the ink left after leader lines are removed. A part that sticks
    out of a larger shape, such as a lever, keeps only that protrusion.
    """
    gray = np.asarray(image.convert("L"))
    height, width = gray.shape
    ink = gray < _INK_MAX
    rects = {
        obj_id: (
            int(box.x_min * width),
            int(box.y_min * height),
            int(box.x_max * width),
            int(box.y_max * height),
        )
        for obj_id, box in boxes.items()
    }
    centers = {obj_id: ((rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2) for obj_id, rect in rects.items()}
    fitted: dict[str, BoundingBox] = {}
    margin = 8
    for obj_id, seed in rects.items():
        others = [point for other_id, point in centers.items() if other_id != obj_id]
        ring = _enclosing_ring(ink, centers[obj_id][0], centers[obj_id][1], seed, others)
        box, _kind = _glyph_box(ink, seed)
        if ring is not None:
            radius, center_x, center_y = ring
            ring_size = 2 * (radius + 6)
            glyph_size = max(box[2] - box[0], box[3] - box[1], 1)
            if ring_size > glyph_size * 1.1:
                box = (center_x - radius - 6, center_y - radius - 6, center_x + radius + 6, center_y + radius + 6)
                margin = 0
            else:
                margin = 8
        else:
            margin = 8
        left = max(0, box[0] - margin)
        top = max(0, box[1] - margin)
        right = min(width, box[2] + margin)
        bottom = min(height, box[3] + margin)
        if right - left < 2 or bottom - top < 2:
            fitted[obj_id] = boxes[obj_id]
            continue
        fitted[obj_id] = BoundingBox(
            x_min=left / width,
            y_min=top / height,
            x_max=right / width,
            y_max=bottom / height,
        )
    return fitted


def refine_illustration_boxes(
    image: Image.Image,
    boxes: dict[str, BoundingBox],
) -> dict[str, BoundingBox]:
    """Fit each box to the drawing the detector pointed at.

    Separate illustrations grow along their own strokes. A diagram whose
    parts are joined by leader lines is segmented into one symbol per
    detection, so a fresh run does not depend on hand-measured coordinates.
    """
    if len(boxes) < 2:
        return dict(boxes)

    gray = np.asarray(image.convert("L"))
    height, width = gray.shape
    ink = gray < _INK_MAX
    rects = {
        obj_id: (
            int(box.x_min * width),
            int(box.y_min * height),
            int(box.x_max * width),
            int(box.y_max * height),
        )
        for obj_id, box in boxes.items()
    }
    if _seeds_share_component(ink, rects):
        return _fit_callout_boxes(image, boxes)

    return _fit_separate_drawings(image, boxes)


def _fit_separate_drawings(
    image: Image.Image,
    boxes: dict[str, BoundingBox],
) -> dict[str, BoundingBox]:
    """Grow each box along its own strokes and stop before the next drawing."""
    if len(boxes) < 2:
        return dict(boxes)

    gray = image.convert("L")
    width, height = gray.size
    pixels = gray.load()
    rects = {
        obj_id: (
            box.x_min * width,
            box.y_min * height,
            box.x_max * width,
            box.y_max * height,
        )
        for obj_id, box in boxes.items()
    }
    neighbors = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    barriers = _straight_line_pixels(pixels, width, height)
    taken: set[tuple[int, int]] = set()
    points: dict[str, list[tuple[int, int]]] = {obj_id: [] for obj_id in boxes}
    order = sorted(rects, key=lambda obj_id: (rects[obj_id][2] - rects[obj_id][0]) * (rects[obj_id][3] - rects[obj_id][1]))
    for obj_id in order:
        rect = rects[obj_id]
        x0, y0, x1, y1 = rect
        queue: deque[tuple[int, int]] = deque()
        seen: set[tuple[int, int]] = set()
        for y in range(max(0, int(y0)), min(height, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(width, int(x1) + 1)):
                if pixels[x, y] >= _INK_MAX or (x, y) in taken:
                    continue
                queue.append((x, y))
                seen.add((x, y))
        while queue:
            x, y = queue.popleft()
            points[obj_id].append((x, y))
            taken.add((x, y))
            for dx, dy in neighbors:
                nx, ny = x + dx, y + dy
                if (nx, ny) in seen or not (0 <= nx < width and 0 <= ny < height):
                    continue
                if pixels[nx, ny] >= _INK_MAX:
                    continue
                if (nx, ny) in barriers and _distance_to_rect(nx + 0.5, ny + 0.5, rect) > 0:
                    continue
                if _distance_to_rect(nx + 0.5, ny + 0.5, rect) > _GROW_PX:
                    continue
                if any(
                    other_id != obj_id and _distance_to_rect(nx + 0.5, ny + 0.5, other) == 0
                    for other_id, other in rects.items()
                ):
                    continue
                seen.add((nx, ny))
                queue.append((nx, ny))

    refined: dict[str, BoundingBox] = {}
    for obj_id, box in boxes.items():
        owned = points[obj_id]
        if not owned:
            refined[obj_id] = box
            continue
        xs = [point[0] for point in owned]
        ys = [point[1] for point in owned]
        left = max(0, min(xs) - _BOX_MARGIN_PX)
        top = max(0, min(ys) - _BOX_MARGIN_PX)
        right = min(width, max(xs) + 1 + _BOX_MARGIN_PX)
        bottom = min(height, max(ys) + 1 + _BOX_MARGIN_PX)
        seed = rects[obj_id]
        seed_area = max(1.0, (seed[2] - seed[0]) * (seed[3] - seed[1]))
        grown_area = max(1.0, (right - left) * (bottom - top))
        # A callout line can connect a small icon to the rest of the diagram.
        # Keep the original box when growth runs away along that line.
        if grown_area > seed_area * 2.2 and grown_area - seed_area > 80 * 80:
            refined[obj_id] = box
            continue
        if right - left < 2 or bottom - top < 2:
            refined[obj_id] = box
            continue
        refined[obj_id] = BoundingBox(
            x_min=left / width,
            y_min=top / height,
            x_max=right / width,
            y_max=bottom / height,
        )
    return refined


def _write_crop(image: Image.Image, box: BoundingBox, output_path: Path) -> tuple[int, int]:
    cropped = crop_relative_image(image, box)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(output_path, format="PNG")
    return cropped.size


def apply_grid_to_crops(
    section_image_path: Path,
    crops: list[dict],
    manual_dir: Path,
) -> tuple[list[dict], list[BoundingBox]]:
    """Rewrite crop boxes so each one stays on its own object.

    A parts-list table is snapped to its cells. Other drawings are fit to the
    ink of the original detection, instead of the padded rectangle.
    """
    image = Image.open(section_image_path).convert("RGB")
    boxes: dict[str, BoundingBox] = {}
    for crop in crops:
        raw = crop.get("bounding_box")
        if raw:
            boxes[crop["id"]] = BoundingBox.model_validate(raw)
    if not boxes:
        return list(crops), []

    if detect_cells(image):
        aligned, unused = align_boxes_to_grid(image, boxes)
    else:
        aligned = refine_illustration_boxes(image, _seed_boxes(section_image_path, boxes))
        unused = []

    updated: list[dict] = []
    for crop in crops:
        box = aligned.get(crop["id"])
        image_rel = crop.get("image")
        if box is None or not image_rel:
            updated.append(crop)
            continue
        width, height = _write_crop(image, box, manual_dir / image_rel)
        updated.append(
            {
                **crop,
                "bounding_box": box.model_dump(),
                "width": width,
                "height": height,
            }
        )
    return updated, unused


def write_grid_crop(
    section_image_path: Path,
    box: BoundingBox,
    output_path: Path,
) -> tuple[int, int]:
    image = Image.open(section_image_path).convert("RGB")
    return _write_crop(image, box, output_path)
