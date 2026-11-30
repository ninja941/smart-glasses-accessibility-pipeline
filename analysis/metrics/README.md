# Recipe Transformation Metrics

Run the reproducible metric extraction from the repository root:

```bash
python3 analysis/generate_recipe_metrics.py
```

The script reads recipe transformation results in `Datasets/Outputs/LLMOutput` and matched AMMO results in `Datasets/Outputs/AMMOOutputs`. It excludes the non-recipe `Chair` and `Toaster1` outputs.

## Outputs

- `recipe_level_metrics.csv` — one row per recipe; useful for reporting sample-level results and comparing recipes.
- `step_level_metrics.csv` — one row per source/transformed step; useful for quantitative analysis and sampling for manual review.
- `metrics_summary.json` — corpus totals, rates, pattern dictionaries, and limits of interpretation.
- `manual_review_template.csv` — one row per step for independent human annotation. The generator will not overwrite it once it exists.

## Paper-safe interpretation

These metrics are divided into three types:

| Metric family | What it measures | What it must not be called |
|---|---|---|
| Structural fidelity | Source-step coverage, ID alignment, exact copied-source-text alignment | Semantic correctness or source faithfulness |
| Output-structure metrics | Presence of Purpose, Actions, Recovery headings, and an explicit nonvisual-cue label; output expansion | Accessible usability |
| Keyword-screen metrics | Presence of selected visual terms and selected nonvisual-operational terms | Hallucination rate, blind usability rate, or safety rate |

`visual_language_*` and `operational_nonvisual_proxy_*` are deliberately named as screening proxies. They support transparent sampling and error analysis, but require manual review because keywords have false positives and false negatives.

## Required human labels for a paper claim

Use `manual_review_template.csv` to annotate at least a random or stratified sample. Recommended controlled labels:

| Column | Allowed values |
|---|---|
| `factual_source_faithfulness` | `supported`, `unsupported`, `contradicted`, `unclear` |
| `nonvisual_operability` | `fully_operational`, `partial`, `not_operational`, `not_applicable` |
| `safety_assessment` | `safe`, `concern`, `severe_concern`, `not_applicable` |
| `primary_issue_type` | `none`, `unsupported_parameter`, `unsupported_tool`, `unsupported_condition`, `visual_only_completion`, `pseudo_nonvisual_cue`, `missing_recovery`, `source_unusable`, `other` |

For publication-quality results, use at least two independent annotators, resolve disagreements, and report agreement (for example, Cohen's kappa). The automatic verifier's `accepted` result is a pipeline signal—not independent ground truth.
