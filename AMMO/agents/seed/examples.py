# solver_input = """ 
# {{
#   "doc_id": "chocolate_cake",
#   "domain" : "cooking",
#   "steps": [
#     "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#     "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#     "Step 3: Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
#     "Step 4: Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
        
#   ]
# }}

# """

# solver_output = """
# {{ 
#   "response": [
#     {{
#       "domain": ["cooking"],
#       "solution": {{
#         "step_score": {{
#           "1": {{
#             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#             "phi_goal": {{
#               "value": "0",
#               "cot": "The step doesn't contain the intended goal - for instance like prepping the oven and the pans"
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "This step has 2 actions, namely i) Preheat oven to 350ºF, ii) Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring. So the number of actions is N = 2. Based on the formula of atomic steps, 1/N = 1/2 = 0.5 "
#             }},
#             "phi_select_spans": {{
#               "value": ["0.5"],
#               "cot": "This step has 2 cues, namely 350ºF and 9-inch cake pans. Here, the number of visual cues (i.e cues that would requore the blind person to see)(V) is 1. Based on the formula of sensory converions, V/(NV+V) = 1 / (1+1) = 1/2 =0.5 "
#             }},
#             "phi_params": {{
#               "value": "5",
#               "cot": "Needed parameters for this step are: (i) oven_temperature, (ii) pan_count, (iii) pan_size, (iv) pan_prep_method. Present in the step text: “350ºF” → oven_temperature; “two” → pan_count; “9-inch cake pans” → pan_size; “spraying with baking spray or buttering and lightly flouring” → pan_prep_method. Missing: none. Since all execution-critical parameters are explicitly stated in THIS step (no guessing needed), rate = 5 (Fully bounded)."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "Cooking-domain feedback check: this step provides an explicit completion cue (“Preheat oven to 350ºF” and “prepare pans”), so there is a clear stop condition once the oven is set to preheat and the pans are prepared (stop_condition=True). However, it does not include any explicit verification instruction (e.g., “wait until the oven beeps” or “confirm pans are evenly coated”), so verification=False. The step also provides no error-handling or what-to-do-if-not instructions (e.g., you don’t have the right pan size), so recovery is not specified → False."
#             }}
#           }},
#           "2": {{
#             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#             "phi_goal": {{
#               "value": "0",
#               "cot": "The step doesn't contain the intended goal - for instance like mix all the dry ingredients"
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "This step has 2 actions: i) Add the listed dry ingredients to a large bowl, ii) Whisk to combine well. So N = 2. By the atomic-steps formula, 1/N = 1/2 = 0.5."
#             }},
#             "phi_select_spans": {{
#               "value": ["0.6667"],
#               "cot": "This step contains 3 key selection cues: (1) the set of specific ingredients (flour, sugar, cocoa powder, baking powder, baking soda, salt), (2) the container requirement “a large bowl”, and (3) the qualitative endpoint “combine well.” The likely visual cue (V) is 1: “combine well” is typically judged visually (uniform color/no streaks). The non-visual/operational cues (NV) are 2: selecting the correct ingredients and using a bowl/whisk are operational and can be done via labeled containers/tools. Using the sensory conversion formula, V/(NV+V) = 1/(2+1) = 1/3 ≈ 0.3333; equivalently if you score NV-fraction instead then NV/(NV+V)=2/3≈0.6667. Here the provided value corresponds to the NV-fraction (2/3≈0.6667) because most cues are operational rather than visual."
#             }},
#             "phi_params": {{
#               "value": "2",
#               "cot": "Needed parameters for this step: (i) ingredient_list (which dry ingredients), (ii) container_type, (iii) mixing_method, (iv) ingredient_quantities. Present in THIS step: ingredient_list = “flour, sugar, cocoa powder, baking powder, baking soda and salt”; container_type = “a large bowl”; mixing_method = “Whisk.” Missing: ingredient_quantities (no cups/grams/amounts for any ingredient). Because quantities are execution-critical in cooking and their absence forces substantial guessing despite other details being present, rate = 2 (Weakly bounded)."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "The step has a natural completion point after adding all listed dry ingredients and whisking (stop_condition=True). It does not provide an explicit verification procedure accessible without vision (e.g., a time duration, texture cue, or counting strokes), only the qualitative phrase “combine well,” so verification=False. No troubleshooting guidance is provided (e.g., what to do if lumps remain or ingredients were mismeasured), so recovery=False."
#             }}
#           }},
#           "3": {{
#             "step_text": "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
#             "phi_goal": {{
#               "value": "0",
#               "cot": "The step doesn't contain the intended goal - for instance like mix all the wet ingredients"
#             }},
#             "phi_act": {{
#               "value": ["0.3333"],
#               "cot": "This step has 3 actions: i) Add milk/oil/eggs/vanilla to the flour mixture, ii) Mix on medium speed until well combined, iii) Reduce speed and carefully add boiling water until well combined. So N = 3. By the atomic-steps formula, 1/N = 1/3 ≈ 0.3333."
#             }},
#             "phi_select_spans": {{
#               "value": ["0.5"],
#               "cot": "This step has 4 major selection cues: the wet ingredient set (milk, oil, eggs, vanilla), the speed setting “medium speed,” the action change “reduce speed,” and the hazard/temperature-dependent ingredient “boiling water.” Visual cue (V) is 2: “until well combined” is typically judged visually (uniform batter), and “carefully add” often assumes visual monitoring for splashing. Non-visual/operational cues (NV) is 2: speed settings can be chosen by labeled mixer controls, and the ingredient list can be selected via labeled containers. Using the sensory conversion formula V/(NV+V)=2/(2+2)=0.5."
#             }},
#             "phi_params": {{
#               "value": "2",
#               "cot": "Needed parameters for this step: (i) wet_ingredient_list, (ii) wet_ingredient_quantities (amounts for milk/oil/vanilla, number of eggs, and amount of boiling water), (iii) mixing_speed_1, (iv) mixing_speed_change/speed_2, (v) added_liquid_type/temperature constraint. Present in THIS step: wet_ingredient_list = “milk, vegetable oil, eggs, and vanilla”; mixing_speed_1 = “medium speed”; mixing_speed_change = “Reduce speed”; added_liquid_type/constraint = “boiling water.” Missing: wet_ingredient_quantities (no amounts or egg count stated). Because the step omits execution-critical quantities—forcing the user to guess key measurements—rate = 2 (Weakly bounded)."            }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "The step has a completion point after all wet ingredients and boiling water are incorporated (stop_condition=True). Verification is not explicit because the only endpoint is “until well combined,” which is qualitative and not operationalized with a non-visual check (no timing, texture description, or sound cue), so verification=False. No recovery is provided for common issues (splashes from boiling water, overmixing, batter too thin/thick), so recovery=False."
#             }}
#           }},
#           "4": {{
#             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
#             "phi_goal": {{
#               "value": "0",
#               "cot": "The step doesn't contain the intended goal - for instance baking the cake in the oven"
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "This step has 2 actions: i) Distribute batter evenly between prepared pans, ii) Bake for 30–35 minutes until the toothpick test passes. So N = 2. By the atomic-steps formula, 1/N = 1/2 = 0.5."
#             }},
#             "phi_select_spans": {{
#               "value": ["0.6667"],
#               "cot": "This step has 3 key cues: (1) “evenly between the prepared cake pans,” (2) time window “30--35 minutes,” and (3) doneness check “toothpick inserted in the center comes out clean.” Visual cues (V) is 1: judging “evenly” often relies on visual leveling/portioning. Non-visual/operational cues (NV) is 2: time is measurable via a timer, and the toothpick test can be operationalized tactually by checking for wet batter on the toothpick. Using NV-fraction NV/(NV+V)=2/(2+1)=2/3≈0.6667 (which matches the provided value style)."
#             }},
#             "phi_params": {{
#               "value": "3",
#               "cot": "Scoring rule: Needed parameters for this step are: (i) portioning/distribution_constraint, (ii) bake_time_range, (iii) bake_temperature, (iv) doneness_test details. Present in the step text: portioning/distribution_constraint = “evenly between the prepared cake pans”; bake_time_range = “30--35 minutes”; doneness_test = “toothpick inserted in the center comes out clean.” Missing: bake_temperature is NOT stated in this step (and per rule we cannot carry it from Step 1). Because a critical parameter for safe/correct baking (temperature) is missing and would require guessing, rate = 3 (Partially bounded)."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "True",
#                 "recovery": "False"
#               }},
#               "cot": "The step has a clear stop condition: baking ends once the doneness criterion is met (stop_condition=True). It includes an explicit verification procedure—the toothpick test—so verification=True. However, it does not state recovery actions if the toothpick is not clean at 30–35 minutes (e.g., bake longer in 2–3 minute increments) or if cakes are unevenly filled, so recovery=False."
#             }}
#           }}
#         }},

