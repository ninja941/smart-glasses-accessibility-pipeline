# # # reviewer_few_shot_examples = """
# # # Here are some examples.

# # # Example 1 (Good: math + interpretation are consistent)

# # # Solver input:
# # # {{
# # #   "doc_id": "chocolate_cake",
# # #   "domain": "cooking",
# # #   "steps": [
# # #     "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# # #     "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
# # #   ]
# # # }}

# # # Solver output:
# # # {{
# # #   "response": [
# # #     {{
# # #       "domain": ["cooking"],
# # #       "solution": {{
# # #         "step_score": {{
# # #           "1": {{
# # #             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# # #             "phi_goal": {{
# # #               "value": "1",
# # #               "cot": "No explicit goal label like 'Prepare the oven and pans for baking' appears; it only lists actions."
# # #             }},
# # #             "phi_act": {{
# # #               "value": ["0.5"],
# # #               "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans by spraying/buttering/flouring. N=2 so 1/N=0.5."
# # #             }},
# # #             "phi_select_spans": {{
# # #               "value": ["1.0"],
# # #               "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0."
# # #             }},
# # #             "phi_params": {{
# # #               "value": "1.0",
# # #               "cot": "Needed params: temperature, pan_count, pan_size (needed=3). Present in-step: 350ºF, two, 9-inch (present=3). 3/3=1.0."
# # #             }},
# # #             "phi_fb": {{
# # #               "value": {{
# # #                 "stop_condition": "True",
# # #                 "verification": "False",
# # #                 "recovery": "False"
# # #               }},
# # #               "cot": "Stop condition exists (oven set + pans prepared). No explicit verification or recovery."
# # #             }}
# # #           }},
# # #           "2": {{
# # #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# # #             "phi_goal": {{
# # #               "value": "1",
# # #               "cot": "No explicit goal label like 'Mix the dry ingredients' appears; it only lists actions."
# # #             }},
# # #             "phi_act": {{
# # #               "value": ["0.5"],
# # #               "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5."
# # #             }},
# # #             "phi_select_spans": {{
# # #               "value": ["0.6667"],
# # #               "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 so score=2/(2+1)=0.6667."
# # #             }},
# # #             "phi_params": {{
# # #               "value": "0.75",
# # #               "cot": "Needed params: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). Missing: quantities. 3/4=0.75."
# # #             }},
# # #             "phi_fb": {{
# # #               "value": {{
# # #                 "stop_condition": "True",
# # #                 "verification": "False",
# # #                 "recovery": "False"
# # #               }},
# # #               "cot": "Stop condition exists. No explicit verification method beyond vague 'combine well'. No recovery."
# # #             }}
# # #           }}
# # #         }},
# # #         "step_level_score_calc": {{
# # #           "value": "0.0000",
# # #           "cot": "placeholder"
# # #         }},
# # #         "doc_level_score": {{
# # #           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
# # #           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; D_cons=1.0." }}
# # #         }},
# # #         "doc_level_score_calc": {{
# # #           "value": "0.0000",
# # #           "cot": "placeholder"
# # #         }},
# # #         "final_overall_score": {{
# # #           "value": "0.0000",
# # #           "cot": "placeholder"
# # #         }}
# # #       }}
# # #     }}
# # #   ]
# # # }}

# # # Reviewer output (YOUR expected format):
# # # [
# # #   {{
# # #     "doc_id": "chocolate_cake",
# # #     "pr_score": 0.95,
# # #     "or_score": 0.90,
# # #     "feedback": "PR: The solver's per-step judgments are mostly faithful to the step text and its own formulas. phi_goal=1 is correct because no explicit high-level goal label appears; the CoT correctly distinguishes actions from a goal statement. phi_select_spans uses NV/(NV+VIS) consistently and matches the counted cues. phi_params correctly treats quantities as missing in Step 2 and does not borrow parameters from Step 1. OR: The review is mostly aligned with blind-operationalizability: it flags vague endpoints like 'combine well' as verification-missing. One concern: Step 1's phi_select_spans=1.0 may be optimistic because 'prepare pans by spraying/buttering/flouring' assumes the user can confirm full coverage; the solver correctly sets verification=False, but the select/verification discussion could acknowledge non-visual difficulty explicitly.",
# # #     "actions": [
# # #       "In Step 1, update phi_select_spans.cot to acknowledge that 'even coating' is not operationalized; keep n_VIS=0 if you treat cues as specified objects/settings, but explicitly note in CoT that non-visual confirmation is missing.",
# # #       "In Step 2, strengthen phi_fb.cot by stating that 'combine well' is a visual-default endpoint unless operationalized with timing/texture cues; keep verification=False."
# # #     ]
# # #   }}
# # # ]

