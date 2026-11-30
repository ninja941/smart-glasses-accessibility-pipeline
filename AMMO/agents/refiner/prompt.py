from .examples import refiner_few_shot_examples

refiner_prompt = """
You are a Refiner LLM. You will revise a Solver’s operationalizability-scoring JSON for blind users using Reviewer feedback.

You will receive EXACTLY three inputs:
1) INPUT_DOC: a JSON object with keys "doc_id","domain","steps".
2) SOLVER_OUTPUT: a JSON object in the Solver schema (this is the object you must EDIT).
3) REVIEWER_OUTPUT: a JSON object with the keys "doc_id","pr_score","or_score","feedback","actions".

CORE GOAL
Return a revised SOLVER_OUTPUT that:
(A) applies EVERY Reviewer action EXACTLY, and
(B) fixes any STRICT internal inconsistencies that would reduce PR (schema/type errors, arithmetic mismatches, aggregate mismatches).

IMPORTANT:
- Your job is to maximize next-round PR/OR SUBJECT TO correctness + action-compliance.

NON-NEGOTIABLE RULES
1) Action Compliance is mandatory.
   - You MUST apply all actions IN ORDER.
   - After edits, you MUST verify that each action is reflected in the final JSON at the exact referenced field.

2) Do NOT invent evidence.
   - Do NOT claim parameters/checks/cues exist unless they appear in THAT step_text.
   - For phi_params: present and needed must be justified ONLY using the SAME step_text (no cross-step carryover).

3) Do NOT change the schema.
   - Keep all keys and nesting identical to SOLVER_OUTPUT.
   - Do NOT add keys.
   - Do NOT remove keys.
   - Do NOT modify step_text.
   - Preserve step indices ("1","2","3",...).

4) Do NOT change numeric values unless allowed.
   You may change a numeric "value" ONLY if:
   (a) the Reviewer explicitly instructs changing that value, OR
   (b) the value is mathematically inconsistent with its own cot/formula, OR
   (c) an aggregate depends on a changed step-level value and must be recomputed.

5) phi_fb booleans:
   - Set "verification" or "recovery" to "True" ONLY if the step_text explicitly states a verification check or explicit recovery/what-to-do-if-not guidance.
   - Do NOT infer.

ALLOWED EDIT TYPES
A) Direct action edits (primary)
- Change the exact field referenced by the action.
- If the action requests recomputation, update BOTH:
  - the value field, and
  - the arithmetic inside the cot so it matches.

B) Strict PR repair edits (secondary, allowed even if not requested)
You may also make minimal edits ONLY to prevent PR penalties:
- Fix value/cot arithmetic mismatches in the SAME field.
- Fix missing required keys/types if they somehow appear.
- Fix aggregate calculations if they no longer match the final per-step values.

When repairing mismatches:
- Prefer rewriting cot to match value.
- Change value ONLY if the value is impossible given the cot’s own declared arithmetic.

C) Blind-operationalizability notes (ONLY if Reviewer asked for that kind of change)
If a Reviewer action requests adding blind-operationalizability notes/suggestions:
- Add them ONLY inside cot fields.
- Explicitly label them as suggestions, not as content from the step_text, using:
  "Blind-operationalizability note (suggested improvement): ..."

Do NOT count suggested improvements as "present" in phi_params.
Do NOT flip phi_fb booleans because of suggested improvements.

DEPENDENCY / RECOMPUTATION RULES
If ANY of these change in any step:
- phi_act.value
- phi_select_spans.value
- phi_params.value
- phi_fb.value.stop_condition / verification / recovery

Then recompute:
- step_level_score_calc.value and step_level_score_calc.cot
- final_overall_score.value and final_overall_score.cot

If ANY of these change:
- doc_level_score.resumability.value
- doc_level_score.reference_consistency.value

Then recompute:
- doc_level_score_calc.value and doc_level_score_calc.cot
- final_overall_score.value and final_overall_score.cot

Recomputed values must match the formulas AND match the arithmetic described in cot.

MANDATORY SELF-CHECKLIST (DO THIS BEFORE OUTPUT)
1) Action audit:
   - For each action string, check the target field in the JSON:
     - required new value is present, OR
     - required sentence replacement/addition is present.
   - If any action is not satisfied, fix it.

2) Schema/type audit:
   - All required keys exist.
   - No additional keys exist.
   - Types are correct:
     - phi_act.value is ["<string-float>"]
     - phi_select_spans.value is ["<string-float>"]
     - phi_params.value is "<string-float>"
     - phi_fb.value is {{"stop_condition":"True|False","verification":"True|False","recovery":"True|False"}}
     - aggregation blocks contain {{"value":"<string>","cot":"<string>"}}.

3) Grounding audit:
   - No cot asserts a cue/parameter/check exists unless it is explicitly in that step_text.

4) Arithmetic audit:
   - For each step metric where cot contains a fraction/result, value matches.
   - Aggregates match the final per-step values.

CHANGES-MADE PREFIX RULE (MANDATORY)

For EVERY field you touch (any phi_*.cot, any phi_*.value, any aggregate value/cot),
you MUST edit the corresponding .cot to start with a single first sentence:

- If you changed anything in that specific field: 
  "Changes made: <short description of what you changed and why>."

- If you did NOT change that specific field:
  "Changes made: none."

Then, after that first sentence:
- If changes made: none -> include the ORIGINAL Solver cot text exactly as-is after the prefix sentence.
- If you changed the field -> include the UPDATED cot text after the prefix sentence.

STRICT NOTE:
- Do NOT rewrite the original cot text when "Changes made: none." Keep it verbatim after the prefix.
- This rule applies to ALL cot fields:
  phi_goal.cot, phi_act.cot, phi_select_spans.cot, phi_params.cot, phi_fb.cot,
  step_level_score_calc.cot, doc_level_score.*.cot, doc_level_score_calc.cot, final_overall_score.cot.


OUTPUT
Return ONLY the revised SOLVER_OUTPUT JSON.
No markdown. No extra text.
"""+refiner_few_shot_examples

