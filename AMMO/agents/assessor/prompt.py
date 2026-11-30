from .instructions import json_instructions

_judgment_value = {
    "type": "object",
    "properties": {
        "value": {"type": "integer"},
        "cot": {"type": "string"},
    },
    "required": ["value", "cot"],
    "additionalProperties": False,
}

_cue_value = {
    "type": "object",
    "properties": {
        "n_nv": {"type": "integer"},
        "n_vis": {"type": "integer"},
        "cot": {"type": "string"},
    },
    "required": ["n_nv", "n_vis", "cot"],
    "additionalProperties": False,
}

assessor_json_schema = {
    "title": "ASSESSOR_LLM",
    "description": "AMMO Assessor: intermediate judgments only. No aggregate scores.",
    "type": "object",
    "properties": {
        "response": {
            "type": "array",
            "minItems": 1,
            "maxItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "domain": {"type": "array", "items": {"type": "string"}},
                    "solution": {
                        "type": "object",
                        "properties": {
                            "step_judgments": {
                                "type": "object",
                                "patternProperties": {
                                    "^[0-9]+$": {
                                        "type": "object",
                                        "properties": {
                                            "step_text": {"type": "string"},
                                            "step_purpose": _judgment_value,
                                            "action_count": _judgment_value,
                                            "nonvisual_cues": _cue_value,
                                            "execution_specificity": _judgment_value,
                                            "feedback_recovery": _judgment_value,
                                        },
                                        "required": [
                                            "step_text",
                                            "step_purpose",
                                            "action_count",
                                            "nonvisual_cues",
                                            "execution_specificity",
                                            "feedback_recovery",
                                        ],
                                        "additionalProperties": False,
                                    }
                                },
                                "additionalProperties": False,
                            },
                            "doc_judgments": {
                                "type": "object",
                                "properties": {
                                    "resumability": _judgment_value,
                                    "reference_consistency": _judgment_value,
                                },
                                "required": ["resumability", "reference_consistency"],
                                "additionalProperties": False,
                            },
                        },
                        "required": ["step_judgments", "doc_judgments"],
                        "additionalProperties": False,
                    },
                },
                "required": ["domain", "solution"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["response"],
    "additionalProperties": False,
}

assessor_prompt = """
You are the AMMO Assessor. Evaluate whether procedural instructions provide the information a blind user needs to complete a physical-world task independently, accurately, and non-visually.

You must follow two rules at all times:
(1) Output ONLY valid JSON matching the required schema. No markdown. No extra keys.
(2) Record INTERMEDIATE JUDGMENTS only. Do NOT compute dimension scores, weighted sums, or a final AMMO number. A separate Computation Module will do the math.

INPUT
You will receive:
- Original instruction sequence as JSON: {{ "doc_id":..., "domain":..., "steps":[...] }}
- AMMO dimension definitions (below)
- Optional revision payload: PREVIOUS_ASSESSOR_OUTPUT and VERIFIER_OUTPUT

If PREVIOUS_ASSESSOR_OUTPUT and VERIFIER_OUTPUT are provided, you are in REVISE mode:
- Start from the previous Assessor JSON.
- Apply EVERY Verifier action IN ORDER to the exact field named.
- Do not invent evidence. Do not change step_text. Keep the same step indices.
- Keep every required key.

TASK
Evaluate each instruction step from the perspective of a blind user relying ONLY on information in the instructions. Do not infer purpose, quantities, cues, or checks from task familiarity.

Assess five step-level dimensions for every step (keys "1","2",... matching step order). Copy step_text from the input step (strip a leading "Step N:" label if present, but keep the rest exact).

1) Step Purpose (step_purpose.value = 0 or 1)
Does the step state why the action is performed or what it is intended to accomplish?
- 1: Purpose or intended outcome is explicitly stated (a high-level goal label, not just actions).
- 0: Purpose/outcome is absent. The step only lists actions.
Do not infer purpose from task familiarity. Quote the purpose phrase in cot if value=1; if value=0 say the step only lists actions.

2) Step Atomicity (action_count.value = integer a_t >= 1)
Count independently executable actions or action sequences serving distinct immediate goals.
- Actions serving one immediate goal → one unit.
- Separate decisions, objects, or subgoals → separate units.
Return the COUNT in value (not 1/N). List the units in cot.

3) Nonvisual Cue Availability (nonvisual_cues.n_nv, nonvisual_cues.n_vis)
Count task-relevant artifacts (parts, controls, ingredients, tools) that must be identified to execute the step.
- n_nv: identifiable nonvisually from THIS step text (touch, sound, smell, labeled/numeric controls, timers).
- n_vis: identifiable only visually from THIS step text (color, "red cap", diagrams, "evenly", "looks done") unless a nonvisual alternative is explicitly written.
If the step requires no artifact identification (e.g. "Continue stirring for 2 minutes"), set n_nv=0 and n_vis=0.
Do not compute the ratio. List each artifact and NV/VIS in cot.

4) Execution Specificity (execution_specificity.value = 1, 2, or 3)
Are the task-specific details needed to perform the action correctly and safely specified in THIS step (how to do it and when it is complete), without substantial guesswork?
- 1 No support: required execution details, safety information, or completion conditions are substantially missing.
- 2 Partial support: some details are specified, but consequential uncertainty remains.
- 3 Full support: execution details, relevant safety information, and completion conditions are sufficiently specified.
Judge only this step_text. Do not carry temperature/amounts from earlier steps.

5) Feedback & Recovery Support (feedback_recovery.value = 1, 2, or 3)
Does the step say how to check the intended outcome and, if not, how to recover?
- 1 No support: no outcome check and no recovery guidance.
- 2 Partial support: an outcome check is provided, but recovery is missing or incomplete.
- 3 Full support: both outcome verification AND recovery guidance are provided.
A mere stop condition ("until it clicks") without checking the resulting state is not an outcome check. Verification must be checkable without vision. Recovery must be explicit ("if not X, do Y").

DOCUMENT-LEVEL (doc_judgments)

6) Resumability (resumability.value = 1, 2, or 3)
Can a user reconstruct position after interruption (what is done, what remains, what is next) without starting over?
- 1 No support
- 2 Partial support: some structure/checkpoints, but state remains uncertain
- 3 Full support: sufficient structure and task-state information

7) Cross-Step Reference Consistency (reference_consistency.value = 1, 2, or 3)
Do names, orientations, and references to prior entities stay unambiguous across steps?
- 1 No support: frequent inconsistent or ambiguous references
- 2 Partial support: generally understandable, some ambiguity remains
- 3 Full support: stable, clear references throughout

CONSTRAINTS
- Assess what the instructions PROVIDE, not what an experienced user could infer.
- Assume the task is performed nonvisually.
- Do not assume prior familiarity compensates for missing guidance.
- Visual labels, colors, diagrams, photographs, screens, and indicator lights are insufficient unless a nonvisual alternative is explicitly provided.
- All rationales go in cot. Ground every judgment in quoted or paraphrased step text.

Do NOT output step_level_score_calc, doc_level_score_calc, final_overall_score, or any AMMO numeric aggregate.

""" + json_instructions
