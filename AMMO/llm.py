import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from openai import LengthFinishReasonError

from agents.assessor.prompt import assessor_prompt, assessor_json_schema
from agents.assessor.examples import assessor_input_example, assessor_output_example
from agents.verifier.prompt import verifier_prompt, verifier_json_schema
from agents.verifier.examples import verifier_output_example
from computation import attach_ammo_scores, to_dict

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env", override=True)
INPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "InventoryGenOutput"
OUTPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "AMMOOutputs"
# AMMO's structured assessments are compact.  A moderate completion limit plus
# low reasoning effort prevents a revision from spending the whole response on
# hidden reasoning and returning no JSON at all.
MAX_COMPLETION_TOKENS = 16_000
MAX_INITIAL_ASSESSOR_ATTEMPTS = 2


def snap_v_score(verifier_out: dict) -> float:
    raw = float(to_dict(verifier_out)["response"][0].get("v_score", 0.0))
    return min([0.0, 0.5, 1.0], key=lambda t: abs(t - raw))


def normalize_doc_payload(raw: object, fallback_doc_id: str) -> dict:
    """
    Convert arbitrary JSON into:
      {"doc_id": str, "domain": str, "steps": [str, ...]}
    """
    obj = raw

    if isinstance(obj, list):
        if not obj:
            raise ValueError("Input JSON is an empty list; cannot normalize.")
        obj = obj[0]

    if isinstance(obj, dict) and not {"doc_id", "domain", "steps"}.issubset(obj.keys()):
        for v in obj.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                cand = v[0]
                if {"domain", "steps"}.issubset(cand.keys()):
                    obj = cand
                break

    if not isinstance(obj, dict):
        raise ValueError(f"Unsupported JSON structure: {type(obj)}")

    domain = obj.get("domain", None)
    steps = obj.get("steps", None)
    doc_id = obj.get("doc_id", fallback_doc_id)

    if domain is None or steps is None:
        raise ValueError(
            f"Normalized payload missing 'domain' or 'steps'. Keys present: {list(obj.keys())}"
        )
    if not isinstance(steps, list) or not all(isinstance(s, str) for s in steps):
        raise ValueError("'steps' must be a list of strings.")

    return {"doc_id": str(doc_id), "domain": str(domain), "steps": steps}


def assessor_step_coverage(assessor_out: object, expected_count: int) -> str | None:
    """Return a coverage error unless the assessor judged every source step."""
    data = to_dict(assessor_out)
    try:
        judgments = data["response"][0]["solution"]["step_judgments"]
    except (KeyError, IndexError, TypeError):
        return "response does not contain step_judgments"
    if not isinstance(judgments, dict):
        return "step_judgments is not an object"

    expected_ids = [str(index) for index in range(1, expected_count + 1)]
    found_ids = {str(key) for key, value in judgments.items()
                 if str(key).isdigit() and isinstance(value, dict)}
    missing = [step_id for step_id in expected_ids if step_id not in found_ids]
    unexpected = sorted(found_ids - set(expected_ids), key=int)
    if not missing and not unexpected and len(found_ids) == expected_count:
        return None
    details = []
    if missing:
        details.append(f"missing steps: {', '.join(missing)}")
    if unexpected:
        details.append(f"unexpected steps: {', '.join(unexpected)}")
    if len(found_ids) != expected_count:
        details.append(f"step count: {len(found_ids)} instead of {expected_count}")
    return "; ".join(details)