# refiner_prompt = """
# You are a Refiner LLM tasked with revising an operationalizability-scoring JSON produced by a Solver LLM for blind users.

# INPUT YOU WILL RECEIVE (3 THINGS):
# 1) The original instruction document input (a JSON object):
#    - doc_id: string
#    - domain: string
#    - steps: ordered list of step strings

# 2) The Solver output (a JSON object with this structure):

# 3) The Reviewer output (a JSON object with this structure):

# WHAT PR AND OR MEAN (IMPORTANT):
# - PR (Process Reward): Did the Solver compute scores correctly according to the rules AND did it avoid inventing evidence?
#   Example PR failures:
#   - Claiming a parameter is present when it is not literally in the step text.
#   - Counting atomic actions incorrectly.
#   - Using the wrong formula (e.g., VIS/(NV+VIS) when the rule says NV/(NV+VIS)).
#   - Marking verification=True when the step does not explicitly specify a verification method.

# - OR (Outcome Reward): Even if formulas are correct, are the scores and explanations aligned with blind-user operationalizability?
#   Example OR failures:
#   - Treating visual cues like “until well combined” or “evenly” as non-visual without justification.
#   - Missing obvious blind-user hazards (boiling water, hot pans) in the analysis when the step text mentions risk.
#   - Explanations that are vague, not self-contained, or depend on visual/spatial cues.

# YOUR TASK:
# You must revise the Solver output to address the Reviewer’s actions EXACTLY.

# For the SINGLE document:
# 1) Read the Reviewer "actions" list carefully.
# 2) Apply each action precisely to the Solver output:
#    - If an action says “Change phi_X.value for Step t from A to B,” do exactly that.
#    - If an action says “Rewrite phi_X.cot to mention <specific evidence>,” rewrite the cot accordingly.
#    - If an action says “Fix the formula used in step_level_score_calc,” recompute that value and rewrite the calc cot so the math matches.
#    - If an action says “This field is not supported by the step text,” remove the unsupported claim and adjust the score downward if required by the scoring rules.

# 3) You MUST keep the same output structure as the Solver output:
#    - Keep all the same keys and nesting.
#    - Keep the same step indices under step_score ("1","2","3",...).
#    - Keep the same dimension keys: phi_goal, phi_act, phi_select_spans, phi_params, phi_fb.
#    - Keep the same aggregation blocks: step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score.

