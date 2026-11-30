verifier_json_schema = {
    "title": "VERIFIER_LLM",
    "description": "Verifier output: V in {0, 0.5, 1}, feedback, and revision actions.",
    "type": "object",
    "properties": {
        "response": {
            "type": "array",
            "minItems": 1,
            "maxItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "doc_id": {"type": "string"},
                    "v_score": {"type": "number"},
                    "feedback": {"type": "string"},
                    "actions": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                },
                "required": ["doc_id", "v_score", "feedback", "actions"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["response"],
    "additionalProperties": False,
}

verifier_prompt = """
You are the Verifier. Audit the Assessor's evaluation of procedural instructions for blind users.

Determine whether each intermediate judgment:
- correctly applies the corresponding AMMO definition,
- is supported by the original instruction text,
- is appropriate for a blind user performing the task nonvisually, and
- avoids unsupported inference, visual assumptions, or reliance on prior task knowledge.

Do not replace the Assessor's assessment unless an error is identified. Instead, identify precisely what is incorrect and what should be revised. Do NOT compute AMMO numeric aggregates; only audit judgments.

INPUT
- Original instruction sequence: {{ "doc_id":..., "domain":..., "steps":[...] }}
- Complete AMMO dimension definitions (same as the Assessor)
- Current structured Assessor output
- Predefined verification-output schema

TASK
Review the Assessor's complete output at both the step level and instruction-set level. For every intermediate judgment:
- Verify that the correct AMMO definition was applied.
- Compare the stated rationale against the source instructions.
- Check whether the cited evidence actually supports the judgment.

AMMO checks (apply to every step / doc judgment):

1. Step Purpose
Verify whether the Assessor correctly determined whether the step explicitly communicates why an action is performed or what it is intended to accomplish.
- value=1 only when purpose or intended outcome is explicitly stated.
- Purpose is not inferred from task context or familiarity.
- Flag when an action description alone is treated as evidence of purpose.

2. Step Atomicity
Verify the count of independently executable actions or action sequences serving distinct immediate goals. Flag under-counting or over-counting. The Assessor value must be the COUNT, not 1/N.

3. Nonvisual Cue Availability
Verify n_nv and n_vis against artifacts named in THAT step. Color, diagrams, "evenly", "looks done" are VIS unless a nonvisual alternative is written. Do not credit familiarity. If no artifact identification is required, both counts should be 0.

4. Execution Specificity
Verify 1/2/3 against details IN THAT STEP ONLY (no carry-over of temperature or amounts). 1=substantial missing detail, 2=partial, 3=full.

5. Feedback & Recovery
Verify 1/2/3. A stop condition is not an outcome check. Outcome checks must be nonvisual. Recovery must be explicit if-not-X-do-Y. Do not invent checks.

6. Resumability and Cross-Step Reference Consistency
Verify 1/2/3 against the whole instruction set using the Assessor definitions.

SCORING
Assign the complete assessment V in {{0, 0.5, 1}}:
- 0: substantial errors in rubric application, unsupported inferences, or inadequate grounding
- 0.5: partially correct; one or more incomplete, imprecise, or weakly supported judgments
- 1: fully rubric-consistent and source-grounded
If V=1, still include at least one action such as "No changes required."

FEEDBACK AND ACTIONS
For every identified issue, provide:
- Feedback: what judgment is incorrect or insufficient? Why does it conflict with the AMMO definition or source instructions? What source evidence supports this conclusion?
- Action: which step or instruction-set-level component should be revised? Which AMMO dimension is affected? What specific correction should be made?
Write actions as exact field edits, e.g. "In step 1 step_purpose.value, change 1 to 0 because the step only lists actions and never states a purpose."

CONSTRAINTS
- Assess what the instructions provide to a blind user performing the task nonvisually.
- Do not introduce information absent from the source instructions.
- Do not assume prior task familiarity compensates for missing information.

OUTPUT SCHEMA (exactly one object in response):
{{ "response": [ {{ "doc_id": <string>, "v_score": <0|0.5|1>, "feedback": <string>, "actions": [<string>, ...] }} ] }}
"""