def add_missing_step_fallbacks(assessor_out: object, doc_payload: dict) -> tuple[dict, list[str]]:
    """Add conservative judgments for steps repeatedly omitted by the assessor.

    The fallback deliberately marks every assessed dimension as weak so the
    transformer receives a clear signal to preserve and strengthen the missing
    source step rather than treating it as adequately assessed.
    """
    data = to_dict(assessor_out)
    try:
        judgments = data["response"][0]["solution"]["step_judgments"]
    except (KeyError, IndexError, TypeError):
        return data, []
    if not isinstance(judgments, dict):
        return data, []

    added = []
    for index, step_text in enumerate(doc_payload["steps"], start=1):
        step_id = str(index)
        if step_id in judgments:
            continue
        judgments[step_id] = {
            "step_text": step_text,
            "step_purpose": {
                "value": 0,
                "cot": "Fallback judgment: the assessor omitted this source step.",
            },
            "action_count": {
                "value": 1,
                "cot": "Fallback judgment: preserve the source step as one action unit.",
            },
            "nonvisual_cues": {
                "n_nv": 0,
                "n_vis": 1,
                "cot": "Fallback judgment: require review for nonvisual accessibility.",
            },
            "execution_specificity": {
                "value": 1,
                "cot": "Fallback judgment: require review for execution detail.",
            },
            "feedback_recovery": {
                "value": 1,
                "cot": "Fallback judgment: require review for feedback and recovery.",
            },
        }
        added.append(step_id)
    return data, added


