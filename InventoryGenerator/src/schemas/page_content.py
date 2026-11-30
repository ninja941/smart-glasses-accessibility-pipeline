from pydantic import BaseModel, Field

from .instructions import AssemblyStep, HardwareItem, Part


class PageContent(BaseModel):
    """Structured content extracted from a single manual page image."""

    text: str = Field(description="All visible text on the page, transcribed accurately")
    product_name: str | None = None
    warnings: list[str] = Field(default_factory=list)
    cautions: list[str] = Field(default_factory=list)
    advice: list[str] = Field(default_factory=list)
    tools_required: list[str] = Field(default_factory=list)
    parts: list[Part] = Field(default_factory=list)
    hardware: list[HardwareItem] = Field(default_factory=list)
    steps: list[AssemblyStep] = Field(default_factory=list)