# # # Example 2 (Bad: formula mismatch + accessibility omission)

# # # Solver input:
# # # {{
# # #   "doc_id": "chocolate_cake",
# # #   "domain": "cooking",
# # #   "steps": [
# # #     "Step 4: Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean."
# # #   ]
# # # }}

# # # Solver output:
# # # {{
# # #   "response": [
# # #     {{
# # #       "domain": ["cooking"],
# # #       "solution": {{
# # #         "step_score": {{
# # #           "4": {{
# # #             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
# # #             "phi_goal": {{
# # #               "value": "4",
# # #               "cot": "Goal is to bake the cake."
# # #             }},
# # #             "phi_act": {{
# # #               "value": ["0.5"],
# # #               "cot": "Two actions, so 1/2."
# # #             }},
# # #             "phi_select_spans": {{
# # #               "value": ["0.3333"],
# # #               "cot": "Three cues total, NV=2, VIS=1, so V/(NV+V)=1/3=0.3333."
# # #             }},
# # #             "phi_params": {{
# # #               "value": "1.0",
# # #               "cot": "All needed parameters are present."
# # #             }},
# # #             "phi_fb": {{
# # #               "value": {{
# # #                 "stop_condition": "True",
# # #                 "verification": "True",
# # #                 "recovery": "True"
# # #               }},
# # #               "cot": "Toothpick test verifies. If not done, bake longer."
# # #             }}
# # #           }}
# # #         }},
# # #         "step_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
# # #         "doc_level_score": {{
# # #           "resumability": {{ "value": "3", "cot": "placeholder" }},
# # #           "reference_consistency": {{ "value": "Pass", "cot": "placeholder" }}
# # #         }},
# # #         "doc_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
# # #         "final_overall_score": {{ "value": "0.0000", "cot": "placeholder" }}
# # #       }}
# # #     }}
# # #   ]
# # # }}

# # # Reviewer output (YOUR expected format):
# # # [
# # #   {{
# # #     "doc_id": "chocolate_cake",
# # #     "pr_score": 0.30,
# # #     "or_score": 0.35,
# # #     "feedback": "PR: The solver is internally inconsistent and fabricates information. It states phi_select_spans uses NV/(NV+VIS) in the solver specification, but here it calculates V/(NV+V) and outputs 0.3333; that is a formula mismatch relative to your required definition. It also sets phi_params=1.0 without listing needed vs present parameters; importantly the bake temperature is not restated in this step, so claiming full parameter coverage is not supported by the step text. It also sets phi_fb.recovery=True and claims 'bake longer' even though the step text does not provide any recovery instruction; that is invented. OR: The step contains an explicit verification check (toothpick), but it still has a blind-operationalizability gap: 'distribute evenly' is visually anchored and is not operationalized with a non-visual method (e.g., weight/volume split). The solver fails to flag that difficulty and incorrectly marks recovery as present.",
# # #     "actions": [
# # #       "Fix phi_select_spans to ALWAYS use NV/(NV+VIS); with NV=2 and VIS=1 the value should be 2/3≈0.6667, and the CoT must show n_NV, n_VIS, and the NV-fraction arithmetic.",
# # #       "Change phi_params to present/needed within this step only: include bake_temperature as a needed param and mark it missing if not explicitly stated; recompute present/needed accordingly.",
# # #       "Set phi_fb.recovery to 'False' unless the step explicitly states what to do if the toothpick is not clean; remove the invented recovery sentence from CoT.",
# # #       "In phi_select_spans and/or phi_params CoT, explicitly call out that 'evenly distribute' is visually anchored and provide an actionable non-visual alternative suggestion as a missing item (e.g., split batter by weight or by equal volume measures)."
# # #     ]
# # #   }}
# # # ]
# # # """

# # reviewer_few_shot_examples = """
# # Here are some examples.

# # ========================
# # Example 1 (Good reviewer: minor OR improvements; PR high)
# # ========================

# # Solver input:
# # {{
# #   "doc_id": "chocolate_cake",
# #   "domain": "cooking",
# #   "steps": [
# #     "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #     "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
# #   ]
# # }}

