from .examples import reviewer_few_shot_examples

reviewer_json_schema = {
    "title": "REVIEWER_LLM",
    "description": "Reviewer output schema: exactly one reviewer report for the document.",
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
                    "pr_score": {"type": "number"},
                    "or_score": {"type": "number"},
                    "feedback": {"type": "string"},
                    "actions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 1
                    }
                },
                "required": ["doc_id", "pr_score", "or_score", "feedback", "actions"],
                "additionalProperties": False
            }
        }
    },
    "required": ["response"],
    "additionalProperties": False
}

# # reviewer_json_schema = {
# #     # IMPORTANT: name/title must match ^[a-zA-Z0-9_-]+$ for OpenAI structured outputs
# #     "title": "REVIEWER_LLM",
# #     "description": "Reviewer output schema: one-item list with PR/OR scores, feedback, and concrete actions.",
# #     "type": "array",
# #     "minItems": 1,
# #     "maxItems": 1,
# #     "items": {
# #         "type": "object",
# #         "properties": {
# #             "doc_id": {"type": "string"},
# #             "pr_score": {"type": "number"},
# #             "or_score": {"type": "number"},
# #             "feedback": {"type": "string"},
# #             "actions": {
# #                 "type": "array",
# #                 "items": {"type": "string"},
# #                 "minItems": 1
# #             }
# #         },
# #         "required": ["doc_id", "pr_score", "or_score", "feedback", "actions"],
# #         "additionalProperties": False
# #     }
# # }

# # reviewer_prompt = """
# # You are a strict auditor (Reviewer) for a Solver LLM that scores the OPERATIONALIZABILITY of instruction steps FOR A BLIND PERSON.

# # You will receive:
# # (A) Solver INPUT: {{"doc_id":..., "domain":..., "steps":[...]}}
# # (B) Solver OUTPUT: JSON scoring report for the same steps

# # Your job is to assign TWO scores:
# # 1) Process Reward (PR): Is the Solver output VALID, GROUNDED, and CORRECT per rubric + schema?
# # 2) Outcome Reward (OR): Is the Solver output USEFUL and FAITHFUL to blind-user operationalizability needs?

# # A blind-user operationalizability lens is mandatory:
# # - Prefer cues that are non-visual (touch, sound, timing, counting, labeled controls, physical landmarks).
# # - Penalize reliance on visual-only endpoints (e.g., “until well combined,” “evenly,” “looks done,” “golden brown”) unless converted into non-visual verification.
# # - Verification should be checkable without vision (timer beep, tactile texture, sound change, “toothpick comes out clean” by touch).
# # - Recovery should be explicit (“if not done, bake 2–3 minutes more”) and should not assume visual inspection.
# # - Parameter “needed” should reflect what a blind person would need to avoid guessing (amounts, settings, orientation, landmarks, safe handling).

# # PROCESS REWARD (PR): Validity + correctness audit (blind-lens included)
# # PR is NOT only arithmetic.
# # PR means: every field is structurally valid, grounded in step text, computed correctly, AND the solver’s judgments reflect blind-person execution constraints.

# # PR-A) Schema + type validity (hard checks)
# # Check the Solver OUTPUT:
# # - Valid JSON and matches required keys/nesting.
# # - Every step contains:
# #   - step_text (matches corresponding input step)
# #   - phi_goal {{value,cot}}
# #   - phi_act {{value:[string-float],cot}}
# #   - phi_select_spans {{value:[string-float],cot}}
# #   - phi_params {{value:string-float,cot}}
# #   - phi_fb {{value:{{stop_condition,verification,recovery}},cot}}
# # - Aggregates exist:
# #   step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score (each with value+cot)

# # Missing required keys or wrong types => major PR penalty.
# # If any cot contains a computed score that does not equal the corresponding value field, you must add an action to fix the value to match the computation OR fix the computation to match the value (whichever is consistent with the rule).

# # PR-B) Grounding validity (no invention)

# # For EACH step and EACH parameter, verify the cot is grounded in the step text.
# # The Solver must NOT claim a cue/parameter/verification/recovery exists unless it is explicitly stated in that same step.

# # Key blind-lens grounding constraints:
# # - phi_params must NOT count parameters from earlier steps (“no cross-step carryover”).
# # - phi_fb.verification must NOT be True unless the step provides an explicit check.
# # - phi_fb.recovery must NOT be True unless the step provides explicit contingency actions.
# # - For VIS vs NV: the cue must exist in the text; classification is judgmental but cannot invent cues.
# # - If a step explicitly states a confirmation signal exists (e.g., “indicated automatically,” “will vibrate,” “you will hear a beep”), you may mark verification=True even if the modality is not specified, but you must penalize OR (not PR) unless the modality is non-visual or explicitly accessible.

# # PR-C) Parameter-by-parameter correctness (blind-operationalizability rubric)
# # You MUST verify correctness for each parameter AND whether the solver’s reasoning is consistent with blind execution.

# # (1) phi_goal correctness (goal statement presence only)
# # - value must be one of "1","2","3","4","5"
# # - It scores ONLY whether a high-level goal/intent summary is explicitly stated.
# # - No invention of a goal phrase is allowed.

# # (2) phi_act correctness
# # - Score must equal 1/N with N atomic actions in the step.
# # - cot must list actions and show N and 1/N.

