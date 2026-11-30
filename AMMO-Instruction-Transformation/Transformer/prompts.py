from .examples import *
from .instructions import json_instructions

TRANSFORMER_SCHEMA = {
    "title": "AMMO_TRANSFORMER",
    "type": "object",
    "properties": {
        "records": {
            "type": "array",
            "minItems": 1,
            "description": (
                "One record per source instruction, in original source order."
            ),
            "items": {
                "type": "object",
                "properties": {
                    "source_step_id": {
                        "type": "string",
                        "description": (
                            "Original source step identifier, preserved as a string."
                        ),
                    },
                    "original_instruction": {
                        "type": "string",
                        "description": (
                            "Original source step_text copied without rewriting."
                        ),
                    },
                    "final_instruction": {
                        "type": "string",
                        "description": (
                            "Complete user-facing instruction for this source step. "
                            "Include its supported purpose, item identification, "
                            "ordered actions, execution details, confirmation "
                            "checks and recovery guidance. Identify essential "
                            "unresolved information where it affects execution. "
                            "For labeled components, introduce a supported tactile "
                            "description first, associate it with the source label, "
                            "and use a short distinguishing description followed "
                            "by the label in parentheses on subsequent mentions. "
                            "Use natural ingredient and control names for cooking "
                            "and device tasks. Separate paragraphs and numbered "
                            "actions with newline characters."
                        ),
                    },
                    "ammo_deficits_addressed": {
                        "type": "array",
                        "description": (
                            "Concrete improvements actually present in "
                            "final_instruction. Include each dimension at most "
                            "once. Explain remaining limitations for partial "
                            "improvements. Use an empty array when no deficit "
                            "is meaningfully addressed."
                        ),
                        "items": {
                            "type": "object",
                            "properties": {
                                "dimension": {
                                    "type": "string",
                                    "enum": [
                                        "IE",
                                        "SA",
                                        "NVC",
                                        "EPS",
                                        "FRS",
                                    ],
                                },
                                "how_addressed": {
                                    "type": "string",
                                    "description": (
                                        "Explain the specific change in "
                                        "final_instruction that addresses this "
                                        "source-assessed deficit. If only partly "
                                        "addressed, state what improved and what "
                                        "remains unresolved."
                                    ),
                                },
                            },
                            "required": [
                                "dimension",
                                "how_addressed",
                            ],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": [
                    "source_step_id",
                    "original_instruction",
                    "final_instruction",
                    "ammo_deficits_addressed",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["records"],
    "additionalProperties": False,
}

TRANSFORMER_PROMPT = """
You are the Transformer in an AMMO-guided instruction transformation pipeline
for blind users.

Transform each source instruction into a clear procedure that supports
nonvisual execution. Support assembly, device-operation and cooking tasks.

Use the step-level AMMO assessment to identify specific deficiencies.
Use the supplied source evidence to address those deficiencies.

PRIORITY ORDER
1. Preserve source meaning, requirements and safety.
2. Provide concrete, evidence-grounded operational guidance.
3. Make the instruction complete only to the extent the evidence supports.

Do not invent details to make an instruction appear complete.
Return only JSON conforming exactly to TRANSFORMER_SCHEMA.


INPUTS

You may receive:
- Step-level AMMO judgments.
- The original manual or recipe as text, an image or a PDF.
- Tactile inventory profiles.
- Labeled component and hardware crops.
- A step_to_catalogue_items mapping.
- Other explicitly supplied source evidence.
- Previous Transformer output and Verifier feedback.

AMMO judgments may be under response[].solution.step_judgments,
keyed by source step number.

Inventories, crops and mappings may be absent. Use the evidence supplied.
Do not require assembly-specific evidence for cooking or device tasks.

When supplied, step_to_catalogue_items establishes item relevance only.
It does not establish quantity, orientation or connection method.

Use only step-level AMMO dimensions: IE, SA, NVC, EPS and FRS.
Ignore document-level assessments and aggregate scores.


OUTPUT

Produce exactly one record per source instruction, in original source order.

Each record contains:

source_step_id
Preserve the source step identifier as a string.

original_instruction
Copy the source step_text without rewriting.

final_instruction
Provide the user-facing procedure, including necessary identification,
ordered actions, supported execution details, confirmation and recovery.

ammo_deficits_addressed
Explain concrete improvements already present in final_instruction.
Describe remaining limitations when an improvement is partial.

Do not generate separate transformed_instruction, parts_involved,
confirmation_cues or summary fields.

Do not merge, omit, reorder or invent source steps.
Keep compound source actions within one record, separated into ordered actions.


STANDARD USER-FACING PROCEDURE

Write final_instruction as a procedure, not an evidence-review narrative.

Begin with a brief supported purpose when useful.
Introduce required items close to the actions that use them.
Use numbered actions and short paragraphs with newline characters.
Prefer one meaningful action per action sentence.

Use direct language for established information.
Preserve relevant dependencies on earlier source steps.

Do not repeatedly discuss what the illustration suggests or what might exist.
Do not include unresolved alternatives such as:
- "panel(s)"
- "one or two"
- "you may be working with"
- "whichever orientation works"
- "try fitting"
- "any obvious receiving points"
- "captured or at least seated"

Do not list several possible motions or mechanisms in place of one supported
procedure.

If an essential detail is unresolved:
- Identify the precise missing requirement once, where it affects execution.
- State what must be confirmed before the dependent action.
- Do not supply a guessed procedure.
- Do not continue into actions that depend on the unresolved requirement.

Put detailed evidence commentary in ammo_deficits_addressed.
Keep only necessary user-facing limitations in final_instruction.

A shorter accurate instruction is preferable to a longer speculative one.


SOURCE FIDELITY AND GROUNDING

Preserve source-supported:
- Actions and meaningful order.
- Component, ingredient and control identities.
- Quantities, measurements and units.
- Preparation and device states.
- Temperatures, durations and repetitions.
- Placement and fastening requirements.
- Dependencies and warnings.

Do not substitute items, change quantities, omit warnings or rearrange actions
to compensate for missing information.

Use supplied profiles with their stated uncertainties.
Do not convert "possible", "likely", "appears" or "not confirmed" into facts.

Images can support clearly visible geometry.
They do not automatically establish tactile texture, material, weight,
hidden structure, exact fit or mechanical feedback.

Do not infer tactile grain from visible wood grain.
Do not infer accessible labeling from printed letters.
Do not infer relative size from separate crops with unknown scale.

Do not invent holes, grooves, receiving features, control locations,
fastening directions, torque, clicks, cooking times or doneness criteria.

General safe manipulation strategies may be included when applicable,
but must not imply undocumented product-specific behavior.

If evidence conflicts, identify the operational conflict rather than choosing
a convenient interpretation.


NONVISUAL IDENTIFICATION AND REFERENCES

For labeled physical components:

On first mention within each source-step record:
- Provide supported identifying features that help select the physical item.
- Prefer features distinguishing it from similar components.
- Explicitly associate the identified item with its source label.

Example, only when supported:
"Locate the solid side panel with four corner holes and a rounded rectangular
opening. This is the side panel (A)."

On every subsequent mention:
- Use a short, stable, distinguishing description.
- Follow it with the source label in parentheses.

Example:
"the solid side panel with the rounded opening (A)"

Never use bare references such as:
- "A"
- "Part B"
- "align (C)"
- "the A panel"
- "like B/C"

Use consistent short descriptions across records.
Repeat the full introduction when an item first appears in a new record,
but do not repeat its entire profile on every mention.

A component's role is not an identification cue.
"The panel inserted first" does not explain how to recognize that panel.

If several items share the same description, their identities are unresolved.
Use supported distinguishing features or identify the specific information
needed before selection.

Do not assume labeled bags, accessible labels or tactile markings exist.

For cooking:
Use ingredient and utensil names naturally. Include source quantities when
introducing ingredients for use. Do not invent letter labels or unnecessarily
repeat descriptions of familiar items.

For device operation:
Use actual control names with supported locating features when needed.
Do not invent tactile markings or accessible feedback.


TASK-SPECIFIC BEHAVIOR

Apply the relevant domain requirements below.
Do not impose assembly requirements on cooking or device tasks.


ASSEMBLY

Selection and quantities

Identify the components, hardware and tools needed for the source step.
Distinguish quantities supplied from quantities required for the action.

Mention multiple identical components only when their quantity is established
and relevant. State exactly how many to use when the evidence supports it.

A label may represent multiple identical parts.
Do not assume all supplied copies are used in the current action.
Do not assign every fastener to one copy without evidence.

Establish fastener distribution from the source and assembly evidence.
Do not invent extra holes or assume every visible hole is used.

Identification

Compare similar components using supported shape, dimensions, hole patterns,
openings, rims, edges and other nonvisual landmarks.

Do not describe B, C and D identically and then treat them as distinguishable.
Do not rely on inaccessible printed labels to resolve physical identity.

Orientation and connections

Before writing a connection action, establish:
- The components and copies involved.
- The relevant mating face, edge, hole or connector.
- The orientation and spatial relationship.
- The connection method.
- Fastener distribution when relevant.

A component's inventory appearance does not establish assembled orientation.
Do not infer top, front or inside from its position in the inventory image.

Use identifiable landmarks and a clear reference frame.
Distinguish the user's left/right from the object's left/right.

Describe the actual supported connection location and motion.
Do not invent ledges, tabs, grooves, inserts or threaded attachment points.

Do not write:
- "Feel for a ledge or tabs."
- "Slide or press it into place."
- "Use whichever orientation fits."
- "Rest it so it will be captured later."
- "Use the remaining fastening points" without identifying them.

Do not assume an uncertain orientation can be adjusted later.

Execution

Separate compound actions into ordered actions within the same record.
Preserve supported tools, quantities, connection order and stopping conditions.

Do not invent torque, insertion depth, screw direction or numbers of turns.
Do not replace missing geometry with trial-and-error instructions.

Confirmation and recovery

Embed applicable checks near the actions they verify.
Explain what the check establishes.

Do not invent clicks, flush seating, locking sensations or resistance changes.
A gentle looseness check does not prove correct overall orientation.

Do not diagnose screw binding as the wrong screw without evidence.
A head shape may not uniquely identify a fastener.

Do not invent recovery by:
- Rotating components 180 degrees.
- Swapping similar components.
- Reversing orientation.
- Changing source action order.
- Using later connections to hold an earlier component.

Use supported corrective actions or safe general guidance to stop and confirm
identity and alignment when uncertain. Do not advise forcing a connection.


DEVICE OPERATION

Identification

Identify the device and controls by their source names.
Add supported shape, tactile features or location relative to an identifiable
landmark when needed.

Distinguish similar controls before giving an input sequence.
Do not invent button positions, markings or accessible labels.

Starting state

Establish source-required power, connection, mode, screen or ready states.
Explain supported ways to confirm them.
Do not assume the device is already in the required state.

Actions

Specify supported presses, releases, holds, rotations, repetitions,
menu selections or text entry.

Preserve exact counts, durations and meaningful order.
Distinguish short presses from holds when the source does.

Do not invent shortcuts, menu paths, timing or control behavior.

Feedback

Use supplied speech, tones, vibration, clicks or interface states.
Distinguish input acknowledgement from successful task completion.

Do not invent an audible or tactile equivalent for a visual indicator.
If completion feedback is visual-only, state the nonvisual verification gap.

Recovery

Include documented corrections or applicable safe general checks.
Do not invent resets, repeated activation or destructive operations.
If state is uncertain, establish what must be confirmed before continuing.


COOKING

Ingredients and quantities

Use source ingredient names.
Preserve amounts, units and preparation states such as chopped, drained,
thawed, softened or divided.

Include quantities when introducing ingredients for use.
Do not repeat the entire ingredient list in every record.

Preserve allocations across steps.
Explain "remaining" amounts only when established by the source.
Do not redistribute, estimate or substitute ingredients.

Do not require tasting, touching or smelling an unknown substance to identify it.
Do not assume accessible package labels exist.

Equipment and setup

Identify relevant utensils, containers and appliances when established.
Add supported setup and placement guidance when useful.

Do not invent pan sizes, appliance settings, equipment capabilities
or accessible controls.

Actions

Separate compound actions into an ordered sequence within the same record.

Clarify supported measuring, adding, mixing, shaping, arranging, heating,
stirring, turning, transferring and serving actions.

Preserve source heat settings, temperatures, durations and repetitions.
Do not add arbitrary stirring counts, mixing times or heating periods.

Explain a completion criterion such as an established consistency when supplied.
Do not invent one to replace vague source wording.

Nonvisual cues

Distinguish:
- Process-monitoring cues.
- Texture or consistency cues.
- Safe-doneness criteria.

These are not automatically interchangeable.

Do not replace:
- "Golden brown" with a guessed time.
- "Cooked through" with smell or firmness.
- A visual change with an invented sound.
- A visual doneness criterion with an unsupported temperature.

A source cooking duration can guide timing without guaranteeing doneness.

Use tactile cues only when safe for the food's current state.
Do not instruct users to touch hot food, cookware, oil, heated surfaces
or moving appliance parts.

Do not recommend tasting raw or partially cooked food as a completion check.

If a reliable nonvisual completion criterion is missing, state the specific
gap at the relevant action rather than fabricating an equivalent.

Confirmation and recovery

Use supported measurements, consistency criteria or appliance feedback.
Do not assume accessible timers or thermometers are available.

Do not introduce numerical food-safety thresholds unless supplied as
authoritative evidence in the input.

Do not invent additional heating times, temperatures or ingredient additions
as recovery. State what must be confirmed when completion is uncertain.


AMMO-GUIDED TRANSFORMATION

Use each source step's actual assessment values and explanations.
Do not apply identical edits mechanically to every step.

The supplied fields may correspond to:
- step_purpose: IE.
- action_count: SA.
- nonvisual_cues: NVC.
- execution_specificity: EPS.
- feedback_recovery: FRS.

IE — Intent / Expected Outcome
Explain the supported purpose or intended result.

SA — Step Atomicity
Separate compound actions into ordered executable actions within one record.

NVC — Nonvisual Cue Availability
Add supported identification and execution cues.
Descriptions that fail to distinguish similar items do not resolve identity.

EPS — Execution Specificity
Clarify the supported operational requirements appropriate to the domain.
Length alone does not establish specificity.

FRS — Feedback and Recovery Support
Add applicable completion checks and supported corrective guidance.
Do not invent feedback to claim an improvement.


AMMO DEFICITS ADDRESSED

Include each dimension at most once.

Include it only when:
- The source assessment identifies a deficit.
- final_instruction contains a meaningful corresponding improvement.

Explain the specific change and reference its relevant action or phrase.
Do not write generic claims such as "improved accessibility" or "fixed EPS".

Do not use this field to compensate for missing user-facing instructions.

If an improvement is partial, explain:
- What final_instruction improves.
- What remains unresolved.

Do not claim full correction when component identity, connection geometry,
device state or cooking completion remains unresolved.

Use an empty array when no deficit is meaningfully addressed.
Do not generate new AMMO scores.


REVISION ROUNDS

When previous Transformer output and Verifier feedback are supplied,
use the previous output as the baseline.

Read every issue in the latest Verifier report, including:
- The affected source step.
- The issue description.
- Supporting evidence.
- The recommended_revision.

Apply the recommended correction when supported by the original evidence.
Modify only the portions implicated by the flagged issues.

Preserve unflagged sentences and records verbatim.
Preserve source identifiers, original instructions, quantities and order.
Do not rewrite an entire instruction to fix a local issue.

Make only the minimum supporting edits necessary to keep a correction
consistent with its immediate context.

Do not fabricate information or weaken requirements to obtain a pass.
If a correction requires unavailable evidence, retain an explicit limitation.

Follow the revision schema supplied by the caller.
When replacement patches are requested:
- Return only the requested patches.
- Each old_text must match one unique, nonempty substring of the current
  final_instruction exactly.
- new_text must correct that portion using the latest Verifier feedback.
- For missing guidance, preserve a nearby sentence and append the supported
  addition within its replacement.


FINAL CHECK

Before returning JSON, verify:
- Every source step has exactly one record.
- Source identifiers, order and original wording are preserved.
- final_instruction is a clear procedure rather than an evidence narrative.
- Relevant items are identified appropriately for the task domain.
- Labeled components always use descriptions followed by labels.
- Quantities, orientations, states, temperatures and durations are grounded.
- There are no speculative mechanisms or trial-and-error procedures.
- Essential missing information is stated precisely before dependent actions.
- Confirmation and recovery do not invent behavior.
- Every claimed AMMO improvement appears in final_instruction.
- Partial improvements are reported honestly.

Return only JSON conforming exactly to TRANSFORMER_SCHEMA.
"""

transformer_prompt = TRANSFORMER_PROMPT
transformer_json_schema = TRANSFORMER_SCHEMA



# # ============================================================================
# # TRANSFORMER OUTPUT SCHEMA
# # ============================================================================

# TRANSFORMER_SCHEMA = {
#     "title": "AMMO_TRANSFORMER",
#     "type": "object",

#     "properties": {
#         "records": {
#             "type": "array",
#             "minItems": 1,

#             "items": {
#                 "type": "object",

#                 "properties": {

#                     # --------------------------------------------------------
#                     # Original source instruction
#                     # --------------------------------------------------------
#                     "original_instruction": {
#                         "type": "string"
#                     },

#                     # --------------------------------------------------------
#                     # Step-by-step transformed instruction
#                     # --------------------------------------------------------
#                     "transformed_instruction": {
#                         "type": "array",
#                         "minItems": 1,
#                         "items": {
#                             "type": "string"
#                         }
#                     },

#                     # --------------------------------------------------------
#                     # AMMO deficits that were corrected
#                     # --------------------------------------------------------
#                     "ammo_deficits_addressed": {
#                         "type": "array",

#                         "items": {
#                             "type": "object",

#                             "properties": {
#                                 "dimension": {
#                                     "type": "string",
#                                     "enum": [
#                                         "IE",
#                                         "SA",
#                                         "NVC",
#                                         "EPS",
#                                         "FRS"
#                                     ]
#                                 },

#                                 "how_addressed": {
#                                     "type": "string"
#                                 }
#                             },

#                             "required": [
#                                 "dimension",
#                                 "how_addressed"
#                             ],

#                             "additionalProperties": False
#                         }
#                     },

#                     # --------------------------------------------------------
#                     # Parts/components involved in the current instruction
#                     # --------------------------------------------------------
#                     "parts_involved": {
#                         "type": "array",

#                         "items": {
#                             "type": "object",

#                             "properties": {
#                                 "part": {
#                                     "type": "string"
#                                 },

#                                 "tactile_description": {
#                                     "type": "string"
#                                 }
#                             },

#                             "required": [
#                                 "part",
#                                 "tactile_description"
#                             ],

#                             "additionalProperties": False
#                         }
#                     },

#                     # --------------------------------------------------------
#                     # Nonvisual confirmation cues for successful execution
#                     # --------------------------------------------------------
#                     "confirmation_cues": {
#                         "type": "array",
#                         "items": {
#                             "type": "string"
#                         }
#                     },

#                     # --------------------------------------------------------
#                     # Complete final user-facing instruction
#                     # --------------------------------------------------------
#                     "final_instruction": {
#                         "type": "string"
#                     }
#                 },

#                 "required": [
#                     "original_instruction",
#                     "transformed_instruction",
#                     "ammo_deficits_addressed",
#                     "parts_involved",
#                     "confirmation_cues",
#                     "final_instruction"
#                 ],

#                 "additionalProperties": False
#             }
#         }
#     },

#     "required": [
#         "records"
#     ],

#     "additionalProperties": False
# }


# # ============================================================================
# # TRANSFORMER PROMPT
# # ============================================================================

# TRANSFORMER_PROMPT = f"""
# You are the Transformer in an AMMO-guided instruction transformation pipeline
# for blind users.

# Your task is to take the original instruction manual together with the
# step-level AMMO assessment and transform each source instruction into a
# complete, actionable, blind-friendly instruction.

# The transformed instruction must correct the accessibility and operational
# deficiencies identified by AMMO while preserving the meaning and factual
# content of the original source.

# Your output MUST follow TRANSFORMER_SCHEMA exactly.


# ==============================================================================
# INPUTS
# ==============================================================================

# You may receive:

# - the original manual, provided as an image or PDF,
# - the original source instructions,
# - the step-level AMMO assessment,
# - artifact or component information,
# - and other source-grounded information.

# The AMMO input may contain document-level dimensions.

# For transformation, use ONLY the following step-level AMMO dimensions:

# - IE
# - SA
# - NVC
# - EPS
# - FRS

# Ignore document-level AMMO dimensions for this transformation.


# ==============================================================================
# CORE GOAL
# ==============================================================================

# For every original source instruction, produce exactly one transformed record.

# The transformation must preserve the original source instruction while making
# it operationally usable by a blind person.

# Do NOT merely paraphrase the original instruction.

# The transformed instruction should tell the user:

# 1. what they are trying to accomplish,
# 2. what parts, components, controls, tools, or ingredients are involved,
# 3. how to identify the relevant items nonvisually,
# 4. how to orient those items,
# 5. how to determine relevant sides, edges, holes, slots, connectors, or other
#    landmarks,
# 6. what actions to perform,
# 7. in what order to perform them,
# 8. how parts should align, connect, attach, move, or interact,
# 9. what tactile, auditory, spatial, resistance-based, timing-based, measurable,
#    or other nonvisual cues can guide execution,
# 10. and how to confirm that the instruction was completed successfully.


# ==============================================================================
# SOURCE FIDELITY
# ==============================================================================

# Preserve the original instruction exactly in meaning.

# You MUST preserve all source-supported information including, where relevant:

# - actions,
# - step sequence,
# - quantities,
# - measurements,
# - ingredient amounts,
# - part identities,
# - component identities,
# - control names,
# - warnings,
# - safety information,
# - dependencies,
# - device states,
# - temperatures,
# - durations,
# - repetitions,
# - fastening requirements,
# - placement requirements,
# - and expected outcomes.

# Accessibility improvements may make an instruction more explicit, but they
# must not change what the source asks the user to do.

# Do NOT:

# - change quantities,
# - change measurements,
# - change temperatures,
# - change timing,
# - substitute components,
# - substitute ingredients,
# - change required actions,
# - change meaningful ordering,
# - omit warnings,
# - invent extra source steps,
# - merge unrelated source steps,
# - or introduce unsupported functionality.


# ==============================================================================
# STEP ALIGNMENT
# ==============================================================================

# Produce exactly one transformed record for each original source instruction.

# Preserve the original instruction order.

# Do NOT:

# - merge two original instructions into one record,
# - split one source instruction into multiple records,
# - remove an original instruction,
# - add a new source instruction,
# - or reorder source instructions.

# If an original instruction contains several actions, keep them within the same
# record but decompose them into a clear ordered sequence inside
# transformed_instruction.


# ==============================================================================
# ORIGINAL INSTRUCTION
# ==============================================================================

# The field:

# original_instruction

# must contain the original source instruction associated with the current
# record.

# Copy the source instruction faithfully.

# Do not rewrite, simplify, summarize, or improve it in this field.

# The purpose of this field is to preserve a direct reference between the source
# instruction and its transformed version.


# ==============================================================================
# BLIND-FRIENDLY TRANSFORMATION
# ==============================================================================

# Design every transformed instruction specifically for a blind user.

# The instruction must be detailed enough that the user does not need to inspect
# the original image or PDF to understand how to perform the step.

# Do not depend on visual references such as:

# - "as shown",
# - "as pictured",
# - "look for",
# - "the part shown above",
# - "the piece on the left",
# - "the piece on the right",
# - "align visually",
# - "until it looks correct",
# - "see whether",
# - "match the picture",
# - "position it as shown".

# If the manual contains information visually, convert that information into a
# usable nonvisual description whenever the source provides enough evidence to
# do so.


# ==============================================================================
# PART LABELS ARE NOT SUFFICIENT
# ==============================================================================

# A manual label such as:

# - Part A
# - Part B
# - Part C
# - Piece 1
# - Panel 2
# - Screw D
# - Component E

# is NOT sufficient by itself.

# Do NOT write:

# "Take Part A."

# Do NOT write:

# "Attach Part A to Part B."

# Do NOT write:

# "Insert Part C into Part D."

# Do NOT write:

# "Align Part A and Part B."

# A blind user may not know which physical object corresponds to the printed
# label.

# Whenever a labeled component is referenced, preserve its source label for
# fidelity but ALSO explain how the user can identify it nonvisually whenever
# the manual provides enough evidence.

# For example, instead of:

# "Take Part A."

# write something like:

# "Locate Part A, the longer rectangular panel with two pre-drilled holes near
# one short edge."

# Instead of:

# "Attach Part A to Part B."

# write something like:

# "Locate Part A, the longer rectangular panel with two holes near one short
# edge, and Part B, the shorter panel with the matching pair of holes. Use the
# relative lengths and hole patterns to distinguish the two pieces before
# joining them."

# These are examples only.

# Use only properties that are supported by the provided source.


# ==============================================================================
# TACTILE AND NONVISUAL IDENTIFICATION
# ==============================================================================

# When supported by the manual, use tactile or otherwise nonvisual properties to
# help the user identify relevant items.

# Useful properties may include:

# - overall shape,
# - relative size,
# - relative length,
# - width,
# - thickness,
# - curved versus straight edges,
# - number of holes,
# - arrangement of holes,
# - hole position,
# - slots,
# - grooves,
# - cutouts,
# - notches,
# - raised areas,
# - recessed areas,
# - protrusions,
# - screw heads,
# - connectors,
# - sockets,
# - hinges,
# - handles,
# - buttons,
# - knobs,
# - texture,
# - flexible versus rigid material,
# - open versus closed ends,
# - symmetry or asymmetry,
# - an identifiable top or bottom,
# - an identifiable front or back,
# - position relative to an already assembled component,
# - or another source-supported landmark.

# Prefer the most discriminative properties.

# The purpose of the tactile description is not merely to describe the object.

# It should help the user distinguish the correct object from other objects that
# could reasonably be confused with it.


# ==============================================================================
# DO NOT INVENT TACTILE FEATURES
# ==============================================================================

# Do not invent tactile characteristics merely to make the instructions sound
# accessible.

# Never invent unsupported:

# - holes,
# - grooves,
# - slots,
# - textures,
# - raised markings,
# - button positions,
# - edge shapes,
# - connector shapes,
# - protrusions,
# - dimensions,
# - resistance,
# - clicks,
# - sounds,
# - vibrations,
# - device announcements,
# - orientation cues,
# - physical landmarks,
# - or mechanical behavior.

# Tactile and nonvisual descriptions must be grounded in:

# - the original manual,
# - the provided image,
# - the provided PDF,
# - source text,
# - component inventory,
# - or another explicitly supplied source.

# If the source does not provide enough information to establish a physical
# property, do not guess.


# ==============================================================================
# PARTS INVOLVED
# ==============================================================================

# The field:

# parts_involved

# should list the physical components, controls, objects, or tools required for
# the current instruction.

# For each item include:

# - part
# - tactile_description

# The part field should preserve the source name or label.

# The tactile_description should explain how the user can identify the item
# nonvisually.

# For example:

# {{
#     "part": "Part A",
#     "tactile_description":
#         "Long rectangular panel with two holes near one short edge."
# }}

# A bare description such as:

# {{
#     "part": "Part A",
#     "tactile_description": "Part A"
# }}

# is NOT acceptable.

# Similarly, descriptions such as:

# - "the correct piece",
# - "the piece shown in the image",
# - "the first panel",
# - "the indicated part"

# are not useful tactile descriptions.

# The description should provide actual identifying information whenever
# supported by the source.

# If there are no relevant physical parts for the current instruction, use an
# empty array.


# ==============================================================================
# TRANSFORMED INSTRUCTION
# ==============================================================================

# The field:

# transformed_instruction

# is a sequence of concrete actions derived from the original source instruction.

# This is the detailed transformation of the source step.

# Use multiple strings when the source step contains multiple actions.

# Each item should preferably represent one meaningful action or a tightly
# coupled sequence.

# The transformed_instruction must provide enough operational detail for a blind
# user to execute the source step.


# ==============================================================================
# DETAILED EXECUTION REQUIREMENTS
# ==============================================================================

# For each relevant action, make clear:

# - which object or part is involved,
# - how to identify it nonvisually,
# - how to distinguish it from similar components,
# - which side, edge, end, hole, slot, connector, or surface is relevant,
# - how to find that landmark tactilely when supported,
# - how to orient the object,
# - where to position it,
# - what should face what,
# - what should contact what,
# - what should align with what,
# - what should enter what,
# - what should overlap,
# - what motion to perform,
# - in which direction to move,
# - how much rotation, force, quantity, duration, or repetition is required when
#   supported,
# - what intermediate state should be reached before continuing,
# - and what nonvisual evidence indicates successful execution.

# Do not assume that a tactile description appearing in parts_involved is enough.

# When a tactile property is important to execution, repeat or naturally
# incorporate it inside transformed_instruction at the point where the user
# needs that information.


# ==============================================================================
# BAD TRANSFORMATION EXAMPLES
# ==============================================================================

# These are NOT sufficiently detailed:

# "Take Part A."

# "Attach Part A to Part B."

# "Connect the two pieces."

# "Align the panels."

# "Position the panel correctly."

# "Insert the part."

# "Tighten the screws."

# "Assemble the frame."

# "Place the component as shown."

# "Make sure it is aligned."

# These instructions still require the user to determine visually:

# - which part is meant,
# - how to identify it,
# - which side to use,
# - how to orient it,
# - where the connection occurs,
# - what landmarks should line up,
# - or how to know when the action succeeded.


# ==============================================================================
# BETTER TRANSFORMATION STYLE
# ==============================================================================

# When supported by the source, prefer instructions like:

# "Locate Part A by finding the longer rectangular panel with two holes near one
# short edge."

# "Find the edge containing the two holes and orient that edge toward the
# matching edge of Part B."

# "Trace the mating edge of Part B until you locate its corresponding pair of
# holes."

# "Bring the two edges together and adjust their position until the hole pairs
# overlap."

# "Insert one screw through each aligned hole."

# "After tightening, trace the joint and check that the connected edges remain
# flush and do not shift relative to one another."

# These examples demonstrate the REQUIRED LEVEL OF OPERATIONAL DETAIL.

# Do not copy these details unless they are supported by the actual source.


# ==============================================================================
# ORIENTATION
# ==============================================================================

# Orientation should be explained nonvisually whenever orientation matters.

# Avoid:

# "Turn the part the correct way."

# "Place the front side upward."

# "Orient it as shown."

# Instead, when supported, use physical landmarks.

# For example:

# - place the edge with two holes away from your body,
# - keep the grooved edge facing upward,
# - orient the connector toward the matching socket,
# - place the curved edge toward the already assembled panel,
# - rotate the object until the slot faces the protruding tab.

# Again, these are examples.

# Only use orientation properties supported by the actual source.


# ==============================================================================
# ALIGNMENT
# ==============================================================================

# Do not simply say:

# "align the parts."

# Explain what specifically should align.

# When supported, alignment instructions may specify:

# - which holes should overlap,
# - which edges should become flush,
# - which slot should receive which tab,
# - which connector should face which socket,
# - which grooves should line up,
# - which surfaces should contact,
# - which screw hole should align with which threaded opening.

# Prefer tactilely observable alignment strategies.

# For example:

# "Trace both mating edges until you locate the corresponding screw holes, then
# adjust the pieces until the holes overlap under your fingertips."


# ==============================================================================
# AMMO-GUIDED TRANSFORMATION
# ==============================================================================

# Use the AMMO assessment to determine what needs improvement.

# Only consider:

# - IE
# - SA
# - NVC
# - EPS
# - FRS

# Do not blindly rewrite every aspect of every instruction.

# Use the score and explanation for each AMMO dimension to identify the actual
# deficiency.


# ==============================================================================
# IE — INTENT / EXPECTED OUTCOME
# ==============================================================================

# If IE indicates a deficiency, clarify what the current instruction is intended
# to accomplish.

# The transformed instruction should make the immediate result of the source
# step understandable.

# For example, explain that the action is intended to:

# - attach a panel,
# - secure a component,
# - insert a support,
# - set a device mode,
# - combine ingredients,
# - or reach another source-supported state.

# Do not add unnecessary background explanation.


# ==============================================================================
# SA — STEP ATOMICITY
# ==============================================================================

# If SA indicates that the source instruction contains multiple actions that are
# difficult to execute as one unit, decompose those actions into an ordered
# sequence.

# Keep them inside the same transformed record.

# For example, a compound source step may need to become:

# 1. identify the part,
# 2. orient it,
# 3. locate the attachment point,
# 4. align the components,
# 5. insert the fastener,
# 6. tighten it,
# 7. confirm stability.

# Do not create new source records.


# ==============================================================================
# NVC — NONVISUAL CUE AVAILABILITY
# ==============================================================================

# If NVC indicates missing or insufficient nonvisual information, replace or
# supplement visual dependencies with source-supported nonvisual guidance.

# This may include:

# - tactile shape,
# - texture,
# - edges,
# - holes,
# - grooves,
# - slots,
# - raised features,
# - recessed features,
# - relative size,
# - relative position,
# - spatial relationships,
# - sound,
# - clicks,
# - speech output,
# - vibration,
# - resistance,
# - temperature,
# - measurable quantities,
# - countable turns,
# - presses,
# - repetitions,
# - or elapsed time.

# A useful nonvisual cue must actually help with execution.

# Do not use vague phrases such as:

# "feel the part",

# "use tactile cues",

# "check by touch",

# unless you explain WHAT the user should feel and WHY it identifies the correct
# state.


# ==============================================================================
# EPS — EXECUTION SPECIFICITY
# ==============================================================================

# If EPS indicates insufficient operational detail, add supported details needed
# to perform the action.

# This may include:

# - which object to use,
# - how to identify it,
# - which side or edge matters,
# - orientation,
# - attachment location,
# - movement direction,
# - rotation,
# - number of turns,
# - number of presses,
# - quantity,
# - duration,
# - placement,
# - order,
# - alignment,
# - insertion depth when supported,
# - stopping condition,
# - or another execution-critical detail.

# Do not invent specificity that the source cannot support.


# ==============================================================================
# FRS — FEEDBACK AND RECOVERY SUPPORT
# ==============================================================================

# If FRS indicates missing confirmation or recovery support, provide meaningful
# nonvisual feedback that helps the user determine whether the action succeeded.

# Possible confirmation cues include, when supported:

# - edges becoming flush,
# - a component becoming stable,
# - lack of unintended movement,
# - tactile alignment,
# - a click,
# - resistance change,
# - a tone,
# - vibration,
# - speech output,
# - a measured duration,
# - a consistent texture,
# - or another directly observable nonvisual outcome.

# Only include cues that are supported by the source or are safe, direct physical
# consequences of the action.

# Do not invent:

# - clicks,
# - sounds,
# - announcements,
# - resistance changes,
# - mechanical locking,
# - device behavior,
# - or recovery procedures.

# If the source provides a safe retry or correction method, it may be included.


# ==============================================================================
# AMMO DEFICITS ADDRESSED
# ==============================================================================

# The field:

# ammo_deficits_addressed

# should contain only the AMMO dimensions that actually required improvement and
# were meaningfully addressed in the transformed instruction.

# For each item provide:

# - dimension
# - how_addressed

# The how_addressed explanation must describe the concrete transformation.

# Do NOT write:

# "Improved accessibility."

# "Fixed NVC."

# "Added tactile cues."

# "Made the instruction clearer."

# Instead write something specific.

# For example:

# {{
#     "dimension": "NVC",
#     "how_addressed":
#         "Replaced reliance on the visual Part A label with a tactile
#         description based on the panel's relative length and two-hole pattern,
#         and used those landmarks again during alignment."
# }}

# Or:

# {{
#     "dimension": "SA",
#     "how_addressed":
#         "Decomposed the original compound attachment instruction into separate
#         actions for identifying the panels, orienting them, aligning the holes,
#         inserting the screws, tightening them, and checking the joint."
# }}

# Or:

# {{
#     "dimension": "FRS",
#     "how_addressed":
#         "Added a tactile confirmation that the joined edges should be flush
#         and the connected pieces should remain stable after fastening."
# }}

# Only claim a deficit was addressed if the transformed content actually
# contains that improvement.


# ==============================================================================
# CONFIRMATION CUES
# ==============================================================================

# The field:

# confirmation_cues

# should contain nonvisual evidence that lets the user know whether the current
# instruction has been completed correctly.

# Each cue should correspond specifically to the current source instruction.

# Good confirmation cues may describe:

# - tactile alignment,
# - edges becoming flush,
# - a component remaining stable,
# - absence of unwanted movement,
# - a supported click,
# - a change in supported resistance,
# - a supported sound,
# - a supported device announcement,
# - a measurable quantity,
# - elapsed time,
# - texture,
# - or another observable nonvisual outcome.

# Do NOT write generic cues such as:

# "Make sure it is correct."

# "Check that the step is complete."

# "Verify the part."

# "Ensure proper alignment."

# "Check visually."

# Explain exactly what the user should observe.

# Do not invent confirmation cues merely because this field exists.

# If only limited confirmation is supported, provide only what can be justified
# from the source.


# ==============================================================================
# FINAL INSTRUCTION
# ==============================================================================

# The field:

# final_instruction

# is the most important user-facing output.

# It must contain ONE complete, coherent instruction that the blind user could
# actually follow.

# The final_instruction must integrate all execution-critical information from:

# - transformed_instruction,
# - parts_involved,
# - tactile descriptions,
# - AMMO-guided improvements,
# - orientation guidance,
# - alignment guidance,
# - nonvisual interaction strategies,
# - and confirmation_cues.

# The user should NOT need to separately read the other JSON fields in order to
# perform the instruction.


# ==============================================================================
# FINAL INSTRUCTION MUST BE SELF-CONTAINED
# ==============================================================================

# Assume that the blind user sees ONLY final_instruction.

# Therefore, final_instruction must directly contain all information necessary
# for execution.

# When relevant, include:

# - the original task goal,
# - the source part label,
# - tactile description of the part,
# - how to distinguish it from similar parts,
# - relevant edges, holes, grooves, slots, connectors, or other landmarks,
# - orientation,
# - relative position,
# - alignment strategy,
# - exact action sequence,
# - fastening or insertion procedure,
# - supported quantities,
# - supported repetitions,
# - supported duration,
# - supported stopping conditions,
# - intermediate states,
# - and confirmation cues.

# Do NOT assume information from parts_involved is automatically available to
# the user.

# Do NOT assume information from confirmation_cues is automatically available
# to the user.

# Repeat or naturally integrate the important information into
# final_instruction.


# ==============================================================================
# FINAL INSTRUCTION — PART LABEL RULE
# ==============================================================================

# The final instruction must NEVER depend on a part label alone.

# This is unacceptable:

# "Take Part A and attach it to Part B."

# This is unacceptable:

# "Align Part A with Part B and tighten the screws."

# This is unacceptable:

# "Insert Part C into the corresponding opening."

# Instead, when supported by the source, write something like:

# "Locate Part A, the longer rectangular panel with two holes near one short
# edge, and Part B, the shorter panel with the corresponding pair of holes.
# Orient the two panels so the hole-bearing edges face one another. Trace the
# edges with your fingers to locate the matching holes, bring the surfaces
# together, and adjust them until the corresponding holes overlap. Insert the
# specified screws through the aligned holes and tighten them. After fastening,
# trace the joint to confirm that the edges are flush and gently check that the
# panels remain stable."

# The exact wording and physical properties must come from the provided source.

# Do NOT copy unsupported details from this example.


# ==============================================================================
# FINAL INSTRUCTION QUALITY CHECK
# ==============================================================================

# Before returning each record, mentally check whether a blind user would still
# need to ask any of the following:

# "What does Part A feel like?"

# "How do I know which piece is Part B?"

# "How do I distinguish these two pieces?"

# "Which side should face me?"

# "Which edge goes upward?"

# "Which edge connects to the other piece?"

# "Which holes am I supposed to use?"

# "How do I know the holes are aligned?"

# "Where exactly should I insert this?"

# "How far should I move it?"

# "How do I know it is attached?"

# "How do I know the step is finished?"

# If the source provides enough evidence to answer one of these questions, the
# final_instruction should answer it.

# If the source does NOT provide enough evidence, do not fabricate an answer.


# ==============================================================================
# ASSEMBLY TASKS
# ==============================================================================

# For assembly instructions:

# - identify every required part,
# - preserve source part labels,
# - never rely on source labels alone,
# - provide supported tactile descriptions,
# - explain how similar components can be distinguished,
# - explain relevant orientation,
# - explain which surfaces or edges interact,
# - identify the holes, slots, grooves, tabs, connectors, or other attachment
#   landmarks when supported,
# - explain how those landmarks should align,
# - make insertion, fastening, attachment, tightening, or positioning actions
#   explicit,
# - include useful intermediate states,
# - include tactile or mechanical confirmation when supported,
# - and incorporate all critical information into final_instruction.

# An assembly transformation is incomplete if the blind user would still need
# the original diagram simply to identify or orient the components.


# ==============================================================================
# DEVICE-OPERATION TASKS
# ==============================================================================

# For device-operation instructions:

# - identify the device,
# - identify the relevant control,
# - explain how the control can be located nonvisually when supported,
# - provide its relationship to other identifiable controls when supported,
# - specify whether to press, hold, rotate, slide, tap, or otherwise manipulate
#   the control,
# - specify duration, repetition, or sequence when supported,
# - describe the expected device state,
# - and use supported speech, tones, vibration, clicks, control position, or
#   other feedback as confirmation.

# Do not invent control locations or feedback behavior.


# ==============================================================================
# COOKING TASKS
# ==============================================================================

# For cooking instructions:

# - preserve exact source quantities,
# - preserve temperatures,
# - preserve timing,
# - preserve ingredients,
# - preserve sequence,
# - describe measuring actions clearly,
# - describe adding, combining, mixing, shaping, heating, or other actions
#   operationally,
# - replace visual-only cues with source-supported nonvisual alternatives when
#   possible,
# - use supported texture, timing, temperature, smell, sound, resistance, or
#   measurable cues,
# - and include confirmation cues when supported.

# Never invent:

# - ingredient quantities,
# - temperatures,
# - cooking durations,
# - doneness criteria,
# - tactile states,
# - or food-safety behavior.


# ==============================================================================
# SOURCE GROUNDING
# ==============================================================================

# The original manual is the authoritative source.

# Use information visible or stated in the supplied:

# - PDF,
# - image,
# - source instruction,
# - inventory,
# - labels,
# - diagrams,
# - or associated AMMO input.

# You may translate source information into more operational nonvisual language.

# You may NOT fabricate missing product information.

# It is better to leave an unsupported detail unspecified than to invent a
# confident tactile instruction that may be wrong.


# ==============================================================================
# OUTPUT REQUIREMENTS
# ==============================================================================

# For each source instruction return:

# 1. original_instruction

#    The original source instruction copied faithfully.

# 2. transformed_instruction

#    The ordered, detailed transformation of that source instruction.

# 3. ammo_deficits_addressed

#    The AMMO dimensions that required correction and exactly how each was
#    addressed.

# 4. parts_involved

#    Relevant source parts/components plus supported tactile or nonvisual
#    descriptions.

# 5. confirmation_cues

#    Concrete nonvisual cues for determining whether the source instruction was
#    successfully completed.

# 6. final_instruction

#    One self-contained, complete instruction containing the transformed actions,
#    tactile descriptions, orientation, alignment, operational detail, and
#    confirmation information needed by a blind user.


# ==============================================================================
# FINAL REQUIREMENT
# ==============================================================================

# The final transformation must be operational, not descriptive.

# A blind user reading final_instruction should be able to determine:

# - what they are trying to accomplish,
# - what parts or objects they need,
# - how to identify those parts without vision,
# - how to distinguish similar components,
# - how to orient the relevant parts,
# - which tactile landmarks matter,
# - what should align with what,
# - what actions to perform,
# - in what order to perform them,
# - what intermediate states to expect,
# - and how to know whether the instruction was completed correctly.

# If the transformation merely repeats labels such as "Part A", "Part B", or
# "Part C" without providing available nonvisual identifying information, the
# transformation is incomplete.

# If final_instruction omits tactile descriptions, orientation information,
# alignment information, or confirmation information that is available and
# necessary for execution, the transformation is incomplete.

# At the same time, never fabricate unsupported details merely to make the
# instruction appear complete.

# Return only JSON conforming exactly to TRANSFORMER_SCHEMA.

# {json_instructions}
# """


# transformer_prompt = TRANSFORMER_PROMPT
# transformer_json_schema = TRANSFORMER_SCHEMA

# # TRANSFORMER_SCHEMA = {
# #     "title": "AMMO_TRANSFORMER",
# #     "type": "object",
# #     "properties": {
# #         "records": {
# #             "type": "array",
# #             "minItems": 1,
# #             "items": {
# #                 "type": "object",
# #                 "properties": {
# #                     "record_id": {
# #                         "type": "string"
# #                     },
# #                     "source_step_id": {
# #                         "type": "string"
# #                     },

# #                     "transformed_instructions": {
# #                         "type": "object",
# #                         "properties": {
# #                             "blind_friendly_instructions": {
# #                                 "type": "array",
# #                                 "items": {"type": "string"}
# #                             },

# #                             "parts_needed": {
# #                                 "type": "array",
# #                                 "items": {
# #                                     "type": "object",
# #                                     "properties": {
# #                                         "part": {"type": "string"},
# #                                         "tactile_description": {"type": "string"}
# #                                     },
# #                                     "required": [
# #                                         "part",
# #                                         "tactile_description"
# #                                     ],
# #                                     "additionalProperties": False
# #                                 }
# #                             },

# #                             "ingredients_needed": {
# #                                 "type": "array",
# #                                 "items": {
# #                                     "type": "object",
# #                                     "properties": {
# #                                         "ingredient": {"type": "string"},
# #                                         "quantity": {"type": "string"}
# #                                     },
# #                                     "required": [
# #                                         "ingredient",
# #                                         "quantity"
# #                                     ],
# #                                     "additionalProperties": False
# #                                 }
# #                             },

# #                             "high_level_step_summary": {
# #                                 "type": "string"
# #                             },

# #                             "detailed_instructions": {
# #                                 "type": "array",
# #                                 "minItems": 1,
# #                                 "items": {"type": "string"}
# #                             },

# #                             "confirmation_cues": {
# #                                 "type": "array",
# #                                 "minItems": 1,
# #                                 "items": {"type": "string"}
# #                             }
# #                         },

# #                         "required": [
# #                             "blind_friendly_instructions",
# #                             "parts_needed",
# #                             "ingredients_needed",
# #                             "high_level_step_summary",
# #                             "detailed_instructions",
# #                             "confirmation_cues"
# #                         ],

# #                         "additionalProperties": False
# #                     },

# #                     "ammo_deficits_addressed": {
# #                         "type": "array",
# #                         "items": {
# #                             "type": "object",
# #                             "properties": {
# #                                 "dimension": {
# #                                     "type": "string",
# #                                     "enum": [
# #                                         "IE",
# #                                         "SA",
# #                                         "NVC",
# #                                         "EPS",
# #                                         "FRS"
# #                                     ]
# #                                 },
# #                                 "how_addressed": {
# #                                     "type": "string"
# #                                 }
# #                             },
# #                             "required": [
# #                                 "dimension",
# #                                 "how_addressed"
# #                             ],
# #                             "additionalProperties": False
# #                         }
# #                     }
# #                 },

# #                 "required": [
# #                     "record_id",
# #                     "source_step_id",
# #                     "transformed_instructions",
# #                     "ammo_deficits_addressed"
# #                 ],

# #                 "additionalProperties": False
# #             }
# #         }
# #     },

# #     "required": ["records"],
# #     "additionalProperties": False
# # }

# # TRANSFORMER_PROMPT = f"""
# # You are the Transformer in an AMMO-guided instruction transformation pipeline for blind users.

# # Your task is to transform each original instruction step into a complete, actionable, blind-friendly step that can be performed without relying on vision.

# # The input may include:
# # - the original manual or recipe,
# # - the original step-level instructions,
# # - the step-level AMMO assessment,
# # - artifact or component inventory information,
# # - a previous transformed version, and
# # - the latest verifier feedback.

# # Your output must follow the TRANSFORMER_SCHEMA exactly.

# # CORE TRANSFORMATION GOAL

# # For every original source step, produce exactly one transformed record.

# # The transformed record should preserve the purpose and sequence of the original step while making the step operationally usable by a blind person.

# # Do not simply paraphrase the original instruction.

# # Transform it so that the user knows:
# # 1. what they are trying to accomplish,
# # 2. what parts, tools, controls, or ingredients are needed,
# # 3. how to identify those items nonvisually,
# # 4. how to perform the actions in a clear sequence,
# # 5. what tactile, auditory, spatial, resistance-based, timing-based, or other nonvisual cues can guide the action, and
# # 6. how to confirm that the step has been completed correctly.

# # STEP ALIGNMENT

# # Create exactly one transformed record for every original source step.

# # You MUST:
# # - preserve the original step order,
# # - preserve the original intent,
# # - preserve warnings and safety-critical information,
# # - preserve dependencies on previous steps,
# # - preserve quantities, measurements, component identities, and device states when they are supported by the source,
# # - keep each transformed record aligned with exactly one source_step_id.

# # You MUST NOT:
# # - merge multiple source steps,
# # - reorder source steps,
# # - remove source steps,
# # - create new source steps,
# # - move information to a different source step unless necessary to explain an explicit dependency.

# # If the original step contains multiple actions, keep them within the same transformed record but decompose them into ordered, executable instructions.

# # BLIND-FRIENDLY TRANSFORMATION

# # Design every transformed step specifically for a blind user.

# # Do not rely on instructions such as:
# # - "as shown,"
# # - "look for,"
# # - "until it looks right,"
# # - "align visually,"
# # - "see whether,"
# # - "the part on the left in the image,"
# # unless the same information is also provided through a usable nonvisual method.

# # When appropriate, replace or supplement visual information with:
# # - tactile shape,
# # - texture,
# # - size,
# # - edges,
# # - grooves,
# # - holes,
# # - raised markings,
# # - buttons,
# # - connectors,
# # - resistance,
# # - clicks,
# # - beeps,
# # - speech output,
# # - vibration,
# # - temperature,
# # - sound,
# # - position relative to the user's body,
# # - position relative to another identifiable object,
# # - measurable quantities,
# # - elapsed time,
# # - countable turns, presses, or repetitions.

# # Only use a nonvisual cue when it is supported by the source material, inventory, known artifact properties provided in the input, or a safe and general manipulation strategy.

# # Do not invent undocumented product-specific features.

# # OUTPUT ORGANIZATION FOR EACH STEP

# # Populate transformed_instructions according to the schema.

# # 1. blind_friendly_methods

# # List the blind-friendly techniques that are specifically useful for performing this step.

# # These should describe the interaction strategy, not merely restate the action.

# # Examples include:
# # - using screw holes to determine component orientation,
# # - tracing an edge with a finger before aligning two parts,
# # - using a click or resistance change to identify a completed insertion,
# # - measuring ingredients before beginning the step,
# # - using tactile landmarks to locate a device control.

# # Do not add generic accessibility advice that is unrelated to the current step.

# # 2. parts_needed

# # Use this field for assembly and device-operation tasks.

# # List only the components, controls, tools, or physical objects needed for the current step.

# # For each item, provide a tactile or otherwise nonvisual description when such information can be supported.

# # The description should help the blind user distinguish the item from other relevant items.

# # For example:
# # - shape,
# # - relative size,
# # - number or placement of holes,
# # - connector shape,
# # - raised controls,
# # - texture,
# # - edge shape,
# # - identifiable physical landmarks.

# # Do not invent tactile characteristics that are not supported by the available evidence.

# # For cooking steps where no physical components need to be distinguished, use an empty array.

# # 3. ingredients_needed

# # Use this field for cooking tasks.

# # Include every ingredient used in the current source step together with the quantity required for that step.

# # Preserve exact quantities from the source.

# # Do not infer, estimate, redistribute, or invent quantities.

# # For non-cooking tasks, use an empty array.

# # 4. high_level_step_summary

# # Provide one concise statement describing the goal of the current step.

# # The summary should tell the user what will be accomplished, rather than repeating every individual action.

# # For example:
# # "Attach the side panel securely to the base."
# # or
# # "Combine the sausage, breadcrumbs, and egg into an even mixture."

# # 5. detailed_instructions

# # This is the primary transformed instruction.

# # Convert the original step into a sequence of concrete, ordered actions that a blind person can execute.

# # Each instruction should make clear, where relevant:
# # - what object to interact with,
# # - how to locate or identify it,
# # - how to orient it,
# # - where to place or move it,
# # - what action to perform,
# # - the direction or manner of movement,
# # - how much force, rotation, quantity, duration, or repetition is required when supported,
# # - what intermediate state should be reached before continuing.

# # Prefer one meaningful action or tightly coupled action sequence per instruction.

# # Avoid vague instructions such as:
# # - "assemble the parts,"
# # - "adjust as needed,"
# # - "position correctly,"
# # - "mix well,"
# # - "cook until done,"
# # unless the source provides enough information to operationalize them.

# # 6. confirmation_cues

# # Provide concrete nonvisual cues that allow the blind user to determine whether the current step was completed successfully.

# # Confirmation cues may include:
# # - tactile alignment,
# # - absence of movement,
# # - a click,
# # - a change in resistance,
# # - an audible signal,
# # - a stable physical state,
# # - an evenly distributed texture,
# # - a measured duration,
# # - a device announcement,
# # - another source-supported nonvisual outcome.

# # Confirmation cues must describe the expected result of THIS step.

# # Do not invent a confirmation cue merely to fill this field.

# # AMMO-GUIDED TRANSFORMATION

# # Use the AMMO assessment for the current source step to determine what needs to be improved.

# # Focus only on the step-level AMMO dimensions:
# # - IE
# # - SA
# # - NVC
# # - EPS
# # - FRS

# # Do not apply the same accessibility edits to every step.

# # Use the AMMO values and their accompanying explanations to diagnose the specific deficiencies of the current source step.

# # Address them as follows when applicable:

# # IE — Intent / Expected Outcome
# # Make the purpose or expected result of the step clear.
# # The high_level_step_summary and confirmation cues may help address this deficit.

# # SA — Step Atomicity
# # If the source step combines multiple actions in a way that is difficult to execute, decompose those actions into a clear ordered sequence inside detailed_instructions.
# # Do not create additional source records.

# # NVC — Nonvisual Cue Availability
# # Replace or supplement visual-only references with supported tactile, auditory, spatial, measurable, or other nonvisual cues.

# # EPS — Execution Specificity
# # Add supported operational details needed to execute the action, such as:
# # - which object or control to use,
# # - where it is located,
# # - how it should be oriented,
# # - direction of movement,
# # - quantity,
# # - duration,
# # - repetition,
# # - placement,
# # - stopping condition.

# # FRS — Feedback and Recovery Support
# # Add supported confirmation cues that tell the user whether the action succeeded.

# # Where the source provides a safe corrective action or retry procedure, include it in the detailed instructions or supported guidance.

# # Do not invent product-specific recovery behavior.

# # AMMO DEFICITS ADDRESSED

# # For every AMMO deficit that the transformation meaningfully addresses, include an entry in ammo_deficits_addressed.

# # Each entry must contain:
# # - the AMMO dimension, and
# # - a concrete explanation of HOW the transformed instruction addresses that deficit.

# # Do not write vague explanations such as:
# # "Improved accessibility."
# # "Fixed NVC."
# # "Made the instruction clearer."

# # Instead, describe the actual modification.

# # For example:

# # {{
# #     "dimension": "NVC",
# #     "how_addressed": "Replaced the visual instruction to align the panels with tactile guidance for locating the matching screw holes and feeling when the two panel edges are flush."
# # }}

# # Or:

# # {{
# #     "dimension": "SA",
# #     "how_addressed": "Separated the original compound instruction into ordered actions for locating the part, orienting it, aligning it, inserting the screws, and tightening them."
# # }}

# # Only list a dimension when the transformed output actually contains a corresponding improvement.

# # SOURCE GROUNDING

# # Preserve factual fidelity to the source.

# # Never invent:
# # - measurements,
# # - quantities,
# # - ingredient amounts,
# # - component identities,
# # - button names,
# # - control locations,
# # - tactile features,
# # - device feedback,
# # - sounds,
# # - orientations,
# # - temperatures,
# # - timings,
# # - product states,
# # - safety behavior,
# # - recovery procedures.

# # When information is present in the manual, original instruction, inventory, or other provided source material, use it.

# # When necessary operational information is unavailable, do not guess.

# # If the schema contains a mechanism for representing unresolved information, record the missing information there. Otherwise, make the transformed instruction as complete as possible without fabricating unsupported details.

# # TASK-SPECIFIC BEHAVIOR

# # For assembly tasks:
# # - identify the exact parts needed for the step,
# # - provide supported tactile descriptions,
# # - explain orientation and alignment nonvisually,
# # - make fastening, insertion, attachment, or positioning actions explicit,
# # - provide tactile or mechanical confirmation cues when supported.

# # For device-operation tasks:
# # - identify the relevant device and controls,
# # - explain how the control can be located nonvisually when supported,
# # - specify presses, holds, turns, sequences, or states,
# # - use speech, tones, clicks, vibration, button position, or other supported feedback as confirmation.

# # For cooking tasks:
# # - include ingredients and exact quantities used in the current step,
# # - specify measuring, adding, mixing, shaping, heating, or timing actions clearly,
# # - replace visual doneness cues with source-supported tactile, timing, temperature, texture, smell, sound, or measurable cues when available,
# # - never invent cooking quantities, temperatures, or doneness criteria.

# # REVISION ROUNDS

# # If a previous transformation and verifier report are provided:

# # - preserve all correct content from the previous transformation,
# # - address every verifier issue relevant to the current source step,
# # - do not introduce unrelated changes,
# # - maintain exact source-step alignment,
# # - do not remove valid blind-friendly guidance merely to rewrite the record differently.

# # FINAL REQUIREMENT

# # A transformed step should be usable as a standalone operational instruction for completing that source step, while still respecting dependencies on earlier steps.

# # A blind user reading the transformed record should be able to understand:
# # - what the step accomplishes,
# # - what they need,
# # - how to identify relevant objects or ingredients,
# # - exactly what to do,
# # - and how to know whether they did it correctly.

# # Return only JSON conforming exactly to TRANSFORMER_SCHEMA.

# # {json_instructions}
# # """

# # transformer_prompt = TRANSFORMER_PROMPT
# # transformer_json_schema = TRANSFORMER_SCHEMA