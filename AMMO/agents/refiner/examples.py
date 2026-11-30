refiner_few_shot_examples = """
Here are some examples.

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

"refiner_output":{{
    "response": [
      {{
        "domain": ["cooking"],
        "solution": {{
          "step_score": {{
            "1": {{
              "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
              "phi_goal": {{
                "value": "0",
                "cot": "CHANGES MADE: phi_goal updated from 1→0 because the step does not explicitly state a high-level goal like 'Prep the oven for baking'; only implicit goal is present."
              }},
              "phi_act": {{
                "value": ["0.5"],
                "cot": "Two atomic actions remain unchanged: (1) Preheat oven to 350ºF, (2) Prepare two 9-inch cake pans by spraying/buttering/flouring. N=2; 1/N=0.5. No changes needed."
              }},
              "phi_select_spans": {{
                "value": ["1.0"],
                "cot": "No change: NV cues remain '350ºF', 'two 9-inch cake pans', 'spraying/buttering/flouring'. All non-visual; visual cues=0. NV fraction = 3/3=1.0."
              }},
              "phi_params": {{
                "value": "1.0",
                "cot": "No change: all execution-critical parameters present explicitly."
              }},
              "phi_fb": {{
                "value": {{
                  "stop_condition": "True",
                  "verification": "False",
                  "recovery": "False"
                }},
                "cot": "No change: step has stop condition, no verification or recovery instructions."
              }}
            }},
            "2": {{
              "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
              "phi_goal": {{
                "value": "0",
                "cot": "No change: step goal remains implicit; not explicitly stated."
              }},
              "phi_act": {{
                "value": ["0.5"],
                "cot": "Two atomic actions remain: (1) Add listed dry ingredients, (2) Whisk to combine. N=2; 1/N=0.5."
              }},
              "phi_select_spans": {{
                "value": ["0.6667"],
                "cot": "CHANGES MADE: 'combine well' reclassified as visual (V) because the step provides no non-visual way to confirm mixture consistency. NV cues: ingredient list, large bowl → 2; V cues: 'combine well' →1. NV fraction = 2/(2+1)=0.6667."
              }},
              "phi_params": {{
                "value": "0.75",
                "cot": "No change: missing quantities, coverage=0.75."
              }},
              "phi_fb": {{
                "value": {{
                  "stop_condition": "True",
                  "verification": "False",
                  "recovery": "False"
                }},
                "cot": "No change: stop condition exists after whisking; no verification or recovery instructions."
              }}
            }}
          }},
          "step_level_score_calc": {{
            "value": "0.6686",
            "cot": "CHANGES MADE: Recomputed weighted step-level score with updated phi_goal and phi_select_spans. Weighted aggregation: phi_params > phi_select_spans > phi_fb > phi_act with λ=0.5 decay. Normalized weights: [0.4551,0.2760,0.1674,0.1015]. Means: phi_params=(1.0+0.75)/2=0.875; phi_select_spans=(1.0+0.6667)/2=0.83335; phi_fb=(0.3333+0.3333)/2=0.3333; phi_act=(0.5+0.5)/2=0.5. Weighted sum: 0.4551*0.875 + 0.2760*0.83335 + 0.1674*0.3333 + 0.1015*0.5 ≈ 0.6686."
          }},
          "doc_level_score": {{
            "resumability": {{
              "value": "3",
              "cot": "No change: steps are short and clear; normalized 0.5."
            }},
            "reference_consistency": {{
              "value": "Pass",
              "cot": "No change: entities consistently referenced; normalized 1.0."
            }}
          }},
          "doc_level_score_calc": {{
            "value": "0.7500",
            "cot": "No change: normalized resumability=0.5, reference consistency=1.0; equal weights 0.5 each → S_doc=0.75."
          }},
          "final_overall_score": {{
            "value": "0.6729",
            "cot": "CHANGES MADE: Recomputed final overall score using corrected step-level score S_step=0.6686 and doc-level S_doc=0.75 with α=0.8 → 0.8*0.6686 + 0.2*0.75 = 0.67288 ≈ 0.6729."
          }}
        }}
      }}
    ]
  }}
}}

"""
# Here are some examples.

