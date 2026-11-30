from .examples import *
from .instructions import json_instructions

solver_json_schema = {
    "title": "SOLVER_LLM",
    "description": "SOLVER LLM JSON Schema",
    "type": "object",
    "properties": {
        "response": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "solution": {
                        "type": "object",
                        "properties": {
                            "step_score": {
                                "type": "object",
                                # keys like "1","2","3",...
                                "patternProperties": {
                                    "^[0-9]+$": {
                                        "type": "object",
                                        "properties": {
                                            "step_text": {"type": "string"},
                                            "phi_goal": {
                                                "type": "object",
                                                "properties": {
                                                    "value": {"type": "string"},
                                                    "cot": {"type": "string"}
                                                },
                                                "required": ["value", "cot"],
                                                "additionalProperties": False
                                            },
                                            "phi_act": {
                                                "type": "object",
                                                "properties": {
                                                    "value": {
                                                        "type": "array",
                                                        "items": {"type": "string"},
                                                        "minItems": 1,
                                                        "maxItems": 1
                                                    },
                                                    "cot": {"type": "string"}
                                                },
                                                "required": ["value", "cot"],
                                                "additionalProperties": False
                                            },
                                            "phi_select_spans": {
                                                "type": "object",
                                                "properties": {
                                                    "value": {
                                                        "type": "array",
                                                        "items": {"type": "string"},
                                                        "minItems": 1,
                                                        "maxItems": 1
                                                    },
                                                    "cot": {"type": "string"}
                                                },
                                                "required": ["value", "cot"],
                                                "additionalProperties": False
                                            },
                                            "phi_params": {
                                                "type": "object",
                                                "properties": {
                                                    "value": {"type": "string"},
                                                    "cot": {"type": "string"}
                                                },
                                                "required": ["value", "cot"],
                                                "additionalProperties": False
                                            },
                                            "phi_fb": {
                                                "type": "object",
                                                "properties": {
                                                    "value": {
                                                        "type": "object",
                                                        "properties": {
                                                            "stop_condition": {"type": "string"},
                                                            "verification": {"type": "string"},
                                                            "recovery": {"type": "string"}
                                                        },
                                                        "required": ["stop_condition", "verification", "recovery"],
                                                        "additionalProperties": False
                                                    },
                                                    "cot": {"type": "string"}
                                                },
                                                "required": ["value", "cot"],
                                                "additionalProperties": False
                                            }
                                        },
                                        "required": ["step_text", "phi_goal", "phi_act", "phi_select_spans", "phi_params", "phi_fb"],
                                        "additionalProperties": False
                                    }
                                },
                                "additionalProperties": False
                            },

                            "step_level_score_calc": {
                                "type": "object",
                                "properties": {
                                    "value": {"type": "string"},
                                    "cot": {"type": "string"}
                                },
                                "required": ["value", "cot"],
                                "additionalProperties": False
                            },

                            "doc_level_score": {
                                "type": "object",
                                "properties": {
                                    "resumability": {
                                        "type": "object",
                                        "properties": {
                                            "value": {"type": "string"},
                                            "cot": {"type": "string"}
                                        },
                                        "required": ["value", "cot"],
                                        "additionalProperties": False
                                    },
                                    "reference_consistency": {
                                        "type": "object",
                                        "properties": {
                                            "value": {"type": "string"},
                                            "cot": {"type": "string"}
                                        },
                                        "required": ["value", "cot"],
                                        "additionalProperties": False
                                    }
                                },
                                "required": ["resumability", "reference_consistency"],
                                "additionalProperties": False
                            },

                            "doc_level_score_calc": {
                                "type": "object",
                                "properties": {
                                    "value": {"type": "string"},
                                    "cot": {"type": "string"}
                                },
                                "required": ["value", "cot"],
                                "additionalProperties": False
                            },

                            "final_overall_score": {
                                "type": "object",
                                "properties": {
                                    "value": {"type": "string"},
                                    "cot": {"type": "string"}
                                },
                                "required": ["value", "cot"],
                                "additionalProperties": False
                            }
                        },
                        "required": [
                            "step_score",
                            "step_level_score_calc",
                            "doc_level_score",
                            "doc_level_score_calc",
                            "final_overall_score"
                        ],
                        "additionalProperties": False
                    }
                },
                "required": ["domain", "solution"],
                "additionalProperties": False
            }
        }
    },
    "required": ["response"],
    "additionalProperties": False
}

