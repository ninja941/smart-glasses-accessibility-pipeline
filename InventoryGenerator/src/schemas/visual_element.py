from pydantic import BaseModel, Field, model_validator


class BoundingBox(BaseModel):
    """Normalized bounding box relative to page image size (0.0 to 1.0)."""

    x_min: float = Field(ge=0, le=1)
    y_min: float = Field(ge=0, le=1)
    x_max: float = Field(ge=0, le=1)
    y_max: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def validate_box(self) -> "BoundingBox":
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError("bounding box must have x_max > x_min and y_max > y_min")
        return self
