from pydantic import BaseModel, Field, model_validator


class Part(BaseModel):
    id: str = Field(description="Part identifier, e.g. S-A, A, Leg-1")
    name: str = Field(description="Human-readable part name")
    quantity: int | None = Field(default=None, description="Quantity required")
    page: int | None = Field(default=None, description="Page number where this part appears")


class HardwareItem(BaseModel):
    id: str = Field(description="Hardware identifier, e.g. Z1, M6*15")
    name: str = Field(description="Hardware description")
    quantity: int | None = Field(default=None, description="Quantity required")
    page: int | None = Field(default=None, description="Page number where this hardware appears")


class AssemblyStep(BaseModel):
    step_number: int
    title: str | None = Field(default=None, description="Short step title if present, e.g. STEP 3")
    instructions: list[str] = Field(
        description=(
            "The step text as printed in the manual for this numbered/diagrammed step. "
            "Do not split one printed step into extra micro-actions. Prefer a single string."
        )
    )
    hardware: list[str] = Field(default_factory=list, description="Hardware IDs used in this step")
    parts: list[str] = Field(default_factory=list, description="Part IDs used in this step")
    page: int | None = Field(default=None, description="Page number for this step")


class CustomerService(BaseModel):
    email: str | None = None
    phone: str | None = None


def flatten_assembly_steps(assembly_steps: list[AssemblyStep] | list[dict]) -> list[str]:
    """One AMMO step string per printed/grouped assembly step, as in the manual."""
    lines: list[str] = []
    for step in assembly_steps:
        raw = step.get("instructions") if isinstance(step, dict) else step.instructions
        parts = [str(line).strip() for line in (raw or []) if str(line).strip()]
        if parts:
            lines.append(" ".join(parts))
    return lines


class ManualInstructions(BaseModel):
    """AMMO-compatible instruction file, plus InventoryGenerator extras.

    llm.py requires:
      {"doc_id": str, "domain": str, "steps": [str, ...]}
    Extra fields are ignored by llm.py and used by catalog/tactile pipelines.
    """

    doc_id: str = Field(
        default="",
        description="Document ID used by AMMO, typically the manual id",
    )
    domain: str = Field(
        default="assembly",
        description="AMMO domain: assembly, cooking, or software tutorial",
    )
    steps: list[str] = Field(
        default_factory=list,
        description="Ordered instruction strings for AMMO. One item per printed manual step.",
    )
    source_file: str = ""
    product_name: str | None = None
    warnings: list[str] = Field(default_factory=list)
    cautions: list[str] = Field(default_factory=list)
    advice: list[str] = Field(default_factory=list)
    tools_required: list[str] = Field(default_factory=list)
    parts: list[Part] = Field(default_factory=list)
    hardware: list[HardwareItem] = Field(default_factory=list)
    assembly_steps: list[AssemblyStep] = Field(
        default_factory=list,
        description="Grouped steps with part/hardware IDs for catalog and tactile extraction",
    )
    customer_service: CustomerService | None = None

    @property
    def manual_id(self) -> str:
        return self.doc_id

    @model_validator(mode="before")
    @classmethod
    def migrate_ammo_fields(cls, data):
        if not isinstance(data, dict):
            return data
        data = dict(data)

        if not data.get("doc_id") and data.get("manual_id"):
            data["doc_id"] = data["manual_id"]
        if not data.get("domain"):
            data["domain"] = "assembly"

        raw_steps = data.get("steps")
        assembly = data.get("assembly_steps")
        old_grouped_steps = (
            isinstance(raw_steps, list)
            and raw_steps
            and isinstance(raw_steps[0], dict)
        )
        if assembly is None and old_grouped_steps:
            data["assembly_steps"] = raw_steps
            assembly = raw_steps
        if assembly:
            data["steps"] = flatten_assembly_steps(assembly)

        return data