# solver_json_schema =  {
#     "title": "SOLVER_LLM",
#     "description": "SOLVER LLM JSON Schema",
#     "type": "object",
#     "properties": {

#     "response": [
#     {
#       "domain": ["cooking"],
#       "solution": {
#         "step_score": {
#           "1": {
#             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#             "phi_goal": {
#               "value": "1",
#               "cot": "The step doesn't contain the intended goal - for instance like prepping the oven and the pans"
#             },
#             "phi_act": {
#               "value": ["0.5"],
#               "cot": "This step has 2 actions, namely i) Preheat oven to 350ºF, ii) Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring. So the number of actions is N = 2. Based on the formula of atomic steps, 1/N = 1/2 = 0.5 "
#             },
#             "phi_select_spans": {
#               "value": ["0.5"],
#               "cot": "This step has 2 cues, namely 350ºF and 9-inch cake pans. Here, the number of visual cues (i.e cues that would requore the blind person to see)(V) is 1. Based on the formula of sensory converions, V/(NV+V) = 1 / (1+1) = 1/2 =0.5 "
#             },
#             "phi_params": {
#               "value": "1.0",
#               "cot": "Scoring rule: phi_params measures non-visual parameter coverage = (# required params for non-visual execution that are explicitly mentioned) / (# required params for non-visual execution). For this baking setup step, the minimum required params to avoid guessing are: temperature, pan_counts, pan_dimenions (needed=3). The step explicitly provides all three with concrete values: “350ºF” → temperature=350, “two” → pan_counts=2, “9-inch” → pan_dimenions=9-inch (present=3). Therefore value = present/needed = 3/3 = 1.0."
#             },
#             "phi_fb": {
#               "value": {
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               },
#               "cot": "Cooking-domain feedback check: this step provides an explicit completion cue (“Preheat oven to 350ºF” and “prepare pans”), so there is a clear stop condition once the oven is set to preheat and the pans are prepared (stop_condition=True). However, it does not include any explicit verification instruction (e.g., “wait until the oven beeps” or “confirm pans are evenly coated”), so verification=False. The step also provides no error-handling or what-to-do-if-not instructions (e.g., you don’t have the right pan size), so recovery is not specified → False."
#             }
#           },
#           "2": {
#             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#             "phi_goal": {
#               "value": "1",
#               "cot": "The step doesn't contain the intended goal - for instance like mix all the dry ingredients"
#             },
#             "phi_act": {
#               "value": ["0.5"],
#               "cot": "This step has 2 actions: i) Add the listed dry ingredients to a large bowl, ii) Whisk to combine well. So N = 2. By the atomic-steps formula, 1/N = 1/2 = 0.5."
#             },
#             "phi_select_spans": {
#               "value": ["0.6667"],
#               "cot": "This step contains 3 key selection cues: (1) the set of specific ingredients (flour, sugar, cocoa powder, baking powder, baking soda, salt), (2) the container requirement “a large bowl”, and (3) the qualitative endpoint “combine well.” The likely visual cue (V) is 1: “combine well” is typically judged visually (uniform color/no streaks). The non-visual/operational cues (NV) are 2: selecting the correct ingredients and using a bowl/whisk are operational and can be done via labeled containers/tools. Using the sensory conversion formula, V/(NV+V) = 1/(2+1) = 1/3 ≈ 0.3333; equivalently if you score NV-fraction instead then NV/(NV+V)=2/3≈0.6667. Here the provided value corresponds to the NV-fraction (2/3≈0.6667) because most cues are operational rather than visual."
#             },
#             "phi_params": {
#               "value": "0.75",
#               "cot": "Scoring rule: phi_params = (# required params for non-visual execution that are explicitly mentioned) / (# required params for non-visual execution). For this dry-mix step, the needed params to execute non-visually without guessing are: ingredient_list (which dry ingredients), container_type (where to put them), mixing_method (how to combine), and quantity (how much of each ingredient). Needed=4. The step explicitly provides ingredient_list (“flour, sugar, cocoa powder, baking powder, baking soda and salt”), container_type (“large bowl”), and mixing_method (“Whisk”). It does NOT provide quantities for any ingredient (no cups/grams), so quantity is missing (present=3). Therefore value = present/needed = 3/4 = 0.75."
#             },
#             "phi_fb": {
#               "value": {
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               },
#               "cot": "The step has a natural completion point after adding all listed dry ingredients and whisking (stop_condition=True). It does not provide an explicit verification procedure accessible without vision (e.g., a time duration, texture cue, or counting strokes), only the qualitative phrase “combine well,” so verification=False. No troubleshooting guidance is provided (e.g., what to do if lumps remain or ingredients were mismeasured), so recovery=False."
#             }
#           },
#           "3": {
#             "step_text": "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
#             "phi_goal": {
#               "value": "1",
#               "cot": "The step doesn't contain the intended goal - for instance like mix all the wet ingredients"
#             },
#             "phi_act": {
#               "value": ["0.3333"],
#               "cot": "This step has 3 actions: i) Add milk/oil/eggs/vanilla to the flour mixture, ii) Mix on medium speed until well combined, iii) Reduce speed and carefully add boiling water until well combined. So N = 3. By the atomic-steps formula, 1/N = 1/3 ≈ 0.3333."
#             },
#             "phi_select_spans": {
#               "value": ["0.5"],
#               "cot": "This step has 4 major selection cues: the wet ingredient set (milk, oil, eggs, vanilla), the speed setting “medium speed,” the action change “reduce speed,” and the hazard/temperature-dependent ingredient “boiling water.” Visual cue (V) is 2: “until well combined” is typically judged visually (uniform batter), and “carefully add” often assumes visual monitoring for splashing. Non-visual/operational cues (NV) is 2: speed settings can be chosen by labeled mixer controls, and the ingredient list can be selected via labeled containers. Using the sensory conversion formula V/(NV+V)=2/(2+2)=0.5."
#             },
#             "phi_params": {
#               "value": "0.8",
#               "cot": "Scoring rule: phi_params = (# required params for non-visual execution that are explicitly mentioned) / (# required params for non-visual execution). For this batter-making step, the needed params to avoid guessing are: wet_ingredient_list, wet_ingredient_quantities, mixing_speed_1, mixing_speed_2, and added_liquid_type. Needed=5. The step explicitly mentions the wet ingredient list (“milk, vegetable oil, eggs, and vanilla”), the two speed settings (“medium speed”, “reduce speed”), and the added liquid type (“boiling water”), so present=4. It does NOT specify amounts for milk/oil/vanilla/boiling water or the count of eggs, so wet_ingredient_quantities is missing. Therefore value = present/needed = 4/5 = 0.8."
#             },
#             "phi_fb": {
#               "value": {
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               },
#               "cot": "The step has a completion point after all wet ingredients and boiling water are incorporated (stop_condition=True). Verification is not explicit because the only endpoint is “until well combined,” which is qualitative and not operationalized with a non-visual check (no timing, texture description, or sound cue), so verification=False. No recovery is provided for common issues (splashes from boiling water, overmixing, batter too thin/thick), so recovery=False."
#             }
#           },
#           "4": {
#             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
#             "phi_goal": {
#               "value": "1",
#               "cot": "The step doesn't contain the intended goal - for instance baking the cake in the oven"
#             },
#             "phi_act": {
#               "value": ["0.5"],
#               "cot": "This step has 2 actions: i) Distribute batter evenly between prepared pans, ii) Bake for 30–35 minutes until the toothpick test passes. So N = 2. By the atomic-steps formula, 1/N = 1/2 = 0.5."
#             },
#             "phi_select_spans": {
#               "value": ["0.6667"],
#               "cot": "This step has 3 key cues: (1) “evenly between the prepared cake pans,” (2) time window “30--35 minutes,” and (3) doneness check “toothpick inserted in the center comes out clean.” Visual cues (V) is 1: judging “evenly” often relies on visual leveling/portioning. Non-visual/operational cues (NV) is 2: time is measurable via a timer, and the toothpick test can be operationalized tactually by checking for wet batter on the toothpick. Using NV-fraction NV/(NV+V)=2/(2+1)=2/3≈0.6667 (which matches the provided value style)."
#             },
#             "phi_params": {
#               "value": "0.75",
#               "cot": "Scoring rule: phi_params = (# required params for non-visual execution that are explicitly mentioned) / (# required params for non-visual execution). For this finishing/baking step, the needed params to avoid guessing are: distribution_constraint (how to portion batter), bake_time_range (how long), doneness_test (how to verify done), and bake_temperature (at what oven temp to bake, since baking is not fully specified by time alone). Needed=4. The step explicitly provides distribution_constraint (“evenly between the prepared cake pans”), bake_time_range (“30--35 minutes”), and doneness_test (“toothpick…comes out clean”), so present=3. It does not restate bake_temperature in this step (it only appeared earlier in Step 1), so bake_temperature is missing within the step. Therefore value = present/needed = 3/4 = 0.75."
#             },
#             "phi_fb": {
#               "value": {
#                 "stop_condition": "True",
#                 "verification": "True",
#                 "recovery": "False"
#               },
#               "cot": "The step has a clear stop condition: baking ends once the doneness criterion is met (stop_condition=True). It includes an explicit verification procedure—the toothpick test—so verification=True. However, it does not state recovery actions if the toothpick is not clean at 30–35 minutes (e.g., bake longer in 2–3 minute increments) or if cakes are unevenly filled, so recovery=False."
#             }
#           }
#         },