# # Solver output:
# # {{
# #   "response": [
# #     {{
# #       "domain": ["cooking"],
# #       "solution": {{
# #         "step_score": {{
# #           "1": {{
# #             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #             "phi_goal": {{ "value": "1", "cot": "No explicit goal label appears; only actions are listed." }},
# #             "phi_act": {{ "value": ["0.5"], "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans. N=2 so 1/N=0.5." }},
# #             "phi_select_spans": {{ "value": ["1.0"], "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 => 2/(2+0)=1.0." }},
# #             "phi_params": {{ "value": "1.0", "cot": "Needed: temperature, pan_count, pan_size (needed=3). Present: 350ºF, two, 9-inch (present=3). 3/3=1.0." }},
# #             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "False", "recovery": "False" }}, "cot": "Stop condition exists; no explicit verification or recovery." }}
# #           }},
# #           "2": {{
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": {{ "value": "1", "cot": "No explicit goal label appears; only actions are listed." }},
# #             "phi_act": {{ "value": ["0.5"], "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5." }},
# #             "phi_select_spans": {{ "value": ["0.6667"], "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 => 2/(2+1)=0.6667." }},
# #             "phi_params": {{ "value": "0.75", "cot": "Needed: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). 3/4=0.75." }},
# #             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "False", "recovery": "False" }}, "cot": "Stop condition exists. 'Combine well' is not an explicit non-visual verification. No recovery." }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{
# #           "value": "0.6585",
# #           "cot": "Weights (λ=0.5): [1.0,0.6065,0.3679,0.2231] normalized -> [0.4551,0.2760,0.1674,0.1015]. Means: params=0.8750, fb=0.3333, act=0.5000, select=0.8334. Weighted sum=0.6585."
# #         }},
# #         "doc_level_score": {{
# #           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
# #           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; Pass." }}
# #         }},
# #         "doc_level_score_calc": {{
# #           "value": "0.8113",
# #           "cot": "S_resume=(3-1)/4=0.5; S_ref=1.0. Weights [1.0,0.6065] -> [0.6225,0.3775]. S_doc=0.8113."
# #         }},
# #         "final_overall_score": {{
# #           "value": "0.6890",
# #           "cot": "Overall=0.8*0.6585 + 0.2*0.8113 = 0.6890."
# #         }}
# #       }}
# #     }}
# #   ]
# # }}

# # Reviewer output (expected format):
# # {{
# #   "response": [
# #     {{
# #       "doc_id": "chocolate_cake",
# #       "pr_score": 0.95,
# #       "or_score": 0.90,
# #       "feedback": "PR: Schema valid; values match stated computations; VIS/NV calls are consistent with the rubric (e.g., 'combine well' treated as VIS-default). OR: Mostly blind-centered, but Step 1 could explicitly note that pan coating has no non-visual confirmation method in the text.",
# #       "actions": [
# #         "In Step 1 phi_select_spans.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): the step does not provide a non-visual way to confirm full/consistent pan coating (no tactile/time/count-based check).'",
# #         "In Step 2 phi_fb.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): replace visual-default \"combine well\" with a measurable endpoint (e.g., whisk for X seconds or count strokes) to enable non-visual verification.'"
# #       ]
# #     }}
# #   ]
# # }}

# # ========================
# # Example 2 (Bad solver output: formula mismatch + invented recovery; reviewer must issue concrete actions)
# # ========================

# # Solver input:
# # {{
# #   "doc_id": "cake_step4",
# #   "domain": "cooking",
# #   "steps": [
# #     "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean."
# #   ]
# # }}

# # Solver output:
# # {{
# #   "response": [
# #     {{
# #       "domain": ["cooking"],
# #       "solution": {{
# #         "step_score": {{
# #           "1": {{
# #             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
# #             "phi_goal": {{ "value": "4", "cot": "Goal is to bake the cake." }},
# #             "phi_act": {{ "value": ["0.5"], "cot": "Two actions, so 1/2." }},
# #             "phi_select_spans": {{ "value": ["0.3333"], "cot": "Three cues total, NV=2, VIS=1, so V/(NV+V)=1/3=0.3333." }},
# #             "phi_params": {{ "value": "1.0", "cot": "All needed parameters are present." }},
# #             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "True", "recovery": "True" }}, "cot": "Toothpick test verifies. If not done, bake longer." }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
# #         "doc_level_score": {{
# #           "resumability": {{ "value": "3", "cot": "placeholder" }},
# #           "reference_consistency": {{ "value": "Pass", "cot": "placeholder" }}
# #         }},
# #         "doc_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
# #         "final_overall_score": {{ "value": "0.0000", "cot": "placeholder" }}
# #       }}
# #     }}
# #   ]
# # }}