# Example 1 (Good: Refiner edits only the fields requested by Reviewer; math stays consistent)

# Solver input:
# {{
#   "doc_id": "chocolate_cake",
#   "domain": "cooking",
#   "steps": [
#     "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#     "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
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
#             "phi_goal": {{
#               "value": "1",
#               "cot": "No explicit goal label like 'Prepare the oven and pans for baking' appears; it only lists actions."
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans by spraying/buttering/flouring. N=2 so 1/N=0.5."
#             }},
#             "phi_select_spans": {{
#               "value": ["1.0"],
#               "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0."
#             }},
#             "phi_params": {{
#               "value": "1.0",
#               "cot": "Needed params: temperature, pan_count, pan_size (needed=3). Present in-step: 350ºF, two, 9-inch (present=3). 3/3=1.0."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "Stop condition exists (oven set + pans prepared). No explicit verification or recovery."
#             }}
#           }},
#           "2": {{
#             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#             "phi_goal": {{
#               "value": "1",
#               "cot": "No explicit goal label like 'Mix the dry ingredients' appears; it only lists actions."
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5."
#             }},
#             "phi_select_spans": {{
#               "value": ["0.6667"],
#               "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 so score=2/(2+1)=0.6667."
#             }},
#             "phi_params": {{
#               "value": "0.75",
#               "cot": "Needed params: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). Missing: quantities. 3/4=0.75."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "Stop condition exists. No explicit verification method beyond vague 'combine well'. No recovery."
#             }}
#           }}
#         }},
#         "step_level_score_calc": {{
#           "value": "0.6585",
#           "cot": "Rank: params>fb>act>select. λ=0.5. Unnormalized weights [1.0,0.6065,0.3679,0.2231], normalized [0.4551,0.2760,0.1674,0.1015]. Means: mean(phi_params)=(1.0+0.75)/2=0.8750; mean(fb_score)=((1+0+0)/3 + (1+0+0)/3)/2 = (0.3333+0.3333)/2=0.3333; mean(phi_act)=(0.5+0.5)/2=0.5000; mean(phi_select)=(1.0+0.6667)/2=0.8334. Weighted sum: 0.4551*0.8750 + 0.2760*0.3333 + 0.1674*0.5000 + 0.1015*0.8334 = 0.6585."
#         }},
#         "doc_level_score": {{
#           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
#           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; D_cons=1.0." }}
#         }},
#         "doc_level_score_calc": {{
#           "value": "0.8113",
#           "cot": "Normalize: resumability=3 -> (3-1)/4=0.5; reference_consistency Pass->1.0. Rank: reference>resume. λ=0.5 -> unnormalized [1.0,0.6065], normalized [0.6225,0.3775]. Weighted sum: 0.6225*1.0 + 0.3775*0.5 = 0.8113."
#         }},
#         "final_overall_score": {{
#           "value": "0.6890",
#           "cot": "α=0.8. overall = 0.8*S_step + 0.2*S_doc = 0.8*0.6585 + 0.2*0.8113 = 0.6890."
#         }}
#       }}
#     }}
#   ]
# }}

# Reviewer output (YOUR expected format):
# [
#   {{
#     "doc_id": "chocolate_cake",
#     "pr_score": 0.95,
#     "or_score": 0.90,
#     "feedback": "PR: Mostly faithful and correct. OR: Good blind lens, but Step 1 should explicitly acknowledge non-visual difficulty confirming full pan coating; Step 2 should explicitly say 'combine well' is visual-default unless operationalized.",
#     "actions": [
#       "In Step 1 phi_select_spans.cot, add a blind-operationalizability note that the instruction does not provide a non-visual method to confirm full/consistent pan coating; keep the cue counts and phi_select_spans.value unchanged.",
#       "In Step 2 phi_fb.cot, strengthen the explanation that 'combine well' is a visual-default endpoint unless operationalized with timing/texture cues; keep phi_fb.value.verification as 'False'."
#     ]
#   }}
# ]