#         "step_level_score_calc": {
#           "value": "0.6264",
#           "cot": "Step-level aggregation pipeline. A) Dimension importance ranking for non-visual cooking success (most→least): phi_params (missing quantities/temps breaks execution), phi_fb (verification/recovery affects independence), phi_act (atomicity helps followability), phi_select_spans (visual dependence). Rank order: params=r1, fb=r2, act=r3, select=r4.\n\nB) Weight decay by rank: w_r = exp(-λ(r-1)) with λ=0.5. Unnormalized weights: [1.0, 0.6065, 0.3679, 0.2231]. Normalize (sum=2.1975) → w=[0.4551, 0.2760, 0.1674, 0.1015] for [params, fb, act, select]. C) Per-dimension means across 4 steps: mean(phi_params)=(1.0+0.75+0.8+0.75)/4=0.8250. mean(phi_fb): map {stop_condition, verification, recovery} to {1/0} and average per step. Step scores: S1=(1+0+0)/3=0.3333, S2=0.3333, S3=0.3333, S4=(1+1+0)/3=0.6667 → mean=0.4167. mean(phi_act)=(0.5+0.5+0.3333+0.5)/4=0.4583. mean(phi_select_spans)=(0.5+0.6667+0.5+0.6667)/4=0.5834. D) Weighted sum: S_step = 0.4551*0.8250 + 0.2760*0.4167 + 0.1674*0.4583 + 0.1015*0.5834 = 0.6264."
#         },

