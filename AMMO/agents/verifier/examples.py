verifier_input_example = {
    "doc_id": "red_cap",
    "assessor_error": "step_purpose=1 and n_nv=2 for 'Remove the red protective cap from the base.'",
}

verifier_output_example = {
    "response": [
        {
            "doc_id": "red_cap",
            "v_score": 0.0,
            "feedback": "PR_reason: Step Purpose is 1 but the step never states a purpose. Nonvisual Cue Availability credits cap and base as NV despite the only identifier being the visual color 'red'. OR_reason: The assessment overstates nonvisual support. Summary: invents purpose and nonvisual identifiers.",
            "actions": [
                "In step 1 step_purpose.value, change 1 to 0 because the step only lists an action.",
                "In step 1 nonvisual_cues.n_nv, change 2 to 0 and n_vis to 2 because 'red protective cap' and 'base' have no nonvisual identifiers in the step text.",
                "In step 1 execution_specificity.value, change 3 to 1 because how to find/remove the cap and when removal is complete are unspecified.",
                "In step 1 feedback_recovery.value, change 2 to 1 because no outcome check or recovery is written.",
            ],
        }
    ]
}