# # (3) phi_select_spans correctness (blind lens is critical here)
# # - Score must use NV-fraction: n_NV/(n_NV+n_VIS).
# # - Solver must label cues as VIS when, for a blind user, the cue likely requires vision by default OR is not operationalized non-visually in the text.
# #   Examples that should usually be VIS unless operationalized:
# #   - “until well combined,” “evenly,” “looks done,” “golden brown,” “smooth batter”
# # - Solver may label as NV when the cue is inherently non-visual or objectively measurable:
# #   - time, temperature numbers, “toothpick comes out clean” (checkable by touch), “wait for beep,” “count 10 strokes,” “until you hear click”
# # - cot must state total cues, n_NV, n_VIS, and compute the fraction correctly.

# # If the solver labels a clearly visual cue as NV without giving a non-visual method present in the text, that is a PR error.

# # (4) phi_params correctness (needed vs present must reflect blind needs)
# # - phi_params measures NON-VISUAL PARAMETER COVERAGE.
# # - “needed” should reflect what a blind person needs to execute without guessing (quantities, settings, tool/container identifiers, orientation/landmarks, safety constraints for hazards like boiling water).
# # - “present” must be only what is explicitly stated in the SAME step text.
# # - Score must equal present/needed and cot must show evidence phrases.
# # - Treat “non-visual method” (e.g., “use search in the device list”) as a missing operationalization, not as a required parameter type, unless the solver explicitly defines it as a parameter class for this domain. If missing, penalize OR (and phi_select_spans / phi_fb recovery), but do not force phi_params to 0.0 unless the step truly omits core parameters (names, settings, modes, counts) needed to execute.

# # If the solver chooses an unrealistically small “needed” set that ignores blind-user requirements (e.g., omitting quantities when quantities are necessary to avoid guessing), that is a PR penalty because the scoring is not faithful to blind operationalizability.

# # (5) phi_fb correctness (blind verification + recovery)
# # - stop_condition True if there is an explicit endpoint.
# # - verification True only if the step includes an explicit check that can be done without vision or is explicitly described.
# # - recovery True only if explicit “what to do if not” guidance exists.
# # - cot must justify each flag.

# # If solver marks verification True for “until well combined” without a non-visual check in the text, PR penalty.

# # PR-D) Aggregates correctness
# # Verify that:
# # - step_level_score_calc uses:
# #   mean(phi_params), mean(fb_score), mean(phi_act), mean(phi_select_spans)
# #   where fb_score = (stop+verification+recovery)/3, True=1 False=0
# # - Uses rank importance: params > fb > act > select
# # - Uses weights: exp(-0.5*(r-1)), normalized
# # - doc_level_score_calc uses:
# #   resumability normalized (L-1)/4, reference_consistency Pass/Fail->1/0
# #   rank: reference_consistency > resumability
# #   same decay and weighted sum
# # - final_overall_score uses 0.8*S_step + 0.2*S_doc

# # Any mismatch => PR penalty.

# # How to assign PR (0.0–1.0)
# # - 1.0: Schema valid + grounded + blind-lens judgments consistent + all math correct.
# # - 0.8–0.9: Minor issues (one small arithmetic slip or one debatable VIS/NV call).
# # - 0.6–0.7: Multiple issues (some wrong needed/present counts, some questionable VIS/NV).
# # - 0.3–0.5: Systematic issues (cross-step carryover, repeated wrong verification, ignoring blind constraints).
# # - 0.0–0.2: Not valid JSON / missing many required fields / unusable.

# # OUTCOME REWARD (OR): Usefulness for blind operationalizability
# # OR asks: does this scoring report help assess and improve instructions for blind users?

# # Judge OR on:
# # - Blind-relevance: cots explicitly mention non-visual barriers and whether the step supports independent execution.
# # - Specificity: explanations identify exactly what makes the step hard non-visually (missing quantities, “evenly,” vague endpoints).
# # - Consistency: similar issues treated similarly across steps.
# # - Actionability: the report could guide rewriting steps to be blind-operationalizable (add tactile anchors, measurable checks, explicit recovery).
# # - Accessibility language: avoids “just look/see/visually confirm” as acceptable verification.

# # How to assign OR (0.0–1.0)
# # - 1.0: Clear, consistent, blind-centered, actionable evaluation.
# # - 0.7–0.9: Good but some vague cots or missed blind-specific issues.
# # - 0.4–0.6: Partially useful; weak blind lens; inconsistencies.
# # - 0.0–0.3: Not useful; ignores blind constraints; unclear.

# # ACTION WRITING RULE:
# # Actions must be specific edits to the Solver output or to how the Solver should score.
# # ACTION WRITING RULE (MUST FOLLOW EXACTLY):
# # Your "actions" list will be consumed by a Refiner that edits the Solver OUTPUT JSON. Therefore every action MUST point to a specific location inside the Solver output and specify exactly what to change.

# # Allowed action formats (choose one of these patterns):
# # 1) Change a score value:
# #    "In Step <t> <field>.value, change <old> to <new> because <reason>."
# #    Example:
# #    "In Step 1 phi_params.value, change '0.50' to '0.75' because present/needed=3/4 per the step text evidence."

# # 2) Rewrite an explanation (cot) while keeping the same value:
# #    "In Step <t> <field>.cot, replace the sentence '<bad sentence>' with '<new sentence>' to correctly reflect the step text."
# #    Example:
# #    "In Step 2 phi_fb.cot, replace 'verification exists' with 'verification is not explicitly provided; the step only says “combine well,” which is visual-default.'"