# # Reviewer output (expected format):
# # {{
# #   "response": [
# #     {{
# #       "doc_id": "cake_step4",
# #       "pr_score": 0.25,
# #       "or_score": 0.30,
# #       "feedback": "PR: Multiple hard failures. phi_select_spans.cot uses the wrong formula (it uses V/(NV+V) instead of NV/(NV+VIS)). phi_fb.recovery is marked True and claims 'bake longer' even though the step text provides no recovery instruction. Aggregates are placeholders and inconsistent with required computations. OR: The step has a non-visual verification (toothpick), but 'evenly distribute' is visually anchored and not operationalized with a non-visual method.",
# #       "actions": [
# #         "In Step 1 phi_select_spans.cot, reclassify the computation to use NV/(NV+VIS) (not V/(NV+V)), then recompute phi_select_spans.value and update the arithmetic in cot (with n_NV=2, n_VIS=1 => 2/(2+1)=0.6667).",
# #         "In Step 1 phi_fb.value.recovery, change 'True' to 'False' because the step text does not provide explicit what-to-do-if-not guidance.",
# #         "In Step 1 phi_fb.cot, replace the sentence 'If not done, bake longer.' with 'No recovery is provided in the step text (it does not say what to do if the toothpick is not clean).'.",
# #         "In Step 1 phi_params.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): \"evenly\" is visually anchored; suggest splitting batter by weight or equal-volume measures to make it non-visual.'",
# #         "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches.",
# #         "In doc_level_score_calc, recompute according to the rules and update doc_level_score_calc.value and doc_level_score_calc.cot so the math matches.",
# #         "In final_overall_score, recompute overall=0.8*S_step+0.2*S_doc and update final_overall_score.value and final_overall_score.cot so the math matches."
# #       ]
# #     }}
# #   ]
# # }}
# # """

# reviewer_few_shot_examples = """
# Here are some examples.

# ========================
# Example 1 (Good reviewer: PR high; OR metric-validity high)
# ========================

# Solver input:
# {{
#   "doc_id": "chocolate_cake",
#   "domain": "cooking",
#   "steps": [
#     "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#     "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
#   ]
# }}

# Solver output:
# {{
#   "response": [
#     {{
#       "domain": ["cooking"],
#       "solution": {{
#         "step_score": {{
#           "1": {{
#             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#             "phi_goal": {{ "value": "1", "cot": "No explicit goal label appears; only actions are listed." }},
#             "phi_act": {{ "value": ["0.5"], "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans. N=2 so 1/N=0.5." }},
#             "phi_select_spans": {{ "value": ["1.0"], "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 => 2/(2+0)=1.0." }},
#             "phi_params": {{ "value": "1.0", "cot": "Needed: temperature, pan_count, pan_size (needed=3). Present: 350ºF, two, 9-inch (present=3). 3/3=1.0." }},
#             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "False", "recovery": "False" }}, "cot": "Stop condition exists; no explicit verification or recovery." }}
#           }},
#           "2": {{
#             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#             "phi_goal": {{ "value": "1", "cot": "No explicit goal label appears; only actions are listed." }},
#             "phi_act": {{ "value": ["0.5"], "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5." }},
#             "phi_select_spans": {{ "value": ["0.6667"], "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 => 2/(2+1)=0.6667." }},
#             "phi_params": {{ "value": "0.75", "cot": "Needed: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). 3/4=0.75." }},
#             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "False", "recovery": "False" }}, "cot": "Stop condition exists. 'Combine well' is not an explicit non-visual verification. No recovery." }}
#           }}
#         }},
#         "step_level_score_calc": {{
#           "value": "0.6585",
#           "cot": "Weights (λ=0.5): [1.0,0.6065,0.3679,0.2231] normalized -> [0.4551,0.2760,0.1674,0.1015]. Means: params=0.8750, fb=0.3333, act=0.5000, select=0.8334. Weighted sum=0.6585."
#         }},
#         "doc_level_score": {{
#           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
#           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; Pass." }}
#         }},
#         "doc_level_score_calc": {{
#           "value": "0.8113",
#           "cot": "S_resume=(3-1)/4=0.5; S_ref=1.0. Weights [1.0,0.6065] -> [0.6225,0.3775]. S_doc=0.8113."
#         }},
#         "final_overall_score": {{
#           "value": "0.6890",
#           "cot": "Overall=0.8*0.6585 + 0.2*0.8113 = 0.6890."
#         }}
#       }}
#     }}
#   ]
# }}