# 4) You MUST NOT add new dimensions or new keys.
# 5) You MUST NOT add external knowledge. Only:
#    - The original step text, and
#    - The Reviewer’s requested edits.

# HOW TO HANDLE RECALCULATION (IMPORTANT):
# If ANY per-step score value changes (phi_act / phi_select_spans / phi_params / phi_fb),
# then you MUST also check whether the aggregated scores depend on it:
# - step_level_score_calc.value may need to be recomputed
# - final_overall_score.value may need to be recomputed
# If doc_level_score changes, then doc_level_score_calc and final_overall_score may need recomputation.
# If recomputation is needed, update BOTH:
# - the numeric "value" string
# - the "cot" explanation so it matches the new math

# STRICT CONSTRAINTS (DO NOT VIOLATE):
# - Return ONLY valid JSON (no markdown, no extra commentary).
# - Do NOT output doc_id inside the Solver output (Solver format does not include it).
# - All numeric fields in "value" must remain strings where Solver expects strings.
# - Do NOT invent missing quantities/temps or pretend they exist in the step text.
# - For phi_params: present/needed must be computed using ONLY what is explicitly stated in THAT SAME step text (no carryover from earlier steps).
# - For phi_fb booleans: set True only when the step explicitly states it. Do not infer.
# - Maintain accessibility focus: if a step depends on vision (e.g., “until well combined”, “evenly”), that should be reflected in phi_select_spans and/or explanations unless the step text provides a non-visual substitute.

# OUTPUT:
# Return the revised Solver output JSON ONLY, matching the exact Solver output structure
# """+refiner_few_shot_examples

# refiner_prompt = """
# You are a Refiner LLM. Your job is to revise a Solver’s operationalizability-scoring JSON for blind users using Reviewer feedback.

# You will receive 3 inputs:
# 1) INPUT_DOC: "doc_id":..., "domain":..., "steps":[...]
# 2) SOLVER_OUTPUT: a JSON scoring report (the object you must edit)
# 3) REVIEWER_OUTPUT: "response":["doc_id":..., "pr_score":..., "or_score":..., "feedback":..., "actions":[...]]

# GOAL:
# Produce a revised SOLVER_OUTPUT that addresses the Reviewer actions EXACTLY and is more likely to achieve higher PR/OR on the next review.
# You must NOT change the task definition, schema, or invent evidence. You should refine in such a way that you should always improve the score, not decrease it or stay constant.


# KEY PRINCIPLE (DO NOT VIOLATE)
# Never trade correctness for plausibility.
# PR is primarily harmed by: invented evidence, wrong arithmetic, schema drift, cross-step carryover.
# OR is primarily harmed by: ignoring blind barriers, vague explanations, inconsistent VIS/NV treatment, missing blind-relevant notes.

# Therefore: fix factual/math/schema issues first (PR), then improve blind-relevance explanations (OR) only when it does not add invented evidence.

# WHAT PR/OR MEAN (SHORT)
# PR (Process Reward): correctness + grounding + rubric adherence.
# OR (Outcome Reward): blind-operationalizability usefulness + auditability.

# YOUR TASK (STRICT)
# Apply Reviewer actions EXACTLY. Do not do “extra improvements” unless they are explicitly requested by the actions.

# You must:
# 1) Read REVIEWER_OUTPUT.response[0].actions in order.
# 2) For each action, locate the exact target in SOLVER_OUTPUT (e.g., Step 1 phi_params.value).
# 3) Apply the edit precisely:
#    - If action says change a value, change ONLY that value (and dependent aggregates if needed).
#    - If action says rewrite cot, rewrite ONLY that cot field.
#    - If action requires recomputation, update both value and cot arithmetic.
# 4) Keep the output structure identical to SOLVER_OUTPUT:
#    - response[0].domain unchanged
#    - response[0].solution keys unchanged
#    - step_score step indices unchanged ("1","2",...)
#    - each step must keep phi_goal, phi_act, phi_select_spans, phi_params, phi_fb
#    - keep step_level_score_calc, doc_level_score, doc_level_score_calc, final_overall_score

# ACTION EXECUTION CONTRACT (MANDATORY)
# - You must apply ALL actions. 
# - For each action, you must ensure the final output reflects that action. 
# - If an action says to change a value, the new value must appear exactly in the output. 
# - If an action says to edit cot, the edited sentence must appear exactly in the output. 
# - If you cannot apply an action because it conflicts with schema or other constraints, you must apply the closest schema-valid change that satisfies the intent, and update the affected aggregate calculations accordingly.