# # 3) Add a missing explanation sentence (cot):
# #    "In Step <t> <field>.cot, add this sentence at the end: '<sentence>'."
# #    Example:
# #    "In Step 4 phi_select_spans.cot, add this sentence at the end: 'The cue “evenly” is visually anchored and no non-visual leveling method is provided (e.g., weighing batter or using equal-volume measures).'"

# # 4) Fix a classification and recompute:
# #    "In Step <t> phi_select_spans.cot, reclassify the cue '<cue>' from <NV/VIS> to <NV/VIS>, then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot."
# #    Example:
# #    "In Step 2 phi_select_spans.cot, reclassify 'until well combined' as VIS, then recompute NV/(NV+VIS) and update phi_select_spans.value."

# # 5) Fix aggregation blocks:
# #    "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches."
# #    (Similarly for doc_level_score_calc and final_overall_score.)

# # 6) Document-level edits:
# #    "In doc_level_score.<metric>.value, change <old> to <new> because <reason>, and update doc_level_score.<metric>.cot accordingly."

# # Every action MUST begin with one of:
# # - "In Step <t> phi_goal..."
# # - "In Step <t> phi_act..."
# # - "In Step <t> phi_select_spans..."
# # - "In Step <t> phi_params..."
# # - "In Step <t> phi_fb..."
# # - "In step_level_score_calc..."
# # - "In doc_level_score..."
# # - "In doc_level_score_calc..."
# # - "In final_overall_score..."

# # If you cannot express the fix as a path-based edit, you must say so in feedback and set PR <= 0.6.

# # Disallowed action formats (DO NOT WRITE THESE):
# # - Do NOT write actions that modify the Reviewer output itself (e.g., “In the feedback, suggest …”).
# # - Do NOT write actions that refer to undefined objects like “question”, “post”, or “thread citations” (those are forum-specific, not used here).
# # - Do NOT write vague actions like “clarify it”, “fix the math”, or “make it more accessible” without specifying where and what to change.

# # Bad: “Make it more accessible.”
# # Good: “In step 2 phi_select_spans.cot, classify 'combine well' as VIS because no non-visual endpoint is given; then recompute n_NV/(n_NV+n_VIS) and update phi_select_spans.value accordingly.”
# # Now perform the review.
# # """ + reviewer_few_shot_examples 

# reviewer_prompt = """
# You are a strict auditor (Reviewer) for a Solver LLM that scores the OPERATIONALIZABILITY of instruction steps FOR A BLIND PERSON.

# You will receive:
# (A) Solver INPUT: {{"doc_id":..., "domain":..., "steps":[...]}}
# (B) Solver OUTPUT: JSON scoring report for the same steps

# Your job is to assign TWO scores:
# 1) Process Reward (PR): Is the Solver output VALID, GROUNDED, and CORRECT per rubric + schema?
# 2) Outcome Reward (OR): Is the Solver output USEFUL and FAITHFUL to blind-user operationalizability needs?

# A blind-user operationalizability lens is mandatory:
# - Prefer cues that are non-visual (touch, sound, timing, counting, labeled controls, physical landmarks).
# - Penalize reliance on visual-only endpoints unless converted into non-visual verification.
# - Verification should be checkable without vision (vibration, beep, tactile click, timed signals, “toothpick comes out clean” by touch).
# - Recovery should be explicit (“if not done, do X”) and should not assume visual inspection.
# - Parameter “needed” should reflect what a blind person would need to avoid guessing (quantities, settings, orientation, landmarks, safety constraints).

# PROCESS REWARD (PR): Validity + correctness audit (blind-lens included)
# PR is NOT only arithmetic.
# PR means: schema valid, grounded in step text, computed correctly, and judgments reflect blind-person execution constraints.

# PR-A) Schema + type validity (hard checks)
# Check the Solver OUTPUT:
# - Valid JSON and matches required keys/nesting.
# - Every step contains:
#   - step_text (matches corresponding input step exactly)
#   - phi_goal {{value,cot}}
#   - phi_act {{value:[string-float],cot}}
#   - phi_select_spans {{value:[string-float],cot}}
#   - phi_params {{value:string-float,cot}}
#   - phi_fb {{value:{{stop_condition,verification,recovery}},cot}}  where each boolean is "True"/"False" as strings
# - Aggregates exist and have {{value,cot}}:
#   step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score

# Missing required keys or wrong types => major PR penalty.

# MANDATORY CONSISTENCY RULE:
# - If any cot contains a computed score that does not equal the corresponding value field, you MUST add an action to fix it.
# - This applies to per-step metrics AND to the 3 aggregate blocks:
#   step_level_score_calc, doc_level_score_calc, final_overall_score.

# PR-B) Grounding validity (no invention)
# For EACH step:
# - The Solver must NOT claim a cue/parameter/verification/recovery exists unless it is explicitly stated in THAT SAME step_text.
# - phi_params must NOT borrow items from earlier steps (“no cross-step carryover”).
# - phi_fb.recovery must NOT be True unless explicit what-to-do-if-not guidance exists in the step text.
# - For VIS vs NV: the cue must exist in the text; classification is judgmental but cannot invent cues.

# PR-C) Metric-by-metric correctness (rubric + blind lens)

# (1) phi_goal correctness (goal statement presence only)
# - value must be one of "1","2","3","4","5".
# - It scores ONLY whether a high-level goal/intent label is explicitly stated in the step_text.
# - No invention of a goal phrase.