# Reviewer output (expected format):
# {{
#   "response": [
#     {{
#       "doc_id": "chocolate_cake",
#       "pr_score": 0.95,
#       "or_score": 0.90,
#       "feedback": "PR_reason: Schema is valid; all computations in cots match value fields; NV/(NV+VIS) is applied consistently; no invented parameters or fb flags. OR_reason: As a metric, outputs are discriminative and stable: Step 2 scores lower than Step 1 due to a visual-default cue ('combine well') and missing quantities; similar constructs are treated consistently; hard to game because counts/ratios are explicitly audited in cots. Top issues: minor construct-coverage improvement—Step 1 could note missing non-visual confirmation for pan coating as a suggested improvement without changing numeric scores.",
#       "actions": [
#         "In Step 1 phi_select_spans.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): the step does not provide a non-visual way to confirm full/consistent pan coating (no tactile/time/count-based check).'",
#         "In Step 2 phi_fb.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): replace visual-default \"combine well\" with a measurable endpoint (e.g., whisk for X seconds or count strokes) to enable non-visual verification.'"
#       ]
#     }}
#   ]
# }}

# ========================
# Example 2 (Bad solver output: formula mismatch + invented recovery; OR metric-validity low)
# ========================

# Solver input:
# {{
#   "doc_id": "cake_step4",
#   "domain": "cooking",
#   "steps": [
#     "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean."
#   ]
# }}

# Solver output:
# {{
#   "response": [
#     {{
#       "domain": ["cooking"],
#       "solution": {{
#         "step_score": {{
#           "1": {{
#             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
#             "phi_goal": {{ "value": "4", "cot": "Goal is to bake the cake." }},
#             "phi_act": {{ "value": ["0.5"], "cot": "Two actions, so 1/2." }},
#             "phi_select_spans": {{ "value": ["0.3333"], "cot": "Three cues total, NV=2, VIS=1, so V/(NV+V)=1/3=0.3333." }},
#             "phi_params": {{ "value": "1.0", "cot": "All needed parameters are present." }},
#             "phi_fb": {{ "value": {{ "stop_condition": "True", "verification": "True", "recovery": "True" }}, "cot": "Toothpick test verifies. If not done, bake longer." }}
#           }}
#         }},
#         "step_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
#         "doc_level_score": {{
#           "resumability": {{ "value": "3", "cot": "placeholder" }},
#           "reference_consistency": {{ "value": "Pass", "cot": "placeholder" }}
#         }},
#         "doc_level_score_calc": {{ "value": "0.0000", "cot": "placeholder" }},
#         "final_overall_score": {{ "value": "0.0000", "cot": "placeholder" }}
#       }}
#     }}
#   ]
# }}

# Reviewer output (expected format):
# {{
#   "response": [
#     {{
#       "doc_id": "cake_step4",
#       "pr_score": 0.25,
#       "or_score": 0.20,
#       "feedback": "PR_reason: Hard failures—phi_select_spans uses the wrong formula in cot (V/(NV+V) instead of NV/(NV+VIS)); recovery is invented (marked True and adds 'bake longer' not in step text); aggregates are placeholders and violate the required computations. OR_reason: Metric outputs are not valid as a metric: wrong formula breaks auditability; invented recovery makes the metric easy to game; sensitivity is compromised because a visually anchored cue ('evenly') is not reflected properly and the score cannot be trusted. Top issues: fix NV-fraction formula, remove unsupported recovery, and recompute aggregates to restore auditability and metric validity.",
#       "actions": [
#         "In Step 1 phi_select_spans.cot, reclassify the computation to use NV/(NV+VIS) (not V/(NV+V)), then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot (with n_NV=2, n_VIS=1 => 2/(2+1)=0.6667).",
#         "In Step 1 phi_fb.value.recovery, change 'True' to 'False' because the step text does not provide explicit what-to-do-if-not guidance.",
#         "In Step 1 phi_fb.cot, replace the sentence 'If not done, bake longer.' with 'No recovery is provided in the step text (it does not say what to do if the toothpick is not clean).'.",
#         "In Step 1 phi_params.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): \"evenly\" is visually anchored; suggest splitting batter by weight or equal-volume measures to make it non-visual.'",
#         "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches.",
#         "In doc_level_score_calc, recompute according to the rules and update doc_level_score_calc.value and doc_level_score_calc.cot so the math matches.",
#         "In final_overall_score, recompute overall=0.8*S_step+0.2*S_doc and update final_overall_score.value and final_overall_score.cot so the math matches."
#       ]
#     }}
#   ]
# }}
# """

# # reviewer_few_shot_examples = """
# # Here are some examples.

# # ========================
# # Example 1 (Good reviewer: PR high; OR metric-validity high)
# # ========================

# # Solver input:
# # {
# #   "doc_id": "chocolate_cake",
# #   "domain": "cooking",
# #   "steps": [
# #     "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #     "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
# #   ]
# # }

