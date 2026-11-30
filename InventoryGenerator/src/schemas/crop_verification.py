from pydantic import BaseModel, Field


class CropVerification(BaseModel):
    """Result of checking whether a catalog crop is complete and correct."""

    acceptable: bool = Field(
        description=(
            "True only if the crop shows the full requested illustration "
            "with no clipping and the correct object."
        )
    )
    object_matches: bool = Field(
        description="True if the crop depicts the requested object, not a neighbor or text only."
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Short issue labels, e.g. clipped_left, clipped_bottom, wrong_object.",
    )
    corrected_bbox: list[float] | None = Field(
        default=None,
        min_length=4,
        max_length=4,
        description=(
            "When acceptable is false, normalized [x_min, y_min, x_max, y_max] "
            "on the inventory-section image that fully contains the illustration."
        ),
    )