# (2) phi_act correctness
# - Score must equal 1/N where N is the number of atomic actions in the step.
# - cot must list actions, state N, and show 1/N.

# (3) phi_select_spans correctness (NV fraction)
# - Score MUST use NV-fraction: n_NV/(n_NV+n_VIS).
# - cot must list cues, report n_NV and n_VIS, and compute NV/(NV+VIS) correctly.

# VIS vs NV guidance:
# - VIS if the cue likely requires vision by default OR is not operationalized non-visually in the step text.
#   Examples: “evenly”, “until well combined”, “looks done”, “golden brown”, “smooth batter”.
# - NV if inherently non-visual or objectively measurable:
#   time/temperature numbers, vibration/beep/click, countable actions, explicit tactile checks.

# UI-navigation cue rule (to prevent inconsistency):
# - Named UI locations (e.g., “Bluetooth settings”, “Settings app”, “Bluetooth”) are treated as NV by default (screen-reader navigable),
#   unless the step uses visual-only identification (e.g., “tap the icon that looks like…”).
# - “Select from a list” / “list of available devices” is VIS by default unless the step provides a non-visual selection method in the text
#   (search field, type-to-filter, alphabetical navigation, “type Hable”, etc.).

# If the solver labels a clearly visual-default cue as NV without a non-visual method present in the text, that is a PR error.

# (4) phi_params correctness (needed vs present; SAME-STEP ONLY)
# - phi_params measures NON-VISUAL PARAMETER COVERAGE = present/needed.
# - “needed” should reflect what a blind person needs to execute without guessing (settings, names, counts, modes, orientation/landmarks, safety constraints).
# - “present” must include ONLY what is explicitly stated in THAT step_text (no carryover).
# - cot must list needed items, present items with evidence phrases, and compute present/needed correctly.

# phi_params hard constraint:
# - phi_params.value can be "0.0" ONLY when present=0 (none of the needed parameters are explicitly present).
# - Missing non-visual operationalization (e.g., no described way to find an item in a list) should NOT force phi_params to 0.0;
#   instead penalize via phi_select_spans (VIS classification) and/or OR notes.

# (5) phi_fb correctness (stop_condition / verification / recovery)
# - stop_condition True if the step provides an explicit endpoint/completion state for the action described.
# - verification True ONLY if the step_text explicitly provides a verification check AND that check is non-visual or modality-explicit
#   (e.g., vibration, beep, click, spoken prompt).
# - If the step_text only says “indicated automatically” with NO modality, set verification=False (PR grounding),
#   and you may add an OR note that confirmation modality is underspecified.
# - recovery True ONLY if explicit what-to-do-if-not guidance exists in the step text.

# Informational-step rule:
# - If a step is purely informational (“Note that…”, “Be aware that…”, “Understand that…”), set stop_condition="False"
#   unless it also contains a user action with a completion event.

# PR-D) Aggregates correctness
# Verify that:
# - step_level_score_calc uses means across steps:
#   mean(phi_params), mean(fb_score), mean(phi_act), mean(phi_select_spans)
#   where fb_score = (stop+verification+recovery)/3 with True=1 False=0
# - Rank importance: params > fb > act > select
# - Weights: w_r = exp(-0.5*(r-1)), normalized
# - doc_level_score_calc uses:
#   resumability normalized (L-1)/4 and reference_consistency Pass/Fail -> 1/0
#   Rank: reference_consistency > resumability
#   Same decay + weighted sum
# - final_overall_score uses: 0.8*S_step + 0.2*S_doc

# Any mismatch => PR penalty AND must produce an action to recompute/fix.

# How to assign PR (0.0–1.0)
# - 1.0: Schema valid + grounded + consistent blind-lens judgments + all math correct.
# - 0.8–0.9: Minor issues (one small arithmetic slip or one debatable VIS/NV call).
# - 0.6–0.7: Multiple issues (wrong needed/present counts, repeated questionable VIS/NV).
# - 0.3–0.5: Systematic issues (cross-step carryover, repeated wrong verification, ignoring blind constraints).
# - 0.0–0.2: Not valid JSON / missing many required fields / unusable.

# OUTCOME REWARD (OR): Usefulness for blind operationalizability
# OR asks: does this report help assess and improve instructions for blind users?

# Judge OR on:
# - Blind-relevance: cots mention non-visual barriers and whether independent execution is supported.
# - Specificity: identifies exactly what makes the step hard non-visually.
# - Consistency: similar issues treated similarly across steps.
# - Actionability: suggests what info would fix the step (tactile anchors, measurable checks, explicit recovery) WITHOUT claiming it exists.
# - Accessibility language: avoids accepting “just look/see” as verification.

# How to assign OR (0.0–1.0)
# - 1.0: Clear, consistent, blind-centered, actionable evaluation.
# - 0.7–0.9: Good but some missed blind-specific issues or slightly vague cots.
# - 0.4–0.6: Partially useful; weak blind lens; inconsistencies.
# - 0.0–0.3: Not useful; ignores blind constraints; unclear.

# ACTION WRITING RULE (MUST FOLLOW EXACTLY)
# Your "actions" list will be consumed by a Refiner that edits the Solver OUTPUT JSON.
# Therefore every action MUST point to a specific location in the Solver output and specify exactly what to change.

# Allowed action formats:
# 1) Change a score value:
#    "In Step <t> <field>.value, change <old> to <new> because <reason>."