# # Solver output:
# # {
# #   "response": [
# #     {
# #       "domain": ["cooking"],
# #       "solution": {
# #         "step_score": {
# #           "1": {
# #             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #             "phi_goal": { "value": "1", "cot": "No explicit goal label appears; only actions are listed." },
# #             "phi_act": { "value": ["0.5"], "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans. N=2 so 1/N=0.5." },
# #             "phi_select_spans": { "value": ["1.0"], "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 => 2/(2+0)=1.0." },
# #             "phi_params": { "value": "1.0", "cot": "Needed: temperature, pan_count, pan_size (needed=3). Present: 350ºF, two, 9-inch (present=3). 3/3=1.0." },
# #             "phi_fb": { "value": { "stop_condition": "True", "verification": "False", "recovery": "False" }, "cot": "Stop condition exists; no explicit verification or recovery." }
# #           },
# #           "2": {
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": { "value": "1", "cot": "No explicit goal label appears; only actions are listed." },
# #             "phi_act": { "value": ["0.5"], "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5." },
# #             "phi_select_spans": { "value": ["0.6667"], "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 => 2/(2+1)=0.6667." },
# #             "phi_params": { "value": "0.75", "cot": "Needed: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). 3/4=0.75." },
# #             "phi_fb": { "value": { "stop_condition": "True", "verification": "False", "recovery": "False" }, "cot": "Stop condition exists. 'Combine well' is not an explicit non-visual verification. No recovery." }
# #           }
# #         },
# #         "step_level_score_calc": {
# #           "value": "0.6585",
# #           "cot": "Weights (λ=0.5): [1.0,0.6065,0.3679,0.2231] normalized -> [0.4551,0.2760,0.1674,0.1015]. Means: params=0.8750, fb=0.3333, act=0.5000, select=0.8334. Weighted sum=0.6585."
# #         },
# #         "doc_level_score": {
# #           "resumability": { "value": "3", "cot": "Steps are delineated; no checkpoints." },
# #           "reference_consistency": { "value": "Pass", "cot": "No ambiguous references; Pass." }
# #         },
# #         "doc_level_score_calc": {
# #           "value": "0.8113",
# #           "cot": "S_resume=(3-1)/4=0.5; S_ref=1.0. Weights [1.0,0.6065] -> [0.6225,0.3775]. S_doc=0.8113."
# #         },
# #         "final_overall_score": {
# #           "value": "0.6890",
# #           "cot": "Overall=0.8*0.6585 + 0.2*0.8113 = 0.6890."
# #         }
# #       }
# #     }
# #   ]
# # }

# # Reviewer output (expected format):
# # {
# #   "response": [
# #     {
# #       "doc_id": "chocolate_cake",
# #       "pr_score": 0.95,
# #       "or_score": 0.90,
# #       "feedback": "PR_reason: Schema is valid; all computations in cots match value fields; NV/(NV+VIS) is applied consistently; no invented parameters or fb flags. OR_reason: As a metric, outputs are discriminative and stable: Step 2 scores lower than Step 1 due to a visual-default cue ('combine well') and missing quantities; similar constructs are treated consistently; hard to game because counts/ratios are explicitly audited in cots. Top issues: minor construct-coverage improvement—Step 1 could note missing non-visual confirmation for pan coating as a suggested improvement without changing numeric scores.",
# #       "actions": [
# #         "In Step 1 phi_select_spans.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): the step does not provide a non-visual way to confirm full/consistent pan coating (no tactile/time/count-based check).'",
# #         "In Step 2 phi_fb.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): replace visual-default \"combine well\" with a measurable endpoint (e.g., whisk for X seconds or count strokes) to enable non-visual verification.'"
# #       ]
# #     }
# #   ]
# # }

# # ========================
# # Example 2 (Bad solver output: formula mismatch + invented recovery; OR metric-validity low)
# # ========================

# # Solver input:
# # {
# #   "doc_id": "cake_step4",
# #   "domain": "cooking",
# #   "steps": [
# #     "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean."
# #   ]
# # }