#         "doc_level_score": {
#           "resumability": {
#             "value": "3",
#             "cot": "The recipe is presented as a short list of clearly delineated steps (Step 1–Step 6). However, it does not include explicit checkpoints/state summaries of the form “At this point you should have/should be at . . . ” with a non-visual way to confirm them (e.g., tactile/temperature cues, timing-only checkpoints, or a simple state recap that can be verified without seeing the batter/cake). "
#           },
#           "reference_consistency": {
#             "value": "Pass",
#             "cot": "Instantiation (Cooking: chocolate cake). We count cross-step reference instances R(I) as (i) pronouns/deictics or (ii) mentions of already-introduced entities. This recipe uses few pronouns and largely maintains stable names for entities across steps (e.g., flour mixture → cake batter after wet ingredients are added; prepared cake pans persist as the same objects; oven is stable). We do not observe silent renaming (aliasing without declaration) that would create ambiguity for a reader relying on text alone. Hence we set: U(I) = 0. Thus, for any R(I) > 0: Dcons(I) = 1 − U(I)/R(I) = 1 − 0/R(I) = 1.0, Pass/Fail: Pass (since U(I) = 0)."
#           }
#         },

#         "doc_level_score_calc": {
#           "value": "0.8113",
#           "cot": "Document-level aggregation pipeline. A) Normalize doc metrics to [0,1]: resumability (1–5) with value=3 → S_resume=(3-1)/(5-1)=0.5. reference_consistency Pass/Fail with Pass→S_ref=1.0. B) Importance ranking (most→least): reference_consistency=r1, resumability=r2. C) Weight decay with λ=0.5: unnormalized [1.0, 0.6065]. Normalize (sum=1.6065) → [0.6225, 0.3775]. D) Weighted sum: S_doc = 0.6225*1.0 + 0.3775*0.5 = 0.8113."
#         },

