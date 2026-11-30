from pydantic import BaseModel, Field

from .visual_element import BoundingBox


class InventorySectionLocation(BaseModel):
    page: int
    found: bool
    bounding_box: BoundingBox | None = None


class DetectedInventoryObject(BaseModel):
    id: str
    bbox: list[float] = Field(min_length=4, max_length=4)
    label: str

    def to_bounding_box(self) -> BoundingBox:
        x1, y1, x2, y2 = (max(0.0, min(1.0, float(v))) for v in self.bbox)
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        if x2 - x1 < 0.01:
            x2 = min(1.0, x1 + 0.01)
            x1 = max(0.0, x2 - 0.01)
        if y2 - y1 < 0.01:
            if y2 < 1.0:
                y2 = min(1.0, y1 + 0.01)
            else:
                y1 = max(0.0, y2 - 0.01)
        return BoundingBox(x_min=x1, y_min=y1, x_max=x2, y_max=y2)


class InventoryDetection(BaseModel):
    objects: list[DetectedInventoryObject] = Field(default_factory=list)