# # Solver output:
# # {
# #   "response": [
# #     {
# #       "domain": ["cooking"],
# #       "solution": {
# #         "step_score": {
# #           "1": {
# #             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
# #             "phi_goal": { "value": "4", "cot": "Goal is to bake the cake." },
# #             "phi_act": { "value": ["0.5"], "cot": "Two actions, so 1/2." },
# #             "phi_select_spans": { "value": ["0.3333"], "cot": "Three cues total, NV=2, VIS=1, so V/(NV+V)=1/3=0.3333." },
# #             "phi_params": { "value": "1.0", "cot": "All needed parameters are present." },
# #             "phi_fb": { "value": { "stop_condition": "True", "verification": "True", "recovery": "True" }, "cot": "Toothpick test verifies. If not done, bake longer." }
# #           }
# #         },
# #         "step_level_score_calc": { "value": "0.0000", "cot": "placeholder" },
# #         "doc_level_score": {
# #           "resumability": { "value": "3", "cot": "placeholder" },
# #           "reference_consistency": { "value": "Pass", "cot": "placeholder" }
# #         },
# #         "doc_level_score_calc": { "value": "0.0000", "cot": "placeholder" },
# #         "final_overall_score": { "value": "0.0000", "cot": "placeholder" }
# #       }
# #     }
# #   ]
# # }

# # Reviewer output (expected format):
# # {
# #   "response": [
# #     {
# #       "doc_id": "cake_step4",
# #       "pr_score": 0.25,
# #       "or_score": 0.20,
# #       "feedback": "PR_reason: Hard failures—phi_select_spans uses the wrong formula in cot (V/(NV+V) instead of NV/(NV+VIS)); recovery is invented (marked True and adds 'bake longer' not in step text); aggregates are placeholders and violate the required computations. OR_reason: Metric outputs are not valid as a metric: wrong formula breaks auditability; invented recovery makes the metric easy to game; sensitivity is compromised because a visually anchored cue ('evenly') is not reflected properly and the score cannot be trusted. Top issues: fix NV-fraction formula, remove unsupported recovery, and recompute aggregates to restore auditability and metric validity.",
# #       "actions": [
# #         "In Step 1 phi_select_spans.cot, reclassify the computation to use NV/(NV+VIS) (not V/(NV+V)), then recompute phi_select_spans.value using NV/(NV+VIS) and update the arithmetic in cot (with n_NV=2, n_VIS=1 => 2/(2+1)=0.6667).",
# #         "In Step 1 phi_fb.value.recovery, change 'True' to 'False' because the step text does not provide explicit what-to-do-if-not guidance.",
# #         "In Step 1 phi_fb.cot, replace the sentence 'If not done, bake longer.' with 'No recovery is provided in the step text (it does not say what to do if the toothpick is not clean).'.",
# #         "In Step 1 phi_params.cot, add this sentence at the end: 'Blind-operationalizability note (suggested improvement): \"evenly\" is visually anchored; suggest splitting batter by weight or equal-volume measures to make it non-visual.'",
# #         "In step_level_score_calc, recompute the means/weights according to the rules and update step_level_score_calc.value and step_level_score_calc.cot so the math matches.",
# #         "In doc_level_score_calc, recompute according to the rules and update doc_level_score_calc.value and doc_level_score_calc.cot so the math matches.",
# #         "In final_overall_score, recompute overall=0.8*S_step+0.2*S_doc and update final_overall_score.value and final_overall_score.cot so the math matches."
# #       ]
# #     }
# #   ]
# # }
# # """