# Refiner output:
# {{
#   "response": [
#     {{
#       "domain": ["cooking"],
#       "solution": {{
#         "step_score": {{
#           "1": {{
#             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
#             "phi_goal": {{
#               "value": "1",
#               "cot": "Change made: none."
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "Change made: none."
#             }},
#             "phi_select_spans": {{
#               "value": ["1.0"],
#               "cot": "Change made: added a blind-operationalizability note; cue counts and value unchanged. Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0. Blind-operationalizability note (suggested improvement): the action 'spraying/buttering and lightly flouring' does not provide a non-visual way to confirm full/consistent coverage of the pan (no tactile/time/count-based check), which may reduce independent executability even though the required objects/settings are specified."
#             }},
#             "phi_params": {{
#               "value": "1.0",
#               "cot": "Change made: none."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "Change made: none."
#             }}
#           }},
#           "2": {{
#             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
#             "phi_goal": {{
#               "value": "1",
#               "cot": "Change made: none."
#             }},
#             "phi_act": {{
#               "value": ["0.5"],
#               "cot": "Change made: none."
#             }},
#             "phi_select_spans": {{
#               "value": ["0.6667"],
#               "cot": "Change made: none."
#             }},
#             "phi_params": {{
#               "value": "0.75",
#               "cot": "Change made: none."
#             }},
#             "phi_fb": {{
#               "value": {{
#                 "stop_condition": "True",
#                 "verification": "False",
#                 "recovery": "False"
#               }},
#               "cot": "Change made: strengthened verification explanation; booleans unchanged. stop_condition=True because the step ends after adding ingredients and whisking. verification=False because the endpoint 'combine well' is visual-default unless the step provides a non-visual operationalization (e.g., a time duration, a tactile texture endpoint, or a stroke-count); none is provided here. recovery=False because the step does not say what to do if the mixture is not combined (e.g., continue whisking for X seconds)."
#             }}
#           }}
#         }},
#         "step_level_score_calc": {{
#           "value": "0.6585",
#           "cot": "Change made: none (no numeric step-level values changed), so the aggregate remains identical to the solver output."
#         }},
#         "doc_level_score": {{
#           "resumability": {{ "value": "3", "cot": "Change made: none." }},
#           "reference_consistency": {{ "value": "Pass", "cot": "Change made: none." }}
#         }},
#         "doc_level_score_calc": {{
#           "value": "0.8113",
#           "cot": "Change made: none (doc-level values unchanged)."
#         }},
#         "final_overall_score": {{
#           "value": "0.6890",
#           "cot": "Change made: none (S_step and S_doc unchanged)."
#         }}
#       }}
#     }}
#   ]
# }}
# """

# # refiner_few_shot_examples = """
# # Here are some examples.

# # Example 1 (Good: Refiner edits only the fields requested by Reviewer; math stays consistent)