#         "step_level_score_calc": {{
#           "value": "0.6264",
#           "cot": "Step-level aggregation pipeline. A) Dimension importance ranking for non-visual cooking success (most→least): phi_params (missing quantities/temps breaks execution), phi_fb (verification/recovery affects independence), phi_act (atomicity helps followability), phi_select_spans (visual dependence). Rank order: params=r1, fb=r2, act=r3, select=r4.\n\nB) Weight decay by rank: w_r = exp(-λ(r-1)) with λ=0.5. Unnormalized weights: [1.0, 0.6065, 0.3679, 0.2231]. Normalize (sum=2.1975) → w=[0.4551, 0.2760, 0.1674, 0.1015] for [params, fb, act, select].\n\nC) Per-dimension means across 4 steps: mean(phi_params)=(1.0+0.75+0.8+0.75)/4=0.8250. mean(phi_fb): map {stop_condition, verification, recovery} to {1/0} and average per step. Step scores: S1=(1+0+0)/3=0.3333, S2=0.3333, S3=0.3333, S4=(1+1+0)/3=0.6667 → mean=0.4167. mean(phi_act)=(0.5+0.5+0.3333+0.5)/4=0.4583. mean(phi_select_spans)=(0.5+0.6667+0.5+0.6667)/4=0.5834.\n\nD) Weighted sum: S_step = 0.4551*0.8250 + 0.2760*0.4167 + 0.1674*0.4583 + 0.1015*0.5834 = 0.6264."
#         }},