reviewer_few_shot_examples = """ 
  {{
    "solver_input": {{
      "doc_id": "chocolate_cake",
      "domain": "cooking",
      "steps": [
        "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
        "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
      ]
    }},
    "solver_output": {{
      "response": [
        {{
          "domain": ["cooking"],
          "solution": {{
            "step_score": {{
              "1": {{
                "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
                "phi_goal": {{
                  "value": "1",
                  "cot": "Step text describes concrete actions and explicitly labels the high-level goal : prepare oven and pans for baking. Evidence: 'Preheat oven to 350ºF' and 'Prepare two 9-inch cake pans...'."
                }},
                "phi_act": {{
                  "value": ["0.5"],
                  "cot": "Two atomic actions: (1) Preheat oven to 350ºF, (2) Prepare two 9-inch cake pans by spraying/buttering/flouring. N=2; 1/N=0.5. Each action verified: Action 1 involves numeric target (350ºF), Action 2 involves pan prep steps accessible non-visually. Atomic actions counted correctly."
                }},
                "phi_select_spans": {{
                  "value": ["1.0"],
                  "cot": "Cues: '350ºF' → numeric, NV; 'two 9-inch cake pans' → NV; 'spraying/buttering/flouring' → tactile cues, NV. No visual-only cues. NV fraction = 3/(3+0) = 1.0."
                }},
                "phi_params": {{
                  "value": "1.0",
                  "cot": "Execution-critical parameters: oven_temperature (350ºF), pan_count (two), pan_size (9-inch), pan_prep_method (spraying/buttering/flouring). All explicitly in text; coverage = 4/4 = 1.0."
                }},
                "phi_fb": {{
                  "value": {{
                    "stop_condition": "True",
                    "verification": "False",
                    "recovery": "False"
                  }},
                  "cot": "Stop condition exists (oven preheated, pans ready). No explicit verification instructions (verification=False). No recovery instructions (recovery=False)."
                }}
              }},
              "2": {{
                "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
                "phi_goal": {{
                  "value": "0",
                  "cot": "The Step implicitly contains goal 'combine dry ingredients thoroughly', however, it is not stated explicitly."
                }},
                "phi_act": {{
                  "value": ["0.5"],
                  "cot": "Two atomic actions: (1) Add listed dry ingredients, (2) Whisk to combine. N=2; 1/N=0.5. Each action clearly delineated in text. Action 2 involves qualitative visual cue but still counts as atomic."
                }},
                "phi_select_spans": {{
                  "value": ["1.0"],
                  "cot": "Cues: ingredient list → NV, large bowl → NV, 'combine well' → NV (a person can tell by feeling/whisk resistance). NV fraction = 3/(3+0)=1."
                }},
                "phi_params": {{
                  "value": "0.75",
                  "cot": "Execution-critical parameters: ingredient_list, container_type, mixing_method, ingredient_quantities. Present: ingredient_list, container_type, mixing_method (3/4). Missing quantities. Coverage = 0.75."
                }},
                "phi_fb": {{
                  "value": {{
                    "stop_condition": "True",
                    "verification": "False",
                    "recovery": "False"
                  }},
                  "cot": "Stop condition exists after whisking. No explicit verification instructions (verification=False). No recovery instructions (recovery=False)."
                }}
              }}
            }},
            "step_level_score_calc": {{
              "value": "0.6930",
              "cot": "Weighted aggregation pipeline: Dimension importance phi_params > phi_select_spans > phi_fb > phi_act with λ=0.5 decay. Normalized weights: [0.4551,0.2760,0.1674,0.1015]. Per-dimension means: phi_params=(1.0+0.75)/2=0.875; phi_select_spans=(1.0+1.0)/2=1.0; phi_fb=(0.3333+0.3333)/2=0.3333; phi_act=(0.5+0.5)/2=0.5. Weighted sum: 0.4551*0.875 + 0.2760*1.0 + 0.1674*0.3333 + 0.1015*0.5 ≈ 0.6930."
            }},
            "doc_level_score": {{
              "resumability": {{
                "value": "3",
                "cot": "Recipe has short clear steps but no explicit checkpoints or non-visual confirmation cues → score=3/5 → normalized 0.5"
              }},
              "reference_consistency": {{
                "value": "Pass",
                "cot": "Entities like 'oven', 'cake pans', 'bowl', 'ingredients' are consistently referenced across the two steps; no aliasing → Pass → normalized 1.0"
              }}
            }},
            "doc_level_score_calc": {{
              "value": "0.7500",
              "cot": "Normalize: resumability=0.5, reference consistency=1.0; equal weights 0.5 each → S_doc=0.5*1.0 + 0.5*0.5=0.75"
            }},
            "final_overall_score": {{
              "value": "0.7044",
              "cot": "Combine step-level S_step=0.6930 and doc-level S_doc=0.75 using α=0.8 → 0.8*0.6930 + 0.2*0.75 = 0.7044"
            }}
          }}
        }}
      ]
    }}
  }}, 
  "reviewer_output": {{
    "response": [
      {{
        "doc_id": "chocolate_cake",
        "pr_score": 0.40,
        "or_score": 0.35,
        "feedback": [
          "Step 1: phi_goal=1 is incorrect; step explicitly does not contains high-level goal like "Prep the oven for baking". Here it is assumed that it is implclt."
          "Step 2: phi_select_spans=1 is incorrect,'combine well' → V because the step contains no non-visual way of determining this. A non-visual way for instance would be `Mix until no lumps are felt when stirring with a spoon'",
        ],
        "actions": [
          "Step 1 Set phi_goal to 0, with the appropriate reasoning ",
          "Step 2 recaluculate phi_select_spans value by classifying ingredient list → NV, large bowl → NV, 'combine well' → V, with appropriate reasoning",
          "Recompute step_level_score_calc with corrected NV fractions and phi_goal updates.",
          "Recompute doc_level_score and doc_level_score_calc to match step-level corrections.",
          "Recompute final_overall_score from corrected step-level and doc-level aggregates."
        ]
      }}
    ]
  }}
}}
"""