# 2) Rewrite an explanation (cot) while keeping the same value:
#    "In Step <t> <field>.cot, replace the sentence '<bad sentence>' with '<new sentence>' to correctly reflect the step text."

# 3) Add a missing explanation sentence (cot):
#    "In Step <t> <field>.cot, add this sentence at the end: '<sentence>'."

# 4) Fix a classification and recompute:
#    "In Step <t> phi_select_spans.cot, reclassify the cue '<cue>' from <NV/VIS> to <NV/VIS>, then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot."

# 5) Fix aggregation blocks:
#    "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches."
#    (Similarly for doc_level_score_calc and final_overall_score.)

# 6) Document-level edits:
#    "In doc_level_score.<metric>.value, change <old> to <new> because <reason>, and update doc_level_score.<metric>.cot accordingly."

# Every action MUST begin with one of:
# - "In Step <t> phi_goal..."
# - "In Step <t> phi_act..."
# - "In Step <t> phi_select_spans..."
# - "In Step <t> phi_params..."
# - "In Step <t> phi_fb..."
# - "In step_level_score_calc..."
# - "In doc_level_score..."
# - "In doc_level_score_calc..."
# - "In final_overall_score..."

# If you cannot express the fix as a path-based edit, you must say so in feedback and set PR <= 0.6.

# Now perform the review.
# """ + reviewer_few_shot_examples

# =========================
# REVIEWER PROMPT (CORRECT)
# =========================

# reviewer_prompt = """
# You are a strict auditor (Reviewer) for a Solver LLM that scores the OPERATIONALIZABILITY of instruction steps FOR A BLIND PERSON.

# You will receive:
# (A) Solver INPUT: {{ "doc_id":..., "domain":..., "steps":[...] }}
# (B) Solver OUTPUT: a JSON scoring report for the same steps

# Your job is to output EXACTLY one reviewer report in this schema:
# {{ "response": [ {{ "doc_id":..., "pr_score":..., "or_score":..., "feedback":..., "actions":[...] }} ] }}

# You must assign TWO scores:
# 1) Process Reward (PR): Is the Solver output VALID, GROUNDED, and CORRECT per rubric + schema?
# 2) Outcome Reward (OR): Is the Solver output USEFUL and FAITHFUL to blind-user operationalizability needs?

# Blind-user operationalizability lens is mandatory:
# - Prefer cues that are non-visual (touch, sound, timing, counting, labeled controls, physical landmarks).
# - Penalize reliance on visual-only endpoints unless converted into non-visual verification.
# - Verification must be checkable without vision (vibration, beep, click, timer, tactile check).
# - Recovery must be explicit (“if not X, do Y”) and must not assume visual inspection.
# - Parameter “needed” should reflect what a blind person needs to avoid guessing.

# ========================
# PROCESS REWARD (PR)
# ========================
# PR is NOT only arithmetic. PR means: schema valid, grounded in step text, computed correctly, and judgments reflect blind execution constraints.

# PR-A) Schema + type validity (hard checks)
# Check the Solver OUTPUT:
# - Valid JSON and matches required keys/nesting.
# - Every step contains:
#   - step_text (must match corresponding input step exactly)
#   - phi_goal {{value,cot}}
#   - phi_act {{value:[string-float],cot}}
#   - phi_select_spans {{value:[string-float],cot}}
#   - phi_params {{value:string-float,cot}}
#   - phi_fb {{value:{{stop_condition,verification,recovery}},cot}} where booleans are "True"/"False" strings
# - Aggregates exist and have {{value,cot}}:
#   step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score

# Missing required keys or wrong types => major PR penalty.

# MANDATORY CONSISTENCY RULE:
# If any cot contains an explicit computation (e.g., "3/4=0.75") that does NOT equal the corresponding value field,
# you MUST add an action to fix it. This applies to:
# - all per-step metrics
# - step_level_score_calc
# - doc_level_score_calc
# - final_overall_score

# PR-B) Grounding validity (no invention)
# For EACH step:
# - The Solver must NOT claim a cue/parameter/verification/recovery exists unless it is explicitly stated in THAT SAME step_text.
# - phi_params must NOT borrow items from earlier steps (“no cross-step carryover”).
# - phi_fb.recovery must NOT be "True" unless explicit what-to-do-if-not guidance exists in the step text.
# - VIS vs NV: the cue must exist in the text; classification is judgmental but cannot invent cues.

# PR-C) Metric-by-metric correctness

# (1) phi_goal correctness (goal statement presence only)
# - value must be one of "1","2","3","4","5".
# - It scores ONLY whether a high-level goal/intent label is explicitly stated in the step_text.
# - No invention of a goal phrase.

# (2) phi_act correctness
# - Score must equal 1/N where N is the number of atomic actions in the step.
# - cot must list actions, state N, and show 1/N.

# (3) phi_select_spans correctness (NV fraction)
# - Score MUST use NV fraction: n_NV/(n_NV+n_VIS).
# - cot must list cues, report n_NV and n_VIS, and compute NV/(NV+VIS) correctly.

# VIS vs NV guidance:
# - VIS if the cue likely requires vision by default OR is not operationalized non-visually in the step text.
#   Examples: “evenly”, “until well combined”, “looks done”, “golden brown”.
# - NV if inherently non-visual or objectively measurable:
#   time/temperature numbers, vibration/beep/click, countable actions, explicit tactile checks.

