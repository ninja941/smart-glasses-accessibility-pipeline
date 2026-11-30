from pathlib import Path

from PIL import Image

from src.schemas.visual_element import BoundingBox

# Extra margin applied after GPT returns tight bounding boxes (fraction of box size per side).
INVENTORY_SECTION_PADDING = 0.10
OBJECT_CROP_PADDING = 0.08


def expand_bbox(bounding_box: BoundingBox, padding: float = 0.08) -> BoundingBox:
    width = bounding_box.x_max - bounding_box.x_min
    height = bounding_box.y_max - bounding_box.y_min
    pad_x = width * padding
    pad_y = height * padding
    return BoundingBox(
        x_min=max(0.0, bounding_box.x_min - pad_x),
        y_min=max(0.0, bounding_box.y_min - pad_y),
        x_max=min(1.0, bounding_box.x_max + pad_x),
        y_max=min(1.0, bounding_box.y_max + pad_y),
    )


def crop_relative_image(
    image: Image.Image,
    bounding_box: BoundingBox,
    padding: float = 0.0,
) -> Image.Image:
    box = expand_bbox(bounding_box, padding) if padding > 0 else bounding_box
    width, height = image.size

    left = int(box.x_min * width)
    top = int(box.y_min * height)
    right = int(box.x_max * width)
    bottom = int(box.y_max * height)

    left = max(0, min(left, width - 1))
    top = max(0, min(top, height - 1))
    right = max(left + 1, min(right, width))
    bottom = max(top + 1, min(bottom, height))

    return image.crop((left, top, right, bottom))


def crop_relative(image_path: Path, bounding_box: BoundingBox, padding: float = 0.0) -> Image.Image:
    image = Image.open(image_path)
    return crop_relative_image(image, bounding_box, padding=padding)