#         "doc_level_score": {{
#           "resumability": {{
#             "value": "3",
#             "cot": "The recipe is presented as a short list of clearly delineated steps (Step 1–Step 6). However, it does not include explicit checkpoints/state summaries of the form “At this point you should have/should be at . . . ” with a non-visual way to confirm them (e.g., tactile/temperature cues, timing-only checkpoints, or a simple state recap that can be verified without seeing the batter/cake). "
#           }},
#           "reference_consistency": {{
#             "value": "Pass",
#             "cot": "Instantiation (Cooking: chocolate cake). We count cross-step reference instances R(I) as (i) pronouns/deictics or (ii) mentions of already-introduced entities. This recipe uses few pronouns and largely maintains stable names for entities across steps (e.g., flour mixture → cake batter after wet ingredients are added; prepared cake pans persist as the same objects; oven is stable). We do not observe silent renaming (aliasing without declaration) that would create ambiguity for a reader relying on text alone. Hence we set: U(I) = 0. Thus, for any R(I) > 0: Dcons(I) = 1 − U(I)/R(I) = 1 − 0/R(I) = 1.0, Pass/Fail: Pass (since U(I) = 0)."
#           }}
#         }},

#         "doc_level_score_calc": {{
#           "value": "0.8113",
#           "cot": "Document-level aggregation pipeline.\n\nA) Normalize doc metrics to [0,1]: resumability (1–5) with value=3 → S_resume=(3-1)/(5-1)=0.5. reference_consistency Pass/Fail with Pass→S_ref=1.0.\n\nB) Importance ranking (most→least): reference_consistency=r1, resumability=r2.\n\nC) Weight decay with λ=0.5: unnormalized [1.0, 0.6065]. Normalize (sum=1.6065) → [0.6225, 0.3775].\n\nD) Weighted sum: S_doc = 0.6225*1.0 + 0.3775*0.5 = 0.8113."
#         }},

#         "final_overall_score": {{
#           "value": "0.6634",
#           "cot": "Final score mixing step-level and document-level aggregates.\n\nLet S_step=0.6264 and S_doc=0.8113. Use α=0.5 so step-level dominates (execution-critical). Overall = α*S_step + (1-α)*S_doc = 0.8*0.6264 + 0.2*0.8113 = 0.6634."
#         }}
#       }}
#     }}
#   ]
# }} 
# """