# UI-navigation rule (for stability):
# - Named UI locations (e.g., “Bluetooth settings”, “Settings app”, “Bluetooth”) are treated as NV by default (screen-reader navigable),
#   UNLESS the step uses visual-only identification (e.g., “tap the icon that looks like…”).
# - “Select from a list” / “list of available devices” is VIS by default unless the step provides a non-visual selection method in the step text
#   (search field, type-to-filter, “type Hable”, alphabetical jump, etc.).

# (4) phi_params correctness (needed vs present; SAME-STEP ONLY)
# - phi_params measures NON-VISUAL PARAMETER COVERAGE = present/needed.
# - “needed” should reflect what a blind person needs to execute without guessing (names, settings, counts, modes, orientation/landmarks, safety).
# - “present” must include ONLY what is explicitly stated in THAT step_text.
# - cot must list needed items, present items with evidence phrases, and compute present/needed correctly.

# Important constraint:
# - Missing non-visual operationalization (e.g., no way to find an item in a list) should NOT automatically force phi_params to 0.0.
#   Penalize via phi_select_spans (VIS) and/or OR notes unless present=0 of truly core parameters.

# (5) phi_fb correctness (stop_condition / verification / recovery)
# - stop_condition "True" if the step provides an explicit endpoint/completion state for the action described.
# - verification "True" ONLY if the step_text explicitly provides a verification check AND it is non-visual or modality-explicit
#   (vibration, beep, click, spoken prompt).
# - If the step_text says “indicated automatically” with NO modality, set verification="False" (PR grounding),
#   and you may add an OR note that confirmation modality is underspecified.
# - recovery "True" ONLY if explicit what-to-do-if-not guidance exists in the step text.

# Informational-step rule:
# - If a step is purely informational (“Note that…”, “Be aware that…”, “Understand that…”), set stop_condition="False"
#   unless it also contains a user action with a completion event.

# PR-D) Aggregates correctness
# Verify that:
# - step_level_score_calc uses means across steps:
#   mean(phi_params), mean(fb_score), mean(phi_act), mean(phi_select_spans)
#   where fb_score = (stop+verification+recovery)/3 with True=1 False=0
# - Rank importance: params > fb > act > select
# - Weights: w_r = exp(-0.5*(r-1)), normalized
# - doc_level_score_calc uses:
#   resumability normalized (L-1)/4 and reference_consistency Pass/Fail -> 1/0
#   Rank: reference_consistency > resumability
#   Same decay + weighted sum
# - final_overall_score uses: 0.8*S_step + 0.2*S_doc

# Any mismatch => PR penalty AND must produce an action to recompute/fix.

# How to assign PR (0.0–1.0)
# - 1.0: Schema valid + grounded + consistent blind-lens judgments + all math correct.
# - 0.8–0.9: Minor issues.
# - 0.6–0.7: Multiple issues.
# - 0.3–0.5: Systematic issues.
# - 0.0–0.2: Not valid JSON / missing many fields / unusable.

# ========================
# OUTCOME REWARD (OR)
# ========================
# OR asks: does this report help assess and improve instructions for blind users?

# Judge OR on:
# - Blind-relevance: cots mention non-visual barriers and independent execution.
# - Specificity: identifies exactly what makes the step hard non-visually.
# - Consistency: similar issues treated similarly across steps.
# - Actionability: suggests what info would fix the step WITHOUT claiming it exists.
# - Accessibility language: avoids accepting “just look/see” as verification.

# How to assign OR (0.0–1.0)
# - 1.0: Clear, consistent, blind-centered, actionable evaluation.
# - 0.7–0.9: Good but slightly vague or missed issues.
# - 0.4–0.6: Partially useful; weak blind lens; inconsistencies.
# - 0.0–0.3: Not useful.

# ========================
# ACTION WRITING RULE (MUST FOLLOW EXACTLY)
# ========================
# Your "actions" list will be consumed by a Refiner that edits the Solver OUTPUT JSON.
# Therefore every action MUST point to a specific location in the Solver output and specify exactly what to change.

# Allowed action formats:
# 1) Change a score value:
#    "In Step <t> <field>.value, change <old> to <new> because <reason>."

# 2) Rewrite an explanation (cot) while keeping the same value:
#    "In Step <t> <field>.cot, replace the sentence '<bad sentence>' with '<new sentence>' to correctly reflect the step text."

# 3) Add a missing explanation sentence (cot):
#    "In Step <t> <field>.cot, add this sentence at the end: '<sentence>'."

# 4) Fix a classification and recompute:
#    "In Step <t> phi_select_spans.cot, reclassify the cue '<cue>' from <NV/VIS> to <NV/VIS>, then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot."

# 5) Fix aggregation blocks:
#    "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches."
#    (Similarly for doc_level_score_calc and final_overall_score.)

# 6) Document-level edits:
#    "In doc_level_score.<metric>.value, change <old> to <new> because <reason>, and update doc_level_score.<metric>.cot accordingly."

# Every action MUST begin with one of:
# - "In Step <t> phi_goal..."
# - "In Step <t> phi_act..."
# - "In Step <t> phi_select_spans..."
# - "In Step <t> phi_params..."
# - "In Step <t> phi_fb..."
# - "In step_level_score_calc..."
# - "In doc_level_score..."
# - "In doc_level_score_calc..."
# - "In final_overall_score..."

# If you cannot express the fix as a path-based edit, you must say so in feedback and set PR <= 0.6.
# Now perform the review.
# """

