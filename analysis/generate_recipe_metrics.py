#!/usr/bin/env python3
"""Create reproducible, paper-oriented metrics from recipe transformation outputs.

The script writes recipe-level and step-level CSV files, a JSON summary, and a
manual-review template. It deliberately calls keyword metrics *screening
proxies*: they identify candidates for review and are not semantic labels or a
hallucination rate.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
LLM_OUTPUT_DIR = ROOT / "Datasets" / "Outputs" / "LLMOutput"
AMMO_OUTPUT_DIR = ROOT / "Datasets" / "Outputs" / "AMMOOutputs"
METRICS_DIR = ROOT / "analysis" / "metrics"

# These document-oriented patterns are intentionally broad. The generated
# metrics retain the actual matches, so a researcher can inspect false
# positives such as an ingredient name containing a colour word.
VISUAL_PATTERNS = {
    "brown": r"\bbrown\b",
    "golden": r"\bgolden\b",
    "shimmering": r"\bshimmering\b",
    "smooth": r"\bsmooth\b",
    "evenly": r"\bevenly\b",
    "clear": r"\bclear\b",
    "colour/color": r"\b(?:colour|color)\b",
    "look/looks": r"\blooks?\b",
    "visual/visually": r"\bvisual(?:ly)?\b",
}

NONVISUAL_OPERATIONAL_PATTERNS = {
    "listen": r"\blisten\b",
    "sound": r"\bsound\b",
    "smell": r"\bsmell\b",
    "tactile": r"\btactile\b",
    "touch": r"\btouch\b",
    "feel": r"\bfeel\b",
    "timer": r"\btimer\b",
    "thermometer": r"\bthermometer\b",
    "beep": r"\bbeep\b",
    "readout": r"\breadout\b",
    "weigh": r"\bweigh\b",
    "weight": r"\bweight\b",
    "measure": r"\bmeasure\b",
    "tongs": r"\btongs\b",
    "utensil": r"\butensil\b",
}

RECIPE_EXCLUSIONS = {"Chair", "Toaster1"}
DIMENSIONS = ("IE", "SA", "NVC", "EPS", "FRS")


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=columns,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def clean_export_text(value: Any) -> str:
    """Keep metric CSVs clean without changing source JSON or scoring semantics."""
    return "\n".join(line.rstrip() for line in str(value).strip().splitlines())


def matched_labels(text: str, patterns: dict[str, str]) -> list[str]:
    return [label for label, pattern in patterns.items() if re.search(pattern, text, re.IGNORECASE)]


def has_section(text: str, label: str) -> bool:
    return bool(re.search(rf"(?im)^\s*{re.escape(label)}\s*:", text))


def has_nonvisual_cue_label(text: str) -> bool:
    """Counts an explicit cue label even when it appears inline, not only as a heading."""
    return bool(re.search(r"(?i)\bnonvisual cues?\b", text))


def as_number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def recipe_name_from_output(path: Path) -> str:
    suffix = "_transformer.json"
    return path.name[: -len(suffix)]


def extract_ammo_steps(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    payload = read_json(path)
    try:
        judgments = payload["response"][0]["solution"]["step_judgments"]
    except (KeyError, IndexError, TypeError):
        return {}
    return {str(key): value for key, value in judgments.items() if str(key).isdigit() and isinstance(value, dict)}


def numeric_sort_key(identifier: str) -> tuple[int, str]:
    return (int(identifier), identifier) if identifier.isdigit() else (10**9, identifier)


def final_verifier_acceptance(trace_path: Path) -> bool | None:
    if not trace_path.exists():
        return None
    trace = trace_path.read_text(encoding="utf-8", errors="replace")
    matches = re.findall(r'"accepted"\s*:\s*(true|false)', trace, flags=re.IGNORECASE)
    if not matches:
        return None
    return matches[-1].lower() == "true"


def record_dimensions(record: dict[str, Any]) -> set[str]:
    entries = record.get("ammo_deficits_addressed", [])
    if not isinstance(entries, list):
        return set()
    return {
        str(entry.get("dimension"))
        for entry in entries
        if isinstance(entry, dict) and entry.get("dimension")
    }


def ammo_value(step: dict[str, Any], section: str, field: str = "value") -> float | None:
    component = step.get(section, {})
    return as_number(component.get(field)) if isinstance(component, dict) else None


def bool_int(value: bool | None) -> int | None:
    return None if value is None else int(value)


def safe_ratio(numerator: int | float, denominator: int | float) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def round_mean(values: list[int | float]) -> float | None:
    return round(mean(values), 4) if values else None


def main() -> None:
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    step_rows: list[dict[str, Any]] = []
    recipe_rows: list[dict[str, Any]] = []

    outputs = sorted(LLM_OUTPUT_DIR.glob("*_transformer.json"), key=lambda item: item.name.lower())
    for output_path in outputs:
        recipe_id = recipe_name_from_output(output_path)
        if recipe_id in RECIPE_EXCLUSIONS:
            continue

        result = read_json(output_path)
        records = result.get("records", []) if isinstance(result, dict) else []
        if not isinstance(records, list):
            records = []

        ammo_steps = extract_ammo_steps(AMMO_OUTPUT_DIR / f"{recipe_id}.json")
        expected_ids = sorted(ammo_steps, key=numeric_sort_key)
        output_ids = [str(record.get("source_step_id", "")) for record in records if isinstance(record, dict)]
        trace_path = LLM_OUTPUT_DIR / f"{recipe_id}_intermediate.txt"

        recipe_step_rows: list[dict[str, Any]] = []
        for record_index, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                continue
            source_step_id = str(record.get("source_step_id", ""))
            source_step = ammo_steps.get(source_step_id, {})
            ammo_text = str(source_step.get("step_text", ""))
            original_text_raw = str(record.get("original_instruction", ""))
            original_text = clean_export_text(original_text_raw)
            final_text = clean_export_text(record.get("final_instruction", ""))
            visual_matches = matched_labels(final_text, VISUAL_PATTERNS)
            nonvisual_matches = matched_labels(final_text, NONVISUAL_OPERATIONAL_PATTERNS)
            addressed = record_dimensions(record)

            row = {
                "recipe_id": recipe_id,
                "source_step_id": source_step_id,
                "record_index": record_index,
                "source_step_exists_in_ammo": int(bool(source_step)),
                "source_text_exact_match_to_ammo": int(
                    bool(source_step) and original_text_raw == ammo_text
                ),
                "source_instruction": original_text,
                "final_instruction": final_text,
                "source_word_count": word_count(original_text),
                "final_word_count": word_count(final_text),
                "expansion_ratio": safe_ratio(word_count(final_text), word_count(original_text)),
                "final_has_purpose_section": int(has_section(final_text, "Purpose")),
                "final_has_actions_section": int(has_section(final_text, "Actions")),
                "final_contains_nonvisual_cue_label": int(has_nonvisual_cue_label(final_text)),
                "final_has_recovery_section": int(has_section(final_text, "Recovery")),
                "visual_language_flag": int(bool(visual_matches)),
                "visual_language_terms": " | ".join(visual_matches),
                "operational_nonvisual_proxy_flag": int(bool(nonvisual_matches)),
                "operational_nonvisual_proxy_terms": " | ".join(nonvisual_matches),
                "visual_and_nonvisual_proxy_flag": int(bool(visual_matches) and bool(nonvisual_matches)),
                "addressed_dimensions": " | ".join(sorted(addressed)),
                **{f"metadata_addresses_{dimension}": int(dimension in addressed) for dimension in DIMENSIONS},
                "ammo_step_purpose_value": ammo_value(source_step, "step_purpose"),
                "ammo_action_count": ammo_value(source_step, "action_count"),
                "ammo_nonvisual_n_nv": ammo_value(source_step, "nonvisual_cues", "n_nv"),
                "ammo_nonvisual_n_vis": ammo_value(source_step, "nonvisual_cues", "n_vis"),
                "ammo_execution_specificity_value": ammo_value(source_step, "execution_specificity"),
                "ammo_feedback_recovery_value": ammo_value(source_step, "feedback_recovery"),
            }
            step_rows.append(row)
            recipe_step_rows.append(row)

        source_count = len(expected_ids)
        record_count = len(recipe_step_rows)
        exact_matches = sum(row["source_text_exact_match_to_ammo"] for row in recipe_step_rows)
        purpose_count = sum(row["final_has_purpose_section"] for row in recipe_step_rows)
        actions_count = sum(row["final_has_actions_section"] for row in recipe_step_rows)
        nvc_label_count = sum(row["final_contains_nonvisual_cue_label"] for row in recipe_step_rows)
        recovery_count = sum(row["final_has_recovery_section"] for row in recipe_step_rows)
        visual_count = sum(row["visual_language_flag"] for row in recipe_step_rows)
        operational_nvc_count = sum(row["operational_nonvisual_proxy_flag"] for row in recipe_step_rows)
        combined_count = sum(row["visual_and_nonvisual_proxy_flag"] for row in recipe_step_rows)
        source_purpose_missing = sum(row["ammo_step_purpose_value"] == 0 for row in recipe_step_rows)
        source_multi_action = sum((row["ammo_action_count"] or 0) > 1 for row in recipe_step_rows)
        source_low_execution = sum(
            value is not None and value <= 1
            for value in (row["ammo_execution_specificity_value"] for row in recipe_step_rows)
        )
        source_low_feedback = sum(
            value is not None and value <= 1
            for value in (row["ammo_feedback_recovery_value"] for row in recipe_step_rows)
        )

        recipe_rows.append(
            {
                "recipe_id": recipe_id,
                "output_file": str(output_path.relative_to(ROOT)),
                "ammo_file": str((AMMO_OUTPUT_DIR / f"{recipe_id}.json").relative_to(ROOT)),
                "intermediate_trace_file": str(trace_path.relative_to(ROOT)),
                "source_step_count": source_count,
                "final_record_count": record_count,
                "count_coverage_rate": safe_ratio(record_count, source_count),
                "source_id_alignment": int(output_ids == expected_ids),
                "original_text_exact_matches": exact_matches,
                "original_text_exact_match_rate": safe_ratio(exact_matches, record_count),
                "mean_source_word_count": round_mean([row["source_word_count"] for row in recipe_step_rows]),
                "mean_final_word_count": round_mean([row["final_word_count"] for row in recipe_step_rows]),
                "mean_expansion_ratio": round_mean(
                    [row["expansion_ratio"] for row in recipe_step_rows if row["expansion_ratio"] is not None]
                ),
                "final_purpose_section_count": purpose_count,
                "final_purpose_section_rate": safe_ratio(purpose_count, record_count),
                "final_actions_section_count": actions_count,
                "final_actions_section_rate": safe_ratio(actions_count, record_count),
                "final_nonvisual_cue_label_count": nvc_label_count,
                "final_nonvisual_cue_label_rate": safe_ratio(nvc_label_count, record_count),
                "final_recovery_section_count": recovery_count,
                "final_recovery_section_rate": safe_ratio(recovery_count, record_count),
                "visual_language_record_count": visual_count,
                "visual_language_record_rate": safe_ratio(visual_count, record_count),
                "operational_nonvisual_proxy_record_count": operational_nvc_count,
                "operational_nonvisual_proxy_record_rate": safe_ratio(operational_nvc_count, record_count),
                "visual_and_nonvisual_proxy_record_count": combined_count,
                "visual_and_nonvisual_proxy_record_rate": safe_ratio(combined_count, record_count),
                **{
                    f"metadata_addresses_{dimension}_count": sum(
                        row[f"metadata_addresses_{dimension}"] for row in recipe_step_rows
                    )
                    for dimension in DIMENSIONS
                },
                "ammo_source_purpose_missing_count": source_purpose_missing,
                "ammo_source_multi_action_count": source_multi_action,
                "ammo_source_low_execution_specificity_count": source_low_execution,
                "ammo_source_low_feedback_recovery_count": source_low_feedback,
                "final_verifier_accepted": bool_int(final_verifier_acceptance(trace_path)),
            }
        )

    step_columns = [
        "recipe_id",
        "source_step_id",
        "record_index",
        "source_step_exists_in_ammo",
        "source_text_exact_match_to_ammo",
        "source_instruction",
        "final_instruction",
        "source_word_count",
        "final_word_count",
        "expansion_ratio",
        "final_has_purpose_section",
        "final_has_actions_section",
        "final_contains_nonvisual_cue_label",
        "final_has_recovery_section",
        "visual_language_flag",
        "visual_language_terms",
        "operational_nonvisual_proxy_flag",
        "operational_nonvisual_proxy_terms",
        "visual_and_nonvisual_proxy_flag",
        "addressed_dimensions",
        *[f"metadata_addresses_{dimension}" for dimension in DIMENSIONS],
        "ammo_step_purpose_value",
        "ammo_action_count",
        "ammo_nonvisual_n_nv",
        "ammo_nonvisual_n_vis",
        "ammo_execution_specificity_value",
        "ammo_feedback_recovery_value",
    ]
    recipe_columns = [
        "recipe_id",
        "output_file",
        "ammo_file",
        "intermediate_trace_file",
        "source_step_count",
        "final_record_count",
        "count_coverage_rate",
        "source_id_alignment",
        "original_text_exact_matches",
        "original_text_exact_match_rate",
        "mean_source_word_count",
        "mean_final_word_count",
        "mean_expansion_ratio",
        "final_purpose_section_count",
        "final_purpose_section_rate",
        "final_actions_section_count",
        "final_actions_section_rate",
        "final_nonvisual_cue_label_count",
        "final_nonvisual_cue_label_rate",
        "final_recovery_section_count",
        "final_recovery_section_rate",
        "visual_language_record_count",
        "visual_language_record_rate",
        "operational_nonvisual_proxy_record_count",
        "operational_nonvisual_proxy_record_rate",
        "visual_and_nonvisual_proxy_record_count",
        "visual_and_nonvisual_proxy_record_rate",
        *[f"metadata_addresses_{dimension}_count" for dimension in DIMENSIONS],
        "ammo_source_purpose_missing_count",
        "ammo_source_multi_action_count",
        "ammo_source_low_execution_specificity_count",
        "ammo_source_low_feedback_recovery_count",
        "final_verifier_accepted",
    ]
    write_csv(METRICS_DIR / "step_level_metrics.csv", step_rows, step_columns)
    write_csv(METRICS_DIR / "recipe_level_metrics.csv", recipe_rows, recipe_columns)

    accepted = sum(row["final_verifier_accepted"] == 1 for row in recipe_rows)
    rejected = sum(row["final_verifier_accepted"] == 0 for row in recipe_rows)
    unknown = sum(row["final_verifier_accepted"] is None for row in recipe_rows)
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "included_output_type": "recipe transformation JSONs",
            "excluded_non_recipe_outputs": sorted(RECIPE_EXCLUSIONS),
            "recipe_count": len(recipe_rows),
            "step_count": len(step_rows),
        },
        "aggregate_metrics": {
            "record_count_matches_source_count": sum(
                row["source_step_count"] == row["final_record_count"] for row in recipe_rows
            ),
            "source_id_alignment_rate": safe_ratio(
                sum(row["source_id_alignment"] for row in recipe_rows), len(recipe_rows)
            ),
            "original_text_exact_match_rate": safe_ratio(
                sum(row["original_text_exact_matches"] for row in recipe_rows), len(step_rows)
            ),
            "mean_final_to_source_word_expansion_ratio": round_mean(
                [row["mean_expansion_ratio"] for row in recipe_rows if row["mean_expansion_ratio"] is not None]
            ),
            "purpose_section_rate": safe_ratio(
                sum(row["final_purpose_section_count"] for row in recipe_rows), len(step_rows)
            ),
            "actions_section_rate": safe_ratio(
                sum(row["final_actions_section_count"] for row in recipe_rows), len(step_rows)
            ),
            "explicit_nonvisual_cue_label_rate": safe_ratio(
                sum(row["final_nonvisual_cue_label_count"] for row in recipe_rows), len(step_rows)
            ),
            "recovery_section_rate": safe_ratio(
                sum(row["final_recovery_section_count"] for row in recipe_rows), len(step_rows)
            ),
            "visual_language_screen_rate": safe_ratio(
                sum(row["visual_language_record_count"] for row in recipe_rows), len(step_rows)
            ),
            "operational_nonvisual_proxy_rate": safe_ratio(
                sum(row["operational_nonvisual_proxy_record_count"] for row in recipe_rows), len(step_rows)
            ),
            "visual_and_nonvisual_proxy_rate": safe_ratio(
                sum(row["visual_and_nonvisual_proxy_record_count"] for row in recipe_rows), len(step_rows)
            ),
            "metadata_dimensions_addressed": {
                dimension: sum(row[f"metadata_addresses_{dimension}_count"] for row in recipe_rows)
                for dimension in DIMENSIONS
            },
            "final_verifier": {
                "accepted_recipes": accepted,
                "rejected_recipes": rejected,
                "unknown_recipes": unknown,
                "acceptance_rate": safe_ratio(accepted, len(recipe_rows)),
            },
        },
        "lexical_screening_patterns": {
            "visual_language": list(VISUAL_PATTERNS),
            "operational_nonvisual_proxy": list(NONVISUAL_OPERATIONAL_PATTERNS),
        },
        "important_limitations": [
            "Keyword screens are candidate-finding proxies, not semantic accessibility or hallucination labels.",
            "AMMO values are model-generated diagnostic judgments, not independent ground truth.",
            "A final verifier acceptance is recorded as pipeline output, not treated as a safety or usability certification.",
            "Hallucination and blind-operability rates require independent human annotation; use manual_review_template.csv.",
        ],
    }
    with (METRICS_DIR / "metrics_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    template_path = METRICS_DIR / "manual_review_template.csv"
    template_columns = [
        "recipe_id",
        "source_step_id",
        "source_instruction",
        "final_instruction",
        "factual_source_faithfulness",
        "nonvisual_operability",
        "safety_assessment",
        "primary_issue_type",
        "reviewer_confidence_1_to_5",
        "annotator_id",
        "notes",
    ]
    existing_annotations: dict[tuple[str, str], dict[str, str]] = {}
    if template_path.exists():
        with template_path.open(newline="", encoding="utf-8") as handle:
            existing_annotations = {
                (row["recipe_id"], row["source_step_id"]): row
                for row in csv.DictReader(handle)
                if row.get("recipe_id") and row.get("source_step_id")
            }

    template_rows = []
    for row in step_rows:
        key = (row["recipe_id"], row["source_step_id"])
        prior = existing_annotations.get(key, {})
        template_rows.append(
            {
                "recipe_id": row["recipe_id"],
                "source_step_id": row["source_step_id"],
                "source_instruction": row["source_instruction"],
                "final_instruction": row["final_instruction"],
                "factual_source_faithfulness": prior.get("factual_source_faithfulness", ""),
                "nonvisual_operability": prior.get("nonvisual_operability", ""),
                "safety_assessment": prior.get("safety_assessment", ""),
                "primary_issue_type": prior.get("primary_issue_type", ""),
                "reviewer_confidence_1_to_5": prior.get("reviewer_confidence_1_to_5", ""),
                "annotator_id": prior.get("annotator_id", ""),
                "notes": prior.get("notes", ""),
            }
        )
    write_csv(template_path, template_rows, template_columns)

    print(f"Wrote {len(recipe_rows)} recipe rows and {len(step_rows)} step rows to {METRICS_DIR}")


if __name__ == "__main__":
    main()
