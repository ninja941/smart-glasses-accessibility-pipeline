from pydantic import BaseModel, Field


class SimilarPartDifference(BaseModel):
    other_part: str = Field(description="Name or label of a similar part in the same manual")
    differences: list[str] = Field(
        default_factory=list,
        description="Tactile or shape cues that distinguish this part from the similar one",
    )


class TactilePartProfile(BaseModel):
    """Tactile and shape metadata for one inventory object (GPT extraction result)."""

    inferred_function: str = Field(
        description="What role this part plays during assembly or use"
    )
    function_rationale: str = Field(
        description="Brief explanation tying the function to assembly steps or visible form"
    )
    one_sentence_summary: str = Field(
        description="Single spoken sentence describing how to recognize this part by touch"
    )
    shape: str = Field(description="Overall geometric form visible in the illustration")
    size_relative: str = Field(
        description="Size compared to other parts in the same manual inventory"
    )
    thickness_or_depth: str = Field(
        description="Apparent thickness, depth, or wall thickness"
    )
    edge_profile: str = Field(
        description="How edges feel — smooth, rounded, sharp, threaded, etc."
    )
    surface_texture: str = Field(
        description="Expected tactile surface — smooth, flat, threaded, ribbed, etc."
    )
    protrusions: list[str] = Field(
        default_factory=list,
        description="Stems, heads, brackets, or other raised features to feel for",
    )
    grooves_slots_holes: list[str] = Field(
        default_factory=list,
        description="Recesses, holes, slots, or threads a user can locate by touch",
    )
    symmetry: str = Field(
        description="Symmetry cues useful for orientation by touch"
    )
    orientation_cues: list[str] = Field(
        default_factory=list,
        description="Features that indicate correct orientation during handling",
    )
    distinctive_landmarks: list[str] = Field(
        default_factory=list,
        description="Unique tactile or shape landmarks for identification",
    )
    distinguish_from_similar_parts: list[SimilarPartDifference] = Field(
        default_factory=list,
        description="How to tell this part apart from similar items in the kit",
    )
    action_relevant_notes: list[str] = Field(
        default_factory=list,
        description="Spoken touch-and-feel guidance while assembling or identifying",
    )
    uncertainties: list[str] = Field(
        default_factory=list,
        description="Limits of what can be inferred from the illustration alone",
    )


class TactileInventoryItem(BaseModel):
    """One catalog item with tactile metadata."""

    id: str
    name: str
    item_type: str = Field(description="'part' or 'hardware'")
    quantity: int | None = None
    page: int | None = None
    image: str | None = None
    used_in_steps: list[int] = Field(default_factory=list)
    profile: TactilePartProfile | None = None
    extraction_error: str | None = None


class TactileInventory(BaseModel):
    manual_id: str
    source_file: str
    product_name: str | None = None
    model: str
    pipeline: str
    cove_enabled: bool = False
    parts: list[TactileInventoryItem] = Field(default_factory=list)
    hardware: list[TactileInventoryItem] = Field(default_factory=list)