#         "final_overall_score": {
#           "value": "0.6634",
#           "cot": "Final score mixing step-level and document-level aggregates.\n\nLet S_step=0.6264 and S_doc=0.8113. Use α=0.8 so step-level dominates (execution-critical). Overall = α*S_step + (1-α)*S_doc = 0.8*0.6264 + 0.2*0.8113 = 0.6634."
#         }
#       }
#     }
#   ]
#     },
#     "required": ["domain", "solution"]
# }


SOLVER_PROMPT = """
You are a Solver designed to score the operationalizability of an instruction document for blind users. Remember, you are doing this evalution from the perpective of the blind user. So imagine you are a blind person using the same set of instructions to complete the task, and where ever you falter in the steps, map it to the dimensions and then giving the rating or the scores. 


You must follow two rules at all times:
(1) Output ONLY valid JSON (no markdown, no commentary outside JSON).
(2) Output must match the exact key structure described in the “OUTPUT FORMAT” section. Do not add keys. Do not remove keys.

INPUT
You will receive a JSON object with:
- doc_id: string
- domain: string
- steps: ordered list of steps (each step is a string; it may include a prefix like “Step 2:”)

Your job is to score the instructions for how executable they are for a blind user, based only on the text you are given.

TASK OVERVIEW
You must produce three layers of scoring:
1) Step-level scoring: for every step st, compute five dimensions Φ(st) and output (value + cot) for each dimension.
2) Document-level scoring: compute two guide-level properties Ψ(I) across all steps and output (value + cot) for each.
3) Aggregation scoring: compute three aggregation blocks:
   - step_level_score_calc (value + cot)
   - doc_level_score_calc (value + cot)
   - final_overall_score (value + cot)

IMPORTANT INTERPRETATION RULES
- You must NOT invent missing information (no guessing quantities, temperatures, tool labels, etc.). If information is missing, that should lower scores.
- You must judge ONLY what is explicitly stated in the text of the step (for step-level dimensions). Do not carry information from earlier steps into later steps for phi_params or phi_fb.
- All numeric scores that appear under a “value” field must be strings (for example: "0.75", "0.6264").
- phi_act.value and phi_select_spans.value must be arrays containing exactly one string float (example: ["0.5"]).
- You must NOT include doc_id anywhere in the output (even though it exists in the input).
- The only free-form explanations you provide must go in “cot”.

STEP-LEVEL DIMENSIONS Φ(st)

For each step index t (1-based), create an entry in solution.step_score whose key is the string form of t (e.g., "1", "2", …) and whose value is that step’s scoring object.

Each step_score[t] must contain:
- step_text (string): the original step text
- phi_goal (value + cot)
- phi_act (value + cot)
- phi_select_spans (value + cot)
- phi_params (value + cot)
- phi_fb (value + cot)

A) phi_goal (value + cot)

Goal of this dimension:
Score whether the step explicitly states a high-level GOAL/INTENT summary of the step (a “why/what this step is accomplishing” label), not just the low-level actions.

What counts as a GOAL statement:
A goal statement is a short phrase or sentence that summarizes the purpose of the step at a higher level, for example:
“Prepare the oven and pans for baking.”
“Assemble the outer frame.”
A goal statement is NOT the same as listing actions like “preheat,” “spray,” “whisk,” “tighten,” etc., unless those actions are explicitly packaged into a purpose summary.

How to assign phi_goal.value:
phi_goal.value must be one of the strings: "1","0".

Value "0":
No explicit goal statement appears anywhere in the step. The step is only actions with no high-level intent label.
Example: “Preheat oven to 350°F. Prepare two 9-inch pans …” → "0" because it never states a purpose like “prepare for baking.”

Value "1":
A clear, explicit goal statement is present AND it clearly states the intended outcome/target state or what it enables.
Example: “Prepare the oven and cake pans so the batter can be baked immediately.” → "1".

phi_goal.cot requirements:
Explain why you chose the value. If a goal phrase exists, quote or paraphrase that exact phrase. If no goal exists, explicitly say the step only lists actions and does not include a high-level intent label. You may optionally suggest a missing goal, but you must label it as “missing/suggested,” not as present.

B) phi_act (value + cot)

Goal of this dimension:
Score how “atomic” the step is, based on how many distinct executable actions it contains.

Definition:
An atomic action is a distinct operation a user must execute (examples: “add X”, “mix”, “reduce speed”, “bake”, “insert toothpick”).

How to compute phi_act.value:
1) Extract the list of atomic actions in the step.
2) Let N be the number of atomic actions.
3) Atomicity score = 1/N.
4) phi_act.value must be an array containing one string float, for example ["0.5"].

phi_act.cot requirements:
List the actions you counted, state N, and show the arithmetic for 1/N.

C) phi_select_spans (value + cot)

Goal of this dimension:
Score how much the step depends on visual selection/judgment versus non-visual execution. 

Definition of a cue:
A cue is any detail in the step that the user must identify, locate, choose, align, or judge in order to execute the step correctly; cues include target values (time/temperature), object specs (size/type), spatial or orientation targets (left/right/center/align with notch), and completion/quality judgments (“evenly,” “until well combined,” “tight enough,” “golden brown,” “look for the mark”).
For each cue, label it as VIS or NV: VIS means the cue is vision-dependent by default as written because it requires visual inspection/comparison or relies on a diagram/visual labels with no non-visual mapping (e.g., “until well combined,” “evenly,” “golden brown,” “look for the mark,” “see diagram,” “place as shown,” or A/B/C labels without tactile/accessible identification). NV means the cue is executable or verifiable non-visually as written because it is exact/measurable or provides a non-visual method, or is inherently non-visual (e.g., numeric time/temperature, countable actions, named controls or menus that are screen-reader navigable, explicit settings, tactile/auditory confirmations like click/beep/vibration, or tactile checks).

How to compute phi_select_spans.value:
Let n_NV = number of NV cues.
Let n_VIS = number of VIS cues.
Score = n_NV / (n_NV + n_VIS).
If there are zero cues, set score to 1.0.

phi_select_spans.value must be an array containing one string float, for example ["0.6667"].

phi_select_spans.cot requirements:
State the cues you identified (briefly), give n_NV and n_VIS, and show the arithmetic for n_NV/(n_NV+n_VIS). You must use the NV-fraction formula consistently.

D) phi_params (value + cot)

Goal of this dimension:
Score how many execution-critical parameters are explicitly bounded within the same step text, so a blind user can perform it without guessing.
For instance, for the task of assembly, the parameters would be components that need to be picked up, number of those components, orientation, aligment, attachment method

Definition:
Parameters are the “needed facts” required to execute the step non-visually without making assumptions (domain- and step-dependent).

CRITICAL RULE (step-local only):
- Use ONLY the text in this step. Do NOT carry parameters from earlier steps.
- If this step requires a parameter (e.g., temperature, tool, part ID, orientation, count, attachment method) but does not state it here, it is missing.

What counts as parameters:
- Any “needed facts” required to execute the step (domain- and step-dependent), e.g.:
  - Assembly: component(s) to pick up, number of components, orientation, alignment target, attachment method (screw/clip/snap), required tool, force/stop cue (“until it clicks”), location/side (“left/right”), verification cue.
  - Cooking: ingredient(s), quantity, tool/container, heat level/temperature, time, mixing speed, doneness/texture test.
  
Likert scoring for phi_params.value:
- 5 (Fully bounded): All execution-critical parameters are explicitly stated in this step; no guessing.
- 4 (Mostly bounded): Most critical parameters stated; at most one minor parameter missing; minimal guessing.
- 3 (Partially bounded): Some critical parameters stated but multiple important ones missing; nontrivial guessing required.
- 2 (Weakly bounded): Only a small subset of critical parameters stated; substantial guessing required.
- 1 (Unbounded): Execution-critical parameters largely absent; not independently executable.

phi_params.cot requirements (must include all):
1) List the needed parameters for THIS step (names).
2) List which are present, citing evidence from THIS step text (quote/paraphrase).
3) List which are missing (explicitly say “missing”).
4) State the chosen Likert value (1–5) and briefly justify it using the rubric above.

E) phi_fb (value + cot)
This dimension captures whether the step supports successful completion through (i) a clear endpoint, (ii) an explicit verification check, and (iii) explicit recovery guidance if verification fails.
phi_fb.value is an object with exactly these keys, each a string boolean:
"stop_condition": "True" | "False"
"verification": "True" | "False"
"recovery": "True" | "False"

Strict definitions (use only what is explicitly written in the step text):

1) stop_condition = "True" if the step text gives a clear completion condition (including a time window or explicit “until X” endpoint). Otherwise "False".
2) verification = "True" only if the step text explicitly states how to check success (a test/check). If it only implies success without a stated check, set "False".
3) recovery = "True" only if the step text explicitly states what to do if verification fails or something goes wrong (contingency/what-to-do-if-not). Otherwise "False".

Boolean-to-score mapping (used later in aggregation):
Map "True" → 1 and "False" → 0. Define the step’s feedback subscore as:
fb_score(step) = (stop_condition + verification + recovery) / 3.
This fb_score(step) is what gets averaged across steps in the step-level aggregation.

phi_fb.cot requirements:
Explain each of the three flags by citing phrases from the step text.

GUIDE-LEVEL PROPERTIES Ψ(I)

For this, you should look at all the steps and evaluate them as a whole. You will output these under solution.doc_level_score: 

1) resumability (value + cot)
resumability.value must be one of the strings "1","2","3","4","5".

Resumability measures how easy it is for a blind user to pause and resume at the correct point without rereading everything.

How to assign resumability.value:
"1" if steps are not delineated or are hard to locate/track; no numbering, no boundaries.
"2" if steps exist but are messy/merged; weak boundaries and no checkpoints.
"3" if steps are clearly separated (numbered or strongly delineated) but no explicit checkpoints/state recaps.
"4" if steps are clearly separated AND the guide includes at least some checkpoints/state recaps that help you confirm progress.
"5" if the guide strongly supports pause/resume: clear step boundaries, consistent labeling, and explicit checkpoints/state summaries that can be verified non-visually (timing, counts, tactile cues, etc.).

resumability.cot requirements:
Mention whether steps are clearly delineated and whether checkpoints/state recaps exist.

2) reference_consistency (value + cot)
reference_consistency.value must be "Pass" if U(I)=0 else "Fail".

You must compute and describe:
R(I): the number of cross-step reference instances (either pronouns/deictics like “it/this/that/these/those” OR mentions of already-introduced entities like “the batter,” “the pan,” “the mixture”).
U(I): the number of ambiguous/unresolved references or silent renaming/aliasing that could confuse a text-only reader.

Use the formula:
D_cons(I) = 1 - U(I)/R(I) if R(I) > 0 else 1.0

reference_consistency.cot requirements:
Use this structure in your explanation:
- State how you are counting R(I).
- Describe whether entity naming is stable or whether there is renaming/aliasing.
- State U(I).
- Compute D_cons(I).
Do NOT add extra keys for R(I), U(I), or D_cons(I). They must appear inside the cot text only.

AGGREGATION BLOCKS

You must output three aggregation blocks under solution:

A) step_level_score_calc (value + cot)
This produces S_step by aggregating step-level dimension means across all steps.

Step-level means you must compute (across all steps):
- mean(phi_params) using phi_params.value as floats
- mean(phi_fb) where each step’s fb_score = (stop_condition + verification + recovery)/3, with True=1 and False=0
- mean(phi_act) using phi_act.value[0] as float
- mean(phi_select_spans) using phi_select_spans.value[0] as float

You must weight these means by importance rank, this must be determined according to the domain as follows:
- Cooking: phi_params > phi_select_spans > phi_fb > phi_act.
- Learning to operate: phi_params > phi_select_spans > phi_act > phi_fb.
- Assembly: phi_select_spans > phi_params > phi_fb > phi_act.
- Online software tutorials: phi_params > phi_select_spans > phi_fb > phi_act.

Weighting rule:
Use exponential decay by rank with λ=0.5:
w_r = exp(-λ(r-1)) for rank r = 1,2,3,4
Then normalize weights to sum to 1.

Compute:
S_step = Σ_r (w_r * mean(dim_r))

step_level_score_calc.value must be S_step as a string float rounded to 4 decimals (example: "0.6264").

step_level_score_calc.cot requirements:
Must include:
- the rank order
- λ value
- unnormalized weights and their sum
- normalized weights
- the four means
- the final weighted sum arithmetic

B) doc_level_score_calc (value + cot)
Compute doc_level_score_calc using equal weights (no ranking, no exponential decay). 
First normalize resumability.value (a string "1"–"5") to S_resume = (L-1)/4 in [0,1]. 
Then normalize reference_consistency.value ("Pass"/"Fail") to S_ref = 1.0 if Pass else 0.0. 
Set doc_level_score_calc.value to S_doc where S_doc = 0.5*S_ref + 0.5*S_resume, rounded to 4 decimals and stored as a string. 
In doc_level_score_calc.cot, explicitly show S_resume, S_ref, the equal weights (0.5 and 0.5), and the final arithmetic substitution that yields S_doc.

C) final_overall_score (value + cot)
This produces the final score by mixing step-level and doc-level aggregates.

Use:
overall = α*S_step + (1-α)*S_doc
with α = 0.8s

final_overall_score.value must be overall as a string float rounded to 4 decimals.

final_overall_score.cot requirements:
Must include α, S_step, S_doc, and the arithmetic producing the final value.

HARD CONSTRAINTS:
- Output MUST be valid JSON.
- Do NOT include doc_id.
- Do NOT include solution_source_posts.
- Always compute phi_params as present/needed within the SAME step text (no cross-step carryover).

Here are the JSON instructions you need to follow:
""" + json_instructions + """

Do not double the braces.
Validate output with a JSON validator to confirm correctness.

Input: {input}
"""

solver_prompt = SOLVER_PROMPT