class DualAgent:
    def __init__(self) -> None:
        self.model = "gpt-5-nano"
        self.assessor_llm = ChatOpenAI(
            model=self.model,
            temperature=0,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
            reasoning_effort="low",
        ).with_structured_output(
            assessor_json_schema
        )
        self.verifier_llm = ChatOpenAI(
            model=self.model,
            temperature=0,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
            reasoning_effort="low",
        ).with_structured_output(
            verifier_json_schema
        )

    @staticmethod
    def _coverage_requirement(doc_payload: dict) -> str:
        step_ids = ", ".join(str(index) for index, _ in enumerate(doc_payload["steps"], start=1))
        return (
            "\nREQUIRED STEP COVERAGE: Include exactly one numeric step_judgments entry "
            f"for every source step ID in this ordered list: {step_ids}. Do not omit, "
            "merge, or stop before any source step."
        )

    def _fewshot(self, examples, messages) -> FewShotChatMessagePromptTemplate:
        example_prompt = ChatPromptTemplate.from_messages(messages)
        return FewShotChatMessagePromptTemplate(example_prompt=example_prompt, examples=examples)

    def get_assessor_response(
        self,
        doc_payload: dict,
        previous_assessor=None,
        verifier_out=None,
    ):
        examples = [
            {
                "input": json.dumps(assessor_input_example, ensure_ascii=False),
                "output": json.dumps(assessor_output_example, ensure_ascii=False),
            },
        ]
        few_shot = self._fewshot(examples, [("human", "{input}"), ("ai", "{output}")])

        if previous_assessor is None:
            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", assessor_prompt + self._coverage_requirement(doc_payload)),
                    few_shot,
                    ("human", "{input}"),
                ]
            )
            chain = prompt | self.assessor_llm
            return chain.invoke({"input": json.dumps(doc_payload, ensure_ascii=False)})

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", assessor_prompt + self._coverage_requirement(doc_payload)),
                few_shot,
                ("human", "INPUT_DOC:\n{input}"),
                ("human", "PREVIOUS_ASSESSOR_OUTPUT:\n{previous}"),
                ("human", "VERIFIER_OUTPUT:\n{verifier}"),
            ]
        )
        chain = prompt | self.assessor_llm
        return chain.invoke(
            {
                "input": json.dumps(doc_payload, ensure_ascii=False),
                "previous": json.dumps(to_dict(previous_assessor), ensure_ascii=False),
                "verifier": json.dumps(to_dict(verifier_out), ensure_ascii=False),
            }
        )

    def get_verifier_response(self, doc_payload: dict, assessor_out):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", verifier_prompt),
                (
                    "human",
                    "Example of a failing verification report:\n{example}",
                ),
                ("human", "INPUT_DOC:\n{input_thread}"),
                ("human", "ASSESSOR_OUTPUT:\n{input}"),
            ]
        )
        chain = prompt | self.verifier_llm
        return chain.invoke(
            {
                "example": json.dumps(verifier_output_example, ensure_ascii=False),
                "input_thread": json.dumps(doc_payload, ensure_ascii=False),
                "input": json.dumps(to_dict(assessor_out), ensure_ascii=False),
            }
        )

    def assessor_verifier_loop(
        self,
        doc_payload: dict,
        max_rounds=3,
        out_path="Loop_multiagent_outputs.txt",
        **_unused,
    ):
        history = []
        best = None

        current_out = self.get_assessor_response(doc_payload)
        coverage_error = assessor_step_coverage(current_out, len(doc_payload["steps"]))
        for attempt in range(2, MAX_INITIAL_ASSESSOR_ATTEMPTS + 1):
            if coverage_error is None:
                break
            print(
                f"[assessor retry {attempt - 1}] Incomplete output: {coverage_error}",
                flush=True,
            )
            current_out = self.get_assessor_response(doc_payload)
            coverage_error = assessor_step_coverage(current_out, len(doc_payload["steps"]))
        if coverage_error is not None:
            current_out, fallback_steps = add_missing_step_fallbacks(current_out, doc_payload)
            coverage_error = assessor_step_coverage(current_out, len(doc_payload["steps"]))
            if fallback_steps and coverage_error is None:
                print(
                    "[assessor fallback] Added conservative judgments for omitted "
                    f"source steps: {', '.join(fallback_steps)}",
                    flush=True,
                )
            else:
                raise ValueError(
                    "Assessor did not judge every source step after "
                    f"{MAX_INITIAL_ASSESSOR_ATTEMPTS} attempts: {coverage_error}"
                )
        current_ver = self.get_verifier_response(doc_payload, current_out)
        current_v = snap_v_score(current_ver)
        best = {"out": current_out, "ver": current_ver, "v": current_v}

        for i in range(max_rounds + 1):
            print(f"[iter {i}] V={current_v:.1f}")
            record = {
                "iter": i,
                "v": current_v,
                "assessor_output": to_dict(current_out),
                "verifier_output": to_dict(current_ver),
                "decision": None,
                "stop_reason": None,
            }

            if current_v >= best["v"]:
                best = {"out": current_out, "ver": current_ver, "v": current_v}

            if current_v == 1.0:
                record["decision"] = "stop"
                record["stop_reason"] = "verified"
                history.append(record)
                break

            if i >= max_rounds:
                record["decision"] = "stop"
                record["stop_reason"] = "max_rounds"
                history.append(record)
                break

            record["decision"] = "revise"
            history.append(record)
            try:
                revised_out = self.get_assessor_response(
                    doc_payload, previous_assessor=current_out, verifier_out=current_ver
                )
            except LengthFinishReasonError:
                # Keep the already valid, fully-covered assessment rather than
                # aborting the entire batch when a model revision exhausts its
                # token budget before emitting structured output.
                print(
                    f"[iter {i + 1}] Assessor revision reached its token limit; "
                    "keeping the prior complete assessment.",
                    flush=True,
                )
                break
            coverage_error = assessor_step_coverage(revised_out, len(doc_payload["steps"]))
            if coverage_error is not None:
                print(f"[iter {i + 1}] Ignoring incomplete assessor revision: {coverage_error}")
                break
            current_out = revised_out
            current_ver = self.get_verifier_response(doc_payload, current_out)
            current_v = snap_v_score(current_ver)

        if current_v >= best["v"]:
            best = {"out": current_out, "ver": current_ver, "v": current_v}

        scored, score_result = attach_ammo_scores(best["out"])

        with open(out_path, "w", encoding="utf-8") as f:
            f.write("=============== ASSESSOR–VERIFIER LOOP ===============\n\n")
            f.write(
                json.dumps(
                    {
                        "doc_id": doc_payload.get("doc_id"),
                        "domain": doc_payload.get("domain"),
                        "max_rounds": max_rounds,
                        "best_v": best["v"],
                        "final_overall_score": score_result["final_overall_score"],
                        "num_records": len(history),
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            f.write("\n\n")

            for rec in history:
                f.write(f"================ ITER {rec['iter']} ================\n")
                f.write(f"V={rec['v']:.1f} DECISION: {rec['decision']}\n")
                if rec["stop_reason"]:
                    f.write(f"STOP_REASON: {rec['stop_reason']}\n")
                f.write("\n---- ASSESSOR OUTPUT ----\n")
                f.write(json.dumps(rec["assessor_output"], indent=2, ensure_ascii=False))
                f.write("\n\n---- VERIFIER OUTPUT ----\n")
                f.write(json.dumps(rec["verifier_output"], indent=2, ensure_ascii=False))
                f.write("\n\n")

            f.write("\n" + "=" * 78 + "\n")
            f.write("FINAL OUTPUTS\n")
            f.write("=" * 78 + "\n\n")
            f.write(f"BEST V={best['v']:.1f}\n")
            f.write(
                f"AMMO SCORES: step={score_result['step_level_score']:.4f} "
                f"doc={score_result['doc_level_score']:.4f} "
                f"overall={score_result['final_overall_score']:.4f}\n\n"
            )
            f.write("FINAL VERIFIER OUTPUT\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(to_dict(best["ver"]), indent=2, ensure_ascii=False))
            f.write("\n\n")
            f.write("FINAL SCORED ASSESSOR OUTPUT\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(scored, indent=2, ensure_ascii=False))
            f.write("\n")

        return scored, best["ver"], history

    def reviewer_refiner_loop(self, doc_payload: dict, **kwargs):
        """Backward-compatible name for the Assessor–Verifier loop."""
        kwargs.pop("pr_thresh", None)
        kwargs.pop("or_thresh", None)
        kwargs.pop("eps", None)
        kwargs.pop("num_candidates", None)
        kwargs.pop("max_stagnant_iters", None)
        max_iters = kwargs.pop("max_iters", None)
        if max_iters is not None:
            kwargs["max_rounds"] = min(3, int(max_iters))
        return self.assessor_verifier_loop(doc_payload, **kwargs)


MultiAgent = DualAgent


def ammo_input_files(input_dir: Path) -> list[Path]:
    """Instruction payloads written by the inventory generator."""
    selected = {
        item.strip()
        for item in os.environ.get("PIPELINE_MANUALS", "").split(",")
        if item.strip()
    }
    return sorted(
        path
        for path in input_dir.glob("*/ammo_input.json")
        if path.is_file()
        and not path.name.startswith(".")
        and (not selected or path.parent.name in selected)
    )


def scored_output_stem(in_path: Path, doc_payload: dict) -> str:
    """Keep the manual folder name so later stages can find the score."""
    if in_path.name == "ammo_input.json":
        stem = in_path.parent.name
    else:
        stem = str(doc_payload.get("manual_id") or doc_payload.get("doc_id") or in_path.stem)
    cleaned = stem.replace("/", "-").replace("\\", "-").strip()
    return cleaned or "document"


def run_folder(input_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    agent = DualAgent()

    json_files = ammo_input_files(input_dir)
    if not json_files:
        raise FileNotFoundError(
            f"No inventory AMMO inputs found in {input_dir}. "
            "Expected */ammo_input.json from the inventory generator."
        )

    for in_path in json_files:
        with open(in_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        doc_payload = normalize_doc_payload(raw, fallback_doc_id=in_path.parent.name)
        stem = scored_output_stem(in_path, doc_payload)

        log_path = output_dir / f"{stem}.txt"
        final_json_path = output_dir / f"{stem}.json"

        final_out, final_ver, history = agent.assessor_verifier_loop(
            doc_payload,
            max_rounds=3,
            out_path=str(log_path),
        )

        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(final_out, f, indent=2, ensure_ascii=False)

        print(f" Done: {in_path.name}")
        print(
            f"   - Normalized payload: doc_id={doc_payload['doc_id']} "
            f"domain={doc_payload['domain']} steps={len(doc_payload['steps'])}"
        )
        print(f"   - Log:   {log_path}")
        print(f"   - Final: {final_json_path}")
        print(f"   - Rounds logged: {len(history)}")


if __name__ == "__main__":
    run_folder(INPUT_DIR, OUTPUT_DIR)