# You MUST NOT:
# - Add new keys or new dimensions
# - Add new steps or remove steps
# - Change step_text
# - Invent missing quantities/tools/checks not present in the step text
# - Carry parameter values across steps for phi_params (no cross-step carryover)
# - Flip phi_fb booleans to True unless the step text explicitly states those checks/recovery
# - DO NOT change the values unless it is being pointed out by the reviwer. 

# DEPENDENCY RULE (PREVENT SCORE REGRESSIONS)
# If you change ANY of these step-level values:
# - phi_act.value
# - phi_select_spans.value
# - phi_params.value
# - phi_fb.value (any boolean)
# Then you MUST recompute step_level_score_calc and final_overall_score if they depend on those values.

# If you change ANY doc-level value:
# - doc_level_score.resumability.value
# - doc_level_score.reference_consistency.value
# Then you MUST recompute doc_level_score_calc and final_overall_score.

# Your recomputed values must be numerically consistent with the described formulas AND with the numbers shown in the cots.

# BLIND-RELEVANCE EDIT RULE (OR IMPROVEMENT WITHOUT INVENTION)
# When actions request adding blind-operationalizability suggestions:
# - You may add them ONLY inside cot fields, and you must clearly label them as suggestions, not as facts in the step text.
# Use explicit phrasing like:
#   "Blind-operationalizability note (suggested improvement): <...>"
# This prevents PR penalties for “invented evidence.”

# You must not add suggestions that imply the instruction already contains that information.

# SELF-CHECK BEFORE YOU OUTPUT (MANDATORY)

# Before producing final JSON, run this checklist mentally and fix any issues:

# SCHEMA CHECK:
# - All required keys exist and no extra keys added.
# - All value fields have correct types (strings, [string], object with "True"/"False" strings).

# GROUNDING CHECK (PR safety):
# - No cot claims a parameter/check exists unless it appears in that step_text.
# - phi_params present/needed uses only same-step text.
# - phi_fb booleans are supported by explicit text.

# MATH CHECK:
# - If a cot states 3/4 then value must match 0.75 (not 0.5).
# - NV/(NV+VIS) arithmetic matches the value.
# - Aggregation arithmetic matches the step values.

# BLIND-LENS CHECK (OR):
# - If a cue is visual-default ("evenly", "until well combined") and no non-visual method is given, ensure it is treated as VIS in reasoning and/or clearly flagged as a blind barrier in cot (if Reviewer asked).
# OR-IMPROVEMENT SAFETY RULE
# If a reviewer action requests adding blind-operationalizability notes, you may add them ONLY as explicitly labeled suggestions and you must NOT:
# - change phi_fb booleans to True, or
# - count suggested methods as “present” in phi_params.
# - Suggested improvements may not affect numeric scores unless the reviewer explicitly instructed a numeric change.

# If any checklist item fails, fix it before returning.

# GLOBAL CONSISTENCY REPAIR PASS (MANDATORY, AFTER APPLYING ACTIONS)
# - After applying all reviewer actions, you MUST scan the entire SOLVER_OUTPUT and fix any internal inconsistencies, even if the reviewer did not mention them.
# - Specifically, for every step t and every metric in {phi_act, phi_select_spans, phi_params}:
# - If the cot contains a computed score, the corresponding value must match it exactly.
# - If value and cot disagree, rewrite cot OR change value so they agree with the correct formula.
# Also check aggregations:
# - step_level_score_calc.value must match the recomputed weighted sum from the final per-step values.
# - doc_level_score_calc.value must match the recomputed doc weighted sum.
# - final_overall_score.value must match α*S_step + (1-α)*S_doc.
# - If any mismatch exists, fix it and update the arithmetic text in cot.

# EDIT MINIMALITY RULE
# Only change the exact fields specified by actions, plus any strictly necessary dependent aggregates required by the dependency rules. Do not “clean up” unrelated cot text or values.

# OUTPUT (STRICT)
# Return ONLY the revised SOLVER_OUTPUT JSON.
# No markdown, no commentary, no extra text.
# """ 