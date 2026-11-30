"""Deterministic AMMO scores from verified Assessor judgments (paper Tables 8–9)."""

from __future__ import annotations

import math
from typing import Any

LAMBDA = 0.5
BETA = 5.0 / 7.0

# Cross-domain rank (Table 10 worth), most important first.
STEP_RANK_ORDER = (
    "execution_specificity",
    "feedback_recovery",
    "nonvisual_cues",
    "step_purpose",
    "step_atomicity",
)

# Instruction-set: Resumability favored over CRC (paper 42/45).
DOC_RANK_ORDER = ("resumability", "reference_consistency")


def to_dict(obj: Any) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return {k: to_dict(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_dict(v) for v in obj]
    if hasattr(obj, "model_dump"):
        return to_dict(obj.model_dump())
    if hasattr(obj, "dict"):
        return to_dict(obj.dict())
    return obj


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _rank_weights(n: int, lam: float = LAMBDA) -> list[float]:
    raw = [math.exp(-lam * r) for r in range(n)]
    total = sum(raw)
    return [w / total for w in raw]


def _mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _step_dimension_scores(step: dict) -> dict[str, float]:
    purpose = _int(step.get("step_purpose", {}).get("value"), 0)
    purpose = 1 if purpose else 0

    action_count = max(1, _int(step.get("action_count", {}).get("value"), 1))
    atomicity = 1.0 / action_count

    cues = step.get("nonvisual_cues") or {}
    n_nv = max(0, _int(cues.get("n_nv"), 0))
    n_vis = max(0, _int(cues.get("n_vis"), 0))
    denom = n_nv + n_vis
    nvc = 1.0 if denom == 0 else n_nv / denom

    eps = _int(step.get("execution_specificity", {}).get("value"), 1)
    eps = min(3, max(1, eps))
    eps_norm = (eps - 1) / 2.0

    frs = _int(step.get("feedback_recovery", {}).get("value"), 1)
    frs = min(3, max(1, frs))
    frs_norm = (frs - 1) / 2.0

    return {
        "step_purpose": float(purpose),
        "step_atomicity": atomicity,
        "nonvisual_cues": nvc,
        "execution_specificity": eps_norm,
        "feedback_recovery": frs_norm,
    }


def _doc_dimension_scores(doc: dict) -> dict[str, float]:
    res = min(3, max(1, _int(doc.get("resumability", {}).get("value"), 1)))
    crc = min(3, max(1, _int(doc.get("reference_consistency", {}).get("value"), 1)))
    return {
        "resumability": (res - 1) / 2.0,
        "reference_consistency": (crc - 1) / 2.0,
    }


def _weighted_sum(means: dict[str, float], order: tuple[str, ...]) -> float:
    weights = _rank_weights(len(order))
    return sum(weights[i] * float(means[name]) for i, name in enumerate(order))


def compute_ammo_scores(assessor_out: Any) -> dict:
    data = to_dict(assessor_out)
    solution = data["response"][0]["solution"]
    steps = solution.get("step_judgments") or {}
    numeric_steps = {
        str(key): value
        for key, value in steps.items()
        if str(key).isdigit() and isinstance(value, dict)
    }
    if not numeric_steps:
        raise ValueError("Assessor output contains no numeric step judgments.")
    ordered = [numeric_steps[key] for key in sorted(numeric_steps, key=int)]

    per_step = [_step_dimension_scores(st) for st in ordered]
    step_means = {
        name: _mean([row[name] for row in per_step]) for name in STEP_RANK_ORDER
    }
    s_step = _weighted_sum(step_means, STEP_RANK_ORDER)

    doc_means = _doc_dimension_scores(solution.get("doc_judgments") or {})
    s_doc = _weighted_sum(doc_means, DOC_RANK_ORDER)

    overall = BETA * s_step + (1.0 - BETA) * s_doc

    return {
        "per_step": per_step,
        "dimension_means": step_means,
        "doc_dimension_scores": doc_means,
        "step_level_score": round(s_step, 4),
        "doc_level_score": round(s_doc, 4),
        "final_overall_score": round(overall, 4),
        "aggregation": {
            "lambda": LAMBDA,
            "beta": BETA,
            "step_rank_order": list(STEP_RANK_ORDER),
            "doc_rank_order": list(DOC_RANK_ORDER),
            "step_weights": [round(w, 4) for w in _rank_weights(len(STEP_RANK_ORDER))],
            "doc_weights": [round(w, 4) for w in _rank_weights(len(DOC_RANK_ORDER))],
        },
    }


def attach_ammo_scores(assessor_out: Any) -> tuple[dict, dict]:
    data = to_dict(assessor_out)
    result = compute_ammo_scores(data)
    solution = data["response"][0]["solution"]
    solution["dimension_scores"] = {
        "step_means": {k: round(v, 4) for k, v in result["dimension_means"].items()},
        "doc": {k: round(v, 4) for k, v in result["doc_dimension_scores"].items()},
        "per_step": [{k: round(v, 4) for k, v in row.items()} for row in result["per_step"]],
    }
    solution["step_level_score"] = {
        "value": f"{result['step_level_score']:.4f}",
        "source": "computation_module",
    }
    solution["doc_level_score"] = {
        "value": f"{result['doc_level_score']:.4f}",
        "source": "computation_module",
    }
    solution["final_overall_score"] = {
        "value": f"{result['final_overall_score']:.4f}",
        "source": "computation_module",
        "aggregation": result["aggregation"],
    }
    return data, result