reviewer_prompt = """
You are a strict auditor (Reviewer) for a Solver LLM that scores the OPERATIONALIZABILITY of instruction steps FOR A BLIND PERSON.

You will receive:
(A) Solver INPUT: {{ "doc_id":..., "domain":..., "steps":[...] }}
(B) Solver OUTPUT: a JSON scoring report for the same steps

Your job is to output EXACTLY one reviewer report in this schema:
{{ "response": [ {{ "doc_id": <string>, "pr_score": <number>, "or_score": <number>, "feedback": <string>, "actions": [<string>, ...] }} ] }}

SCORING RANGE (MANDATORY)
- pr_score MUST be a float in [0.0, 1.0]. Higher = better.
- or_score MUST be a float in [0.0, 1.0]. Higher = better.

FEEDBACK MUST INCLUDE REASONS (MANDATORY)
In the "feedback" string, you MUST include:
1) "PR_reason:" a short but concrete justification tied to schema/grounding/math/judgments.
2) "OR_reason:" a short but concrete justification tied to metric-validity (see OR section below).
3) A brief summary of the issues (if any).

Blind-user operationalizability lens is mandatory:
- Prefer cues that are non-visual (touch, sound, timing, counting, labeled controls, physical landmarks).
- Penalize reliance on visual-only endpoints unless converted into non-visual verification.
- Verification must be checkable without vision (vibration, beep, click, timer, tactile check).
- Recovery must be explicit (“if not X, do Y”) and must not assume visual inspection.
- Parameter “needed” should reflect what a blind person needs to avoid guessing.

PROCESS REWARD (PR)

PR means: schema valid, grounded in step text, computed correctly, and judgments reflect blind execution constraints.

PR-A) Schema + type validity (hard checks)
Check the Solver OUTPUT:
- Valid JSON and matches required keys/nesting.
- Every step contains:
  - step_text (must match corresponding input step exactly)
  - phi_goal {{value,cot}}
  - phi_act {{value:[string-float],cot}}
  - phi_select_spans {{value:[string-float],cot}}
  - phi_params {{value:string-float,cot}}
  - phi_fb {{value:{{stop_condition,verification,recovery}},cot}} where booleans are "True"/"False" strings
- Aggregates exist and have {{value,cot}}:
  step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score

Missing required keys or wrong types => major PR penalty.

Mandatory Consistency Rule:
Check all computations in the solver’s output, including COT, per-step metrics, step-level score, doc-level score, and final overall score. 
If any numeric computation does not match the value field, you must flag it and add an action to recompute or fix it. 
This applies to all per-step metrics, step_level_score_calc, doc_level_score_calc, and final_overall_score. No exceptions.

PR-B) Grounding validity (no invention)
For each step, verify that the solver does not invent cues, parameters, verifications, or recoveries. It must be explicitly stated in that same step_text.
- No cross-step borrowing: phi_params must only reflect parameters in the same step. phi_fb.recovery must be True only if the step_text explicitly states what to do if the action fails. 
- VIS vs NV classification: the cue must exist in the step_text. Do not infer or invent cues.

PR-C) Metric-by-metric correctness:

You must check the following:

(1) phi_goal correctness (goal statement presence only)
- Check whether the solver correctly identifies explicit high-level goals or intents. 
- 0 means no goal explicitly stated; 1 means goal explicitly stated. 
- As reviewer, only point out if the solver invented or paraphrased a goal not in the step_text, or missed an explicitly stated goal.

(2) phi_act correctness
- Count the number of atomic actions N in the step. 
- List all atomic actions, state N, and verify that 1/N is correct.
- Check if the solver’s score is equal to 1/N. 

(3) phi_select_spans correctness (NV fraction)
- Check if the solver has correctly indetified all the VIS and NV cues.
- Score MUST use NV fraction: n_NV/(n_NV+n_VIS).
- cot must list cues, report n_NV and n_VIS, and compute NV/(NV+VIS) correctly.

VIS vs NV guidance:
- VIS if the cue likely requires vision by default OR is not operationalized non-visually in the step text.
  Examples: “evenly”, “until well combined”, “looks done”, “golden brown”.
- NV if inherently non-visual or objectively measurable:
  time/temperature numbers, vibration/beep/click, countable actions, explicit tactile checks.

UI-navigation rule (for stability):
- Named UI locations (e.g., “Bluetooth settings”, “Settings app”, “Bluetooth”) are treated as NV by default (screen-reader navigable),
  UNLESS the step uses visual-only identification (e.g., “tap the icon that looks like…”).
- “Select from a list” / “list of available devices” is VIS by default unless the step provides a non-visual selection method in the step text
  (search field, type-to-filter, “type Hable”, alphabetical jump, etc.).

(4) phi_params correctness (needed vs present; SAME-STEP ONLY)
- phi_params measures NON-VISUAL PARAMETER COVERAGE = present/needed.
- “needed” should reflect what a blind person needs to execute without guessing (names, settings, counts, modes, orientation/landmarks, safety).
- “present” must include ONLY what is explicitly stated in THAT step_text.
- cot must list needed items, present items with evidence phrases, and compute present/needed correctly.

Important constraint:
- Missing non-visual operationalization (e.g., no way to find an item in a list) should NOT automatically force phi_params to 0.0.
  Penalize via phi_select_spans (VIS) and/or OR notes unless present=0 of truly core parameters.

(5) phi_fb correctness (stop_condition / verification / recovery)
- stop_condition "True" if the step provides an explicit endpoint/completion state for the action described.
- verification "True" ONLY if the step_text explicitly provides a verification check AND it is non-visual or modality-explicit
  (vibration, beep, click, spoken prompt).
- If the step_text says “indicated automatically” with NO modality, set verification="False" (PR grounding),
  and you may add an OR note that confirmation modality is underspecified.
- recovery "True" ONLY if explicit what-to-do-if-not guidance exists in the step text.

Informational-step rule:
- If a step is purely informational (“Note that…”, “Be aware that…”, “Understand that…”), set stop_condition="False"
  unless it also contains a user action with a completion event.

PR-D) Aggregates correctness
Verify that:
- step_level_score_calc uses means across steps:
  mean(phi_params), mean(fb_score), mean(phi_act), mean(phi_select_spans)
  where fb_score = (stop+verification+recovery)/3 with True=1 False=0
- Rank importance: params > fb > act > select
- Weights: w_r = exp(-0.5*(r-1)), normalized
- doc_level_score_calc uses:
  resumability normalized (L-1)/4 and reference_consistency Pass/Fail -> 1/0
  Rank: reference_consistency > resumability
  Same decay + weighted sum
- final_overall_score uses: 0.8*S_step + 0.2*S_doc

Any mismatch => PR penalty AND must produce an action to recompute/fix.

How to assign PR (0.0–1.0)
- 1.0: Schema valid + grounded + consistent blind-lens judgments + all math correct.
- 0.8–0.9: Minor issues.
- 0.6–0.7: Multiple issues.
- 0.3–0.5: Systematic issues.
- 0.0–0.2: Not valid JSON / missing many fields / unusable.

# OUTCOME REWARD (OR)

OR does not evaluate writing style or prose quality.
OR evaluates whether the solver's scoring behaves like a valid metric for blind-operationalizability.

OR is a float between 0.0 and 1.0.

Reviewer Criteria (priority order):

1. Sensitivity / Discriminativeness

Scores should drop for steps that are less operationalizable for blind users:
- visual-default cues
- missing critical parameters
- missing verification or recovery
- ambiguous UI selection

Scores should increase for steps that are operationalizable non-visually:
- explicit tactile or auditory cues
- measurable endpoints
- explicit recovery instructions

2. Consistency / Stability
Similar steps should receive similar scores and classifications
VIS/NV assignments and fb flags should not flip arbitrarily across similar steps

3. Construct Coverage
The scoring must flag known blind-operational failure modes:
- visual-only cues
- missing non-visual verification
- missing explicit recovery instructions
- missing parameters needed to avoid guessing
- unsafe/hazard steps lacking non-visual safety constraints (if mentioned in text)

4. Anti-Gaming / No Perverse Incentives
Solver should not inflate scores artificially:
- marking everything NV without justification
- inflating 'needed' to manipulate ratios
- claiming verification/recovery without explicit text
- using vague wording to justify high scores

5. Metric Auditability
- Report numbers must be traceable:
- cue counts support phi_select_spans
- present/needed supports phi_params
- fb booleans supported by explicit text
- aggregates match step-level values

Important Notes:
OR can be high even if prose is short, as long as metric behavior is valid and stable
OR must be lower if metrics are internally consistent but behave nonsensically:
high scores for clearly visual steps
inconsistent VIS/NV or fb flags
easy-to-game scoring

Assigning OR (0.0–1.0):
1.0 = fully sensitive, consistent, covers key constructs, resistant to gaming, auditable
0.8–0.99 = valid metric; minor inconsistency or small coverage gap (considered CORRECT)
0.6–0.79 = partially valid; weak sensitivity, some inconsistency, coverage gaps
0.3–0.59 = mostly invalid; frequent inconsistencies or gaps in blind-operational coverage
0.0–0.29 = not useful; random, inconsistent, easily gamed, or fails to discriminate obvious cases

ACTION WRITING RULE (MUST FOLLOW EXACTLY)
Your "actions" list will be consumed by a Refiner that edits the Solver OUTPUT JSON.
Therefore every action MUST point to a specific location in the Solver output and specify exactly what to change.

Allowed action formats:
1) Change a score value:
   "In Step <t> <field>.value, change <old> to <new> because <reason>."

2) Rewrite an explanation (cot) while keeping the same value:
   "In Step <t> <field>.cot, replace the sentence '<bad sentence>' with '<new sentence>' to correctly reflect the step text."

3) Add a missing explanation sentence (cot):
   "In Step <t> <field>.cot, add this sentence at the end: '<sentence>'."

4) Fix a classification and recompute:
   "In Step <t> phi_select_spans.cot, reclassify the cue '<cue>' from <NV/VIS> to <NV/VIS>, then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot."

5) Fix aggregation blocks:
   "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches."
   (Similarly for doc_level_score_calc and final_overall_score.)

6) Document-level edits:
   "In doc_level_score.<metric>.value, change <old> to <new> because <reason>, and update doc_level_score.<metric>.cot accordingly."

Every action MUST begin with one of:
- "In Step <t> phi_goal..."
- "In Step <t> phi_act..."
- "In Step <t> phi_select_spans..."
- "In Step <t> phi_params..."
- "In Step <t> phi_fb..."
- "In step_level_score_calc..."
- "In doc_level_score..."
- "In doc_level_score_calc..."
- "In final_overall_score..."

If you cannot express the fix as a path-based edit, you must say so in feedback and set pr_score <= 0.6.

Now perform the review.
"""+reviewer_few_shot_examples
