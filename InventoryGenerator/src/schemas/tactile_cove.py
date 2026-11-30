from pydantic import BaseModel, Field

from src.schemas.tactile_inventory import TactilePartProfile


class TactileVerificationQuestion(BaseModel):
    """One fact-check question about a draft tactile profile."""

    id: str = Field(description="Short question id, e.g. q1")
    question: str = Field(
        description="Yes/no or short factual question that checks a specific claim"
    )
    claim_field: str = Field(
        description=(
            "Which profile field the claim comes from, e.g. surface_texture, "
            "grooves_slots_holes, action_relevant_notes"
        )
    )
    claim_excerpt: str = Field(
        description="Short quote or paraphrase of the claim being checked"
    )


class TactileVerificationPlan(BaseModel):
    """Set of verification questions for a draft tactile profile."""

    questions: list[TactileVerificationQuestion] = Field(
        default_factory=list,
        max_length=8,
        description="3–8 verification questions targeting risky claims",
    )


class TactileVerificationAnswer(BaseModel):
    """Independent answer to one verification question."""

    question_id: str = Field(description="Matches the question id from the plan")
    answer: str = Field(
        description="Short factual answer based only on the image and step context"
    )
    supported: bool | None = Field(
        default=None,
        description=(
            "True if the claim is supported, False if contradicted, "
            "null if cannot be determined from available evidence"
        ),
    )
    evidence: str = Field(
        description="What in the image or step text supports this answer"
    )


class TactileVerificationAnswers(BaseModel):
    answers: list[TactileVerificationAnswer] = Field(default_factory=list)


class TactileCoveResult(BaseModel):
    """Revised profile plus audit trail from Chain of Verification."""

    profile: TactilePartProfile = Field(
        description="Final verified tactile profile after CoVe revision"
    )
    questions: list[TactileVerificationQuestion] = Field(default_factory=list)
    answers: list[TactileVerificationAnswer] = Field(default_factory=list)
    revisions_made: list[str] = Field(
        default_factory=list,
        description="Brief notes on what was softened, removed, or moved to uncertainties",
    )