# # Solver input:
# # {{
# #   "doc_id": "chocolate_cake",
# #   "domain": "cooking",
# #   "steps": [
# #     "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #     "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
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
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "No explicit goal label like 'Prepare the oven and pans for baking' appears; it only lists actions."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans by spraying/buttering/flouring. N=2 so 1/N=0.5."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["1.0"],
# #               "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0."
# #             }},
# #             "phi_params": {{
# #               "value": "1.0",
# #               "cot": "Needed params: temperature, pan_count, pan_size (needed=3). Present in-step: 350ºF, two, 9-inch (present=3). 3/3=1.0."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Stop condition exists (oven set + pans prepared). No explicit verification or recovery."
# #             }}
# #           }},
# #           "2": {{
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "No explicit goal label like 'Mix the dry ingredients' appears; it only lists actions."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.6667"],
# #               "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 so score=2/(2+1)=0.6667."
# #             }},
# #             "phi_params": {{
# #               "value": "0.75",
# #               "cot": "Needed params: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). Missing: quantities. 3/4=0.75."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Stop condition exists. No explicit verification method beyond vague 'combine well'. No recovery."
# #             }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{
# #           "value": "0.6585",
# #           "cot": "Rank: params>fb>act>select. λ=0.5. Unnormalized weights [1.0,0.6065,0.3679,0.2231], normalized [0.4551,0.2760,0.1674,0.1015]. Means: mean(phi_params)=(1.0+0.75)/2=0.8750; mean(fb_score)=((1+0+0)/3 + (1+0+0)/3)/2 = (0.3333+0.3333)/2=0.3333; mean(phi_act)=(0.5+0.5)/2=0.5000; mean(phi_select)=(1.0+0.6667)/2=0.8334. Weighted sum: 0.4551*0.8750 + 0.2760*0.3333 + 0.1674*0.5000 + 0.1015*0.8334 = 0.6585."
# #         }},
# #         "doc_level_score": {{
# #           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
# #           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; D_cons=1.0." }}
# #         }},
# #         "doc_level_score_calc": {{
# #           "value": "0.8113",
# #           "cot": "Normalize: resumability=3 -> (3-1)/4=0.5; reference_consistency Pass->1.0. Rank: reference>resume. λ=0.5 -> unnormalized [1.0,0.6065], normalized [0.6225,0.3775]. Weighted sum: 0.6225*1.0 + 0.3775*0.5 = 0.8113."
# #         },
# #         "final_overall_score": {{
# #           "value": "0.6890",
# #           "cot": "α=0.8. overall = 0.8*S_step + 0.2*S_doc = 0.8*0.6585 + 0.2*0.8113 = 0.6890."
# #         }}
# #       }}
# #     }}
# #   ]
# # }}

# # Reviewer output (YOUR expected format):
# # [
# #   {{
# #     "doc_id": "chocolate_cake",
# #     "pr_score": 0.95,
# #     "or_score": 0.90,
# #     "feedback": "PR: Mostly faithful and correct. OR: Good blind lens, but Step 1 should explicitly acknowledge non-visual difficulty confirming full pan coating; Step 2 should explicitly say 'combine well' is visual-default unless operationalized.",
# #     "actions": [
# #       "In Step 1 phi_select_spans.cot, add a blind-operationalizability note that the instruction does not provide a non-visual method to confirm full/consistent pan coating; keep the cue counts and phi_select_spans.value unchanged.",
# #       "In Step 2 phi_fb.cot, strengthen the explanation that 'combine well' is a visual-default endpoint unless operationalized with timing/texture cues; keep phi_fb.value.verification as 'False'."
# #     ]
# #   {{
# # ]

# # Refiner output:

# # {{
# #   "response": [
# #     {{
# #       "domain": ["cooking"],
# #       "solution": {{
# #         "step_score": {{
# #           "1": {{
# #             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["1.0"],
# #               "cot": "Change made: added a blind-operationalizability note; cue counts and value unchanged. Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0. Blind-operationalizability note (suggested improvement): the action 'spraying/buttering and lightly flouring' does not provide a non-visual way to confirm full/consistent coverage of the pan (no tactile/time/count-based check), which may reduce independent executability even though the required objects/settings are specified."
# #             }},
# #             "phi_params": {{
# #               "value": "1.0",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: none."
# #             }}
# #           }},
# #           "2": {{
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.6667"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_params": {{
# #               "value": "0.75",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: strengthened verification explanation; booleans unchanged. stop_condition=True because the step ends after adding ingredients and whisking. verification=False because the endpoint 'combine well' is visual-default unless the step provides a non-visual operationalization (e.g., a time duration, a tactile texture endpoint, or a stroke-count); none is provided here. recovery=False because the step does not say what to do if the mixture is not combined (e.g., continue whisking for X seconds)."
# #             }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{
# #           "value": "0.6585",
# #           "cot": "Change made: none (no numeric step-level values changed), so the aggregate remains identical to the solver output."
# #         }},
# #         "doc_level_score": {{
# #           "resumability": {{ "value": "3", "cot": "Change made: none." }},
# #           "reference_consistency": {{ "value": "Pass", "cot": "Change made: none." }}
# #         }},
# #         "doc_level_score_calc": {{
# #           "value": "0.8113",
# #           "cot": "Change made: none (doc-level values unchanged)."
# #         }},
# #         "final_overall_score": {{
# #           "value": "0.6890",
# #           "cot": "Change made: none (S_step and S_doc unchanged)."
# #         }}
# #       }}
# #     }}
# #   ]
# # }}
# # """

# # refiner_few_shot_examples = """
# # Here are some examples.

# # Example 1 (Good: math + interpretation are consistent)

# # Solver input:
# # {{
# #   "doc_id": "chocolate_cake",
# #   "domain": "cooking",
# #   "steps": [
# #     "Step 1: Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #     "Step 2: Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well."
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
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "No explicit goal label like 'Prepare the oven and pans for baking' appears; it only lists actions."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Actions: (1) preheat oven to 350ºF, (2) prepare two 9-inch pans by spraying/buttering/flouring. N=2 so 1/N=0.5."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["1.0"],
# #               "cot": "Cues: 350ºF (NV), two 9-inch cake pans (NV). n_NV=2, n_VIS=0 so score=2/(2+0)=1.0."
# #             }},
# #             "phi_params": {{
# #               "value": "1.0",
# #               "cot": "Needed params: temperature, pan_count, pan_size (needed=3). Present in-step: 350ºF, two, 9-inch (present=3). 3/3=1.0."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Stop condition exists (oven set + pans prepared). No explicit verification or recovery."
# #             }}
# #           }},
# #           "2": {{
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "No explicit goal label like 'Mix the dry ingredients' appears; it only lists actions."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Actions: (1) add dry ingredients to bowl, (2) whisk. N=2 so 1/N=0.5."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.6667"],
# #               "cot": "Cues: ingredient list (NV), large bowl (NV), 'combine well' (VIS). n_NV=2, n_VIS=1 so score=2/(2+1)=0.6667."
# #             }},
# #             "phi_params": {{
# #               "value": "0.75",
# #               "cot": "Needed params: ingredient list, container, mixing method, quantities (needed=4). Present: ingredient list, bowl, whisk (present=3). Missing: quantities. 3/4=0.75."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Stop condition exists. No explicit verification method beyond vague 'combine well'. No recovery."
# #             }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{
# #           "value": "0.0000",
# #           "cot": "placeholder"
# #         }},
# #         "doc_level_score": {{
# #           "resumability": {{ "value": "3", "cot": "Steps are delineated; no checkpoints." }},
# #           "reference_consistency": {{ "value": "Pass", "cot": "No ambiguous references; D_cons=1.0." }}
# #         }},
# #         "doc_level_score_calc": {{
# #           "value": "0.0000",
# #           "cot": "placeholder"
# #         }},
# #         "final_overall_score": {{
# #           "value": "0.0000",
# #           "cot": "placeholder"
# #         }}
# #       }}
# #     }}
# #   ]
# # }}

# # Reviewer output (YOUR expected format):
# # [
# #   {{
# #     "doc_id": "chocolate_cake",
# #     "pr_score": 0.95,
# #     "or_score": 0.90,
# #     "feedback": "PR: The solver's per-step judgments are mostly faithful to the step text and its own formulas. phi_goal=1 is correct because no explicit high-level goal label appears; the CoT correctly distinguishes actions from a goal statement. phi_select_spans uses NV/(NV+VIS) consistently and matches the counted cues. phi_params correctly treats quantities as missing in Step 2 and does not borrow parameters from Step 1. OR: The review is mostly aligned with blind-operationalizability: it flags vague endpoints like 'combine well' as verification-missing. One concern: Step 1's phi_select_spans=1.0 may be optimistic because 'prepare pans by spraying/buttering/flouring' assumes the user can confirm full coverage; the solver correctly sets verification=False, but the select/verification discussion could acknowledge non-visual difficulty explicitly.",
# #     "actions": [
# #       "In Step 1, update phi_select_spans.cot to acknowledge that 'even coating' is not operationalized; keep n_VIS=0 if you treat cues as specified objects/settings, but explicitly note in CoT that non-visual confirmation is missing.",
# #       "In Step 2, strengthen phi_fb.cot by stating that 'combine well' is a visual-default endpoint unless operationalized with timing/texture cues; keep verification=False."
# #     ]
# #   }}
# # ]

# # Refiner output:

# # {{
# #   "response": [
# #     {{
# #       "domain": ["cooking"],
# #       "solution": {{
# #         "step_score": {{
# #           "1": {{
# #             "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: added a blind-operationalizability note about missing non-visual confirmation for pan coating; numeric cue counts unchanged. This step has 2 cues explicitly specified: “350ºF” and “two 9-inch cake pans.” We treat “350ºF” as NV (objective setting) and treat pan selection as VIS in the sense that selecting/confirming the correct pans can require visual identification if pans are not otherwise labeled. Thus n_NV=1 and n_VIS=1, so NV/(NV+VIS)=1/(1+1)=0.5. Blind-operationalizability note: the instruction “spraying/buttering and lightly flouring” does not provide a non-visual method to confirm full/consistent coverage (no tactile/time/count-based check), which can make the step harder to execute independently without vision."
# #             }},
# #             "phi_params": {{
# #               "value": "1.0",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: none."
# #           }},
# #           "2": {{
# #             "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.6667"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_params": {{
# #               "value": "0.75",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: strengthened the explanation that “combine well” is visual-default unless operationalized; booleans unchanged. stop_condition=True because the step ends after adding ingredients and whisking. verification=False because “combine well” is a visual-default endpoint unless the step provides a non-visual operationalization (e.g., timing, texture cues, counting strokes); none is provided here. recovery=False because the step does not say what to do if the mixture is not combined (e.g., continue whisking for a specified time)."
# #             }}
# #           }},
# #           "3": {{
# #             "step_text": "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.3333"],
# #               "cot": "Change made: none."
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none. Cues include wet ingredient set, speed settings, boiling water, and the endpoint “until well combined.” Visual-default cues: “until well combined” (uniformity is usually visual) and “carefully add” (often assumes visual monitoring for splashing). Operational cues: ingredient list + speed settings. Using V=2 and NV=2 gives V/(NV+V)=2/(2+2)=0.5, which corresponds to the visual-dependence fraction used in this step’s original reasoning."
# #             }},
# #             "phi_params": {{
# #               "value": "0.8",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "False",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: none."
# #             }}
# #           }},
# #           "4": {{
# #             "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
# #             "phi_goal": {{
# #               "value": "1",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_act": {{
# #               "value": ["0.5"],
# #               "cot": "Change made: none. "
# #             }},
# #             "phi_select_spans": {{
# #               "value": ["0.6667"],
# #               "cot": "Change made: none. "
# #             }},
# #             "phi_params": {{
# #               "value": "0.75",
# #               "cot": "Change made: none."
# #             }},
# #             "phi_fb": {{
# #               "value": {{
# #                 "stop_condition": "True",
# #                 "verification": "True",
# #                 "recovery": "False"
# #               }},
# #               "cot": "Change made: none. "
# #             }}
# #           }}
# #         }},
# #         "step_level_score_calc": {{
# #           "value": "0.6264",
# #           "cot": "Change made: none (no numeric step-level values changed by reviewer actions), so the step-level aggregate remains the same as originally computed."
# #         }},
# #         "doc_level_score": {{
# #           "resumability": {{
# #             "value": "3",
# #             "cot": "Change made: none."
# #           }},
# #           "reference_consistency": {{
# #             "value": "Pass",
# #             "cot": "Change made: none."
# #           }}
# #         }},
# #         "doc_level_score_calc": {{
# #           "value": "0.8113",
# #           "cot": "Change made: none (doc-level values unchanged)."
# #         }},
# #         "final_overall_score": {{
# #           "value": "0.6634",
# #           "cot": "Change made: none (no numeric inputs changed)."
# #         }}
# #       }}
# #     }}
# #   ]
# # }}
# # """