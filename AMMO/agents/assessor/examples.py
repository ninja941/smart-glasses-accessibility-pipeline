assessor_input_example = {
    "doc_id": "chocolate_cake",
    "domain": "cooking",
    "steps": [
        "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
        "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
        "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
        "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
    ],
}

assessor_output_example = {
    "response": [
        {
            "domain": ["cooking"],
            "solution": {
                "step_judgments": {
                    "1": {
                        "step_text": "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
                        "step_purpose": {
                            "value": 0,
                            "cot": "The step lists actions (preheat; prepare pans) and never states a high-level purpose such as 'prepare the oven and pans for baking.'",
                        },
                        "action_count": {
                            "value": 2,
                            "cot": "Two independently executable units: (1) preheat the oven to 350ºF; (2) prepare two 9-inch pans. Spray vs butter+flour are alternative methods for the same pan-prep goal.",
                        },
                        "nonvisual_cues": {
                            "n_nv": 2,
                            "n_vis": 0,
                            "cot": "Artifacts: oven temperature 350ºF (NV numeric/control); 9-inch cake pans (NV size spec). No color/visual-only identifiers.",
                        },
                        "execution_specificity": {
                            "value": 3,
                            "cot": "Oven temperature, pan count, pan size, and prep method are specified. Completion is setting the oven and finishing pan prep.",
                        },
                        "feedback_recovery": {
                            "value": 1,
                            "cot": "No check of the resulting oven/pan state and no recovery if the wrong pan size or temperature is used.",
                        },
                    },
                    "2": {
                        "step_text": "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
                        "step_purpose": {
                            "value": 0,
                            "cot": "Only actions; no explicit purpose such as 'mix the dry ingredients.'",
                        },
                        "action_count": {
                            "value": 2,
                            "cot": "(1) add the listed dry ingredients to a large bowl; (2) whisk to combine.",
                        },
                        "nonvisual_cues": {
                            "n_nv": 2,
                            "n_vis": 1,
                            "cot": "NV: named ingredients; large bowl. VIS: 'combine well' is a visual uniformity endpoint with no tactile/time alternative.",
                        },
                        "execution_specificity": {
                            "value": 2,
                            "cot": "Ingredients, container, and method are given, but quantities are missing, so consequential guesswork remains.",
                        },
                        "feedback_recovery": {
                            "value": 1,
                            "cot": "No nonvisual outcome check and no recovery if lumps remain or an ingredient is omitted.",
                        },
                    },
                    "3": {
                        "step_text": "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
                        "step_purpose": {
                            "value": 0,
                            "cot": "No high-level purpose statement; only mixing actions.",
                        },
                        "action_count": {
                            "value": 3,
                            "cot": "(1) add wet ingredients to flour mixture; (2) mix on medium speed; (3) reduce speed and add boiling water.",
                        },
                        "nonvisual_cues": {
                            "n_nv": 2,
                            "n_vis": 2,
                            "cot": "NV: named wet ingredients; mixer speed labels. VIS: 'until well combined' (twice) and 'carefully add' without a nonvisual monitoring method.",
                        },
                        "execution_specificity": {
                            "value": 2,
                            "cot": "Speeds and boiling water are specified, but amounts/egg count are missing.",
                        },
                        "feedback_recovery": {
                            "value": 1,
                            "cot": "No nonvisual batter check and no recovery for splash, overmixing, or wrong consistency.",
                        },
                    },
                    "4": {
                        "step_text": "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
                        "step_purpose": {
                            "value": 0,
                            "cot": "No explicit purpose such as 'bake the cake layers.'",
                        },
                        "action_count": {
                            "value": 2,
                            "cot": "(1) divide batter between pans; (2) bake until the toothpick test passes.",
                        },
                        "nonvisual_cues": {
                            "n_nv": 2,
                            "n_vis": 1,
                            "cot": "NV: 30--35 minutes (timer); toothpick test can be tactile. VIS: 'evenly' portioning with no nonvisual method.",
                        },
                        "execution_specificity": {
                            "value": 2,
                            "cot": "Time and toothpick doneness are specified. Bake temperature is not restated in this step. 'Evenly' is underspecified.",
                        },
                        "feedback_recovery": {
                            "value": 2,
                            "cot": "Toothpick test checks doneness, but there is no recovery if it is not clean (e.g. bake longer and retest).",
                        },
                    },
                },
                "doc_judgments": {
                    "resumability": {
                        "value": 2,
                        "cot": "Steps are ordered, but there are no checkpoints stating what the batter/pans should be like before continuing.",
                    },
                    "reference_consistency": {
                        "value": 3,
                        "cot": "Names stay stable: flour mixture becomes cake batter after wet ingredients; prepared pans persist; oven is unambiguous.",
                    },
                },
            },
        }
    ]
}

assessor_bad_input_example = {
    "doc_id": "red_cap",
    "domain": "assembly",
    "steps": ["Remove the red protective cap from the base."],
}

assessor_bad_output_example = {
    "response": [
        {
            "domain": ["assembly"],
            "solution": {
                "step_judgments": {
                    "1": {
                        "step_text": "Remove the red protective cap from the base.",
                        "step_purpose": {
                            "value": 1,
                            "cot": "INCORRECT: treats inferred intent 'expose the base for assembly' as stated purpose. The step only lists an action.",
                        },
                        "action_count": {
                            "value": 1,
                            "cot": "One action: remove the cap.",
                        },
                        "nonvisual_cues": {
                            "n_nv": 2,
                            "n_vis": 0,
                            "cot": "INCORRECT: credits cap and base as nonvisual from familiarity. Color 'red' is visual; neither artifact has a tactile identifier in the text.",
                        },
                        "execution_specificity": {
                            "value": 3,
                            "cot": "INCORRECT: full support claimed despite no how-to or completion condition beyond the action verb.",
                        },
                        "feedback_recovery": {
                            "value": 2,
                            "cot": "INCORRECT: invents a check that is not in the step text.",
                        },
                    }
                },
                "doc_judgments": {
                    "resumability": {
                        "value": 3,
                        "cot": "INCORRECT: one unlabeled action is not full resumability support.",
                    },
                    "reference_consistency": {
                        "value": 3,
                        "cot": "Single step; consistency is not demonstrated across a sequence.",
                    },
                },
            },
        }
    ]
}
