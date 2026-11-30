"""Up to three Transformer/Verifier rounds; final JSON and intermediate TXT."""
import copy
import base64
from functools import lru_cache
from time import perf_counter
import json
import mimetypes
import os
import re
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from Transformer.prompts import transformer_prompt, transformer_json_schema
from Verifier.prompts import verifier_prompt, verifier_json_schema

MODEL = "gpt-5-nano"
MAX_ROUNDS = 3
MAX_COMPLETION_TOKENS = 24_000
MAX_INITIAL_GENERATION_ATTEMPTS = 2
MAX_VERIFIER_ATTEMPTS = 2
REPO_ROOT = Path(__file__).resolve().parent.parent


def load_root_env() -> None:
    env_path = REPO_ROOT / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key:
            os.environ[key] = value.strip().strip('"').strip("'")


load_root_env()
DATASET_INPUTS = REPO_ROOT / "Datasets" / "Inputs"
INVENTORY_OUTPUT = REPO_ROOT / "Datasets" / "Outputs" / "InventoryGenOutput"
AMMO_OUTPUT = REPO_ROOT / "Datasets" / "Outputs" / "AMMOOutputs"
OUTPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "LLMOutput"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MANUAL_EXTENSIONS = IMAGE_EXTENSIONS | {".pdf"}


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def strip_cove(value: Any) -> Any:
    """Remove CoVe/extraction metadata recursively; retain profile uncertainties."""
    if isinstance(value, dict):
        return {
            key: strip_cove(item)
            for key, item in value.items()
            if not str(key).lower().startswith("cove")
            and str(key).lower() != "extraction_error"
        }
    if isinstance(value, list):
        return [strip_cove(item) for item in value]
    return value


def normalize_step_number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str):
        match = re.fullmatch(r"(?:step[\s_-]*)?(\d+)", value.strip(), re.IGNORECASE)
        if match and int(match.group(1)) > 0:
            return int(match.group(1))
    return None


def get_ammo_steps(ammo_output: dict) -> list[dict]:
    """Read response[].solution.step_judgments, including numbered dictionaries.

    Preserve source numbers and include ONLY step-level judgments. Also accept
    direct step_judgments and list-valued judgments from older AMMO exports.
    """
    containers = []
    if "step_judgments" in ammo_output:
        containers.append(ammo_output["step_judgments"])
    elif isinstance(ammo_output.get("solution"), dict):
        containers.append(ammo_output["solution"].get("step_judgments"))
    else:
        responses = ammo_output.get("response", [])
        if isinstance(responses, dict):
            responses = [responses]
        for response in responses:
            if isinstance(response, dict):
                solution = response.get("solution", response)
                if isinstance(solution, dict) and "step_judgments" in solution:
                    containers.append(solution["step_judgments"])

    steps = []
    seen = set()
    for container in containers:
        if isinstance(container, dict):
            entries = (
                (source_key, judgment)
                for source_key, judgment in container.items()
                if normalize_step_number(source_key) is not None
            )
        elif isinstance(container, list):
            entries = enumerate(container, start=1)
        else:
            raise ValueError("step_judgments must be a numbered object or a list.")
        for source_key, judgment in entries:
            if not isinstance(judgment, dict) or "step_text" not in judgment:
                raise ValueError(f"Invalid AMMO judgment at {source_key!r}: expected step_text.")
            if isinstance(container, dict):
                number = normalize_step_number(source_key)
            else:
                number = None
                for key in ("step_number", "step_id", "instruction_number", "id"):
                    number = normalize_step_number(judgment.get(key))
                    if number is not None:
                        break
                if number is None:
                    number = source_key
            if number is None or number in seen:
                raise ValueError(f"Invalid or duplicate source step number: {source_key!r}")
            seen.add(number)
            steps.append({"step_number": number, "judgment": strip_cove(judgment)})
    if not steps:
        raise ValueError(
            "No AMMO steps found. Expected response[].solution.step_judgments; "
            f"top-level keys: {list(ammo_output)}"
        )
    return sorted(steps, key=lambda step: step["step_number"])


def list_source_manuals(inputs: Path) -> list[Path]:
    if not inputs.is_dir():
        raise FileNotFoundError(f"Dataset inputs not found: {inputs}")
    selected = {
        item.strip()
        for item in os.environ.get("PIPELINE_MANUALS", "").split(",")
        if item.strip()
    }
    manuals = sorted(
        path for path in inputs.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in MANUAL_EXTENSIONS
        and (not selected or path.stem in selected)
    )
    if not manuals:
        raise FileNotFoundError(f"No manuals found in {inputs}")
    return manuals


def find_ammo_json(manual: Path, bundle: Path) -> Path:
    """Scored AMMO judgments produced from this manual's inventory output."""
    scored = AMMO_OUTPUT / f"{manual.stem}.json"
    if scored.is_file():
        return scored
    raise FileNotFoundError(
        f"No AMMO score for {manual.name}: {scored}. "
        f"Inventory bundle: {bundle}. Run AMMO on the inventory generator output first."
    )


def find_task_files(manual: Path) -> tuple[Path, Path, Path, Path]:
    """Pair a manual from Datasets/Inputs with inventory output and AMMO JSON."""
    if not manual.is_file():
        raise FileNotFoundError(f"Manual not found: {manual}")
    bundle = INVENTORY_OUTPUT / manual.stem
    inventory_path = bundle / "tactile_inventory.json"
    if not inventory_path.is_file():
        raise FileNotFoundError(
            f"Missing inventory for {manual.name}: {inventory_path}. "
            "Run the inventory generator on Datasets/Inputs first."
        )
    catalog_dir = bundle / "catalog"
    if not catalog_dir.is_dir():
        raise FileNotFoundError(f"Missing catalogue: {catalog_dir}")
    return find_ammo_json(manual, bundle), manual, inventory_path, catalog_dir


@lru_cache(maxsize=256)
def file_to_data_url(path: Path) -> str:
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def build_manual_content(path: Path) -> dict:
    if path.suffix.lower() in IMAGE_EXTENSIONS:
        return {"type": "image_url", "image_url": {"url": file_to_data_url(path), "detail": "high"}}
    if path.suffix.lower() == ".pdf":
        return {"type": "file", "file": {"filename": path.name, "file_data": file_to_data_url(path)}}
    raise ValueError(f"Unsupported attachment: {path}")


def get_items_for_step(inventory: dict, step_number: int) -> list[dict]:
    relevant = []
    for group in ("parts", "hardware"):
        for item in inventory.get(group, []):
            used = item.get("used_in_steps", [])
            if not isinstance(used, list):
                used = [used]
            if any(normalize_step_number(value) == step_number for value in used):
                relevant.append(strip_cove(item))
    return relevant


def resolve_catalog_image(item: dict, catalog_dir: Path) -> Path:
    image = item.get("image")
    if not image:
        raise ValueError(f"No crop path for catalogue item {item.get('id')}")
    relative = Path(image)
    candidates = [catalog_dir.parent / relative]
    group = "parts" if item.get("item_type") == "part" else "hardware"
    candidates += [catalog_dir / group / relative.name]
    candidates += [catalog_dir / folder / relative.name for folder in ("parts", "hardware")]
    for candidate in candidates:
        if candidate.is_file() and candidate.suffix.lower() in IMAGE_EXTENSIONS:
            return candidate
    raise FileNotFoundError(f"Missing crop for item {item.get('id')}: {image}")


def merge_duplicate_items(inventory: dict) -> dict:
    """Keep one record per ID. Prefer the entry that has a crop image."""
    chosen: dict[str, dict] = {}
    for group in ("parts", "hardware"):
        for item in inventory.get(group, []):
            item_id = str(item.get("id"))
            current = chosen.get(item_id)
            if current is None:
                chosen[item_id] = item
                continue
            if bool(item.get("image")) and not current.get("image"):
                preferred, extra = item, current
            else:
                preferred, extra = current, item
                if item.get("image") and current.get("image") and item != current:
                    raise ValueError(f"Conflicting catalogue entries for ID {item_id}")
            used = list(preferred.get("used_in_steps") or [])
            for value in extra.get("used_in_steps") or []:
                if value not in used:
                    used.append(value)
            merged = dict(preferred)
            merged["used_in_steps"] = used
            chosen[item_id] = merged
    return {"parts": list(chosen.values()), "hardware": []}


def build_task_evidence(steps: list[dict], inventory: dict, catalog_dir: Path,
                        manual_content: dict) -> list[dict]:
    """Build model evidence for manuals and component-free recipes.

    Assembly manuals require each step to map to one or more catalogued items.
    Recipes legitimately have no parts or hardware, so they proceed with the
    source recipe and AMMO step judgments alone.
    """
    inventory = merge_duplicate_items(inventory)
    has_catalogue_items = bool(inventory["parts"] or inventory["hardware"])
    mapping = {}
    unique_items = {}
    for step in steps:
        number = step["step_number"]
        items = get_items_for_step(inventory, number)
        if has_catalogue_items and not items:
            raise ValueError(f"No catalogue items mapped to source step {number}; check used_in_steps.")
        mapping[str(number)] = [item["id"] for item in items]
        for item in items:
            item_id = item["id"]
            if item_id in unique_items and unique_items[item_id] != item:
                raise ValueError(f"Conflicting catalogue entries for ID {item_id}")
            unique_items[item_id] = item
    payload = {
        "ammo_output": {"response": [{"solution": {
            "step_judgments": {
                str(step["step_number"]): step["judgment"] for step in steps
            }
        }}]},
        "step_to_catalogue_items": mapping,
        "relevant_tactile_inventory": list(unique_items.values()),
        "catalogue_evidence_available": has_catalogue_items,
    }
    evidence_note = (
        "No tactile inventory or catalogue crops were supplied. This is expected "
        "for a recipe or other text-only procedure; use the original source and "
        "step-level AMMO judgments without requiring component mappings."
        if not has_catalogue_items
        else "Use step_to_catalogue_items to select the relevant tactile evidence "
        "for each step. Each profile and crop is supplied once and may be "
        "referenced by multiple steps."
    )
    content = [
        {"type": "text", "text": (
            "Process ALL supplied source steps in their original order. "
            + evidence_note
            + " Preserve source step numbers and "
            "profile uncertainties; do not invent unsupported physical details.\n"
            + json.dumps(strip_cove(payload), indent=2, ensure_ascii=False)
        )},
        {"type": "text", "text": "ORIGINAL_MANUAL:"},
        manual_content,
    ]
    for item in unique_items.values():
        path = resolve_catalog_image(item, catalog_dir)
        content.append({"type": "text", "text": (
            f"CATALOGUE CROP: {item['id']} — {item['name']}\n"
            f"File: {item['image']}\nThe following image belongs to this item."
        )})
        content.append(build_manual_content(path))
    return content


REVISION_SCHEMA = {
    "title": "TargetedInstructionRevision", "type": "object",
    "properties": {"patches": {"type": "array", "items": {
        "type": "object", "properties": {
            "source_step_id": {"type": "string"},
            "old_text": {"type": "string"},
            "new_text": {"type": "string"}
        },
        "required": ["source_step_id", "old_text", "new_text"],
        "additionalProperties": False
    }}},
    "required": ["patches"], "additionalProperties": False
}


def flagged_ids(report: dict) -> set[str]:
    return {str(record["source_step_id"]) for record in report["records"]
            if record.get("issues") or record.get("step_pass") is not True}


def apply_patches(previous: dict, revision: dict, allowed: set[str]) -> dict:
    """Exact replacements preserve all content outside selected spans."""
    if not isinstance(revision, dict) or not isinstance(revision.get("patches"), list):
        # A few model responses ignore revision mode and return the normal
        # records object.  Preserve unflagged steps and use only final text
        # from the flagged records, then let the normal verifier assess it.
        # This is safer than losing the whole task solely because the response
        # used the wrong top-level envelope.
        returned_records = revision.get("records") if isinstance(revision, dict) else None
        if isinstance(returned_records, list):
            output = copy.deepcopy(previous)
            records = {str(record["source_step_id"]): record for record in output["records"]}
            applied = 0
            for record in returned_records:
                if not isinstance(record, dict):
                    continue
                step_id = str(record.get("source_step_id", ""))
                new_text = record.get("final_instruction")
                if step_id not in allowed or step_id not in records or not isinstance(new_text, str):
                    continue
                if new_text != records[step_id]["final_instruction"]:
                    records[step_id]["final_instruction"] = new_text
                    applied += 1
            if applied:
                print(
                    "  Revision returned records instead of patches; applied "
                    f"full-record fallback to {applied} flagged step(s)",
                    flush=True,
                )
                return output
        keys = sorted(revision) if isinstance(revision, dict) else []
        raise ValueError(
            "Revision response must contain a list-valued 'patches' field; "
            f"received keys: {keys or type(revision).__name__}."
        )
    output = copy.deepcopy(previous)
    records = {str(record["source_step_id"]): record for record in output["records"]}
    for index, patch in enumerate(revision["patches"], start=1):
        if not isinstance(patch, dict):
            print(f"  Skipped revision patch {index}: patch is not an object", flush=True)
            continue
        step_id = str(patch.get("source_step_id", ""))
        if step_id not in allowed or step_id not in records:
            print(f"  Skipped revision patch {index}: unflagged or unknown step {step_id!r}", flush=True)
            continue
        old = patch.get("old_text")
        new = patch.get("new_text")
        text = records[step_id]["final_instruction"]
        if not isinstance(old, str) or not isinstance(new, str) or not old or text.count(old) != 1:
            print(
                f"  Skipped revision patch {index} for step {step_id}: "
                "old_text did not match one unique instruction span",
                flush=True,
            )
            continue
        records[step_id]["final_instruction"] = text.replace(old, new, 1)
        print(f"  Patched step {step_id}: {len(old)} -> {len(new)} characters", flush=True)
    return output


def transformed_record_coverage(output: object, expected_ids: list[str]) -> str | None:
    """Return a readable coverage error, or None for an exactly aligned output."""
    if not isinstance(output, dict) or not isinstance(output.get("records"), list):
        return "response does not contain a records list"
    found_ids = [str(record.get("source_step_id", "")) for record in output["records"]
                 if isinstance(record, dict)]
    expected = set(expected_ids)
    found = set(found_ids)
    missing = [step_id for step_id in expected_ids if step_id not in found]
    unexpected = [step_id for step_id in found_ids if step_id not in expected]
    duplicates = sorted({step_id for step_id in found_ids if found_ids.count(step_id) > 1})
    if len(found_ids) != len(output["records"]):
        return "one or more records are not objects"
    if not missing and not unexpected and not duplicates and len(found_ids) == len(expected_ids):
        return None
    details = []
    if missing:
        details.append(f"missing steps: {', '.join(missing)}")
    if unexpected:
        details.append(f"unexpected steps: {', '.join(unexpected)}")
    if duplicates:
        details.append(f"duplicate steps: {', '.join(duplicates)}")
    if len(found_ids) != len(expected_ids):
        details.append(f"record count: {len(found_ids)} instead of {len(expected_ids)}")
    return "; ".join(details)


def verifier_record_coverage(output: object, expected_ids: list[str]) -> str | None:
    """Return a validation error unless a verifier report covers every record."""
    if not isinstance(output, dict) or not isinstance(output.get("records"), list):
        return "response does not contain a records list"
    records = output["records"]
    if not all(isinstance(record, dict) for record in records):
        return "one or more verifier records are not objects"
    found_ids = [str(record.get("source_step_id", "")) for record in records]
    expected = set(expected_ids)
    found = set(found_ids)
    missing = [step_id for step_id in expected_ids if step_id not in found]
    unexpected = [step_id for step_id in found_ids if step_id not in expected]
    duplicates = sorted({step_id for step_id in found_ids if found_ids.count(step_id) > 1})
    if not missing and not unexpected and not duplicates and len(found_ids) == len(expected_ids):
        return None
    details = []
    if missing:
        details.append(f"missing steps: {', '.join(missing)}")
    if unexpected:
        details.append(f"unexpected steps: {', '.join(unexpected)}")
    if duplicates:
        details.append(f"duplicate steps: {', '.join(duplicates)}")
    if len(found_ids) != len(expected_ids):
        details.append(f"record count: {len(found_ids)} instead of {len(expected_ids)}")
    return "; ".join(details)


class TransformerAgent:
    def __init__(self, model: str = MODEL):
        self.llm = ChatOpenAI(
            model=model, max_completion_tokens=MAX_COMPLETION_TOKENS
        ).with_structured_output(
            transformer_json_schema, method="json_schema"
        )

    def run(self, evidence: list[dict], expected_ids: list[str]) -> dict:
        coverage_requirement = (
            "\nREQUIRED COVERAGE: Return exactly one record for every source step ID "
            f"in this ordered list: {', '.join(expected_ids)}. Do not stop early, "
            "omit informational notes, or merge any source steps."
        )
        return self.llm.invoke([
            SystemMessage(content=transformer_prompt + coverage_requirement),
            HumanMessage(content=evidence),
        ])


    def revise(self, evidence: list[dict], previous: dict, report: dict) -> dict:
        allowed = flagged_ids(report)
        prompt = transformer_prompt + """
REVISION MODE: Return only exact text replacement patches using the supplied
revision schema, not full records. Change only spans implicated by the latest
Verifier issues. For every flagged issue, read its evidence and
recommended_revision and implement the requested correction when supported
by the original evidence. Use the latest feedback rather than earlier feedback.
Preserve every unflagged sentence and record verbatim.
old_text must be a unique, nonempty exact substring of the current
final_instruction. new_text replaces only that span. For missing guidance,
replace a short adjacent sentence with itself plus the required addition.
Do not rewrite the entire instruction to fix a local issue. Do not change
source identifiers, original instructions or AMMO metadata. If metadata is
inaccurate, revise the instruction only when source evidence supports it;
otherwise leave the limitation unresolved. Do not invent facts to obtain pass.

IMPORTANT OUTPUT OVERRIDE: For this revision call, do NOT return the normal
AMMO_TRANSFORMER records object. Return exactly one JSON object matching this
shape: {"patches": [{"source_step_id": "...", "old_text": "...",
"new_text": "..."}]}. The only top-level key must be "patches". Return an
empty patches array only if no supported correction is possible.
"""
        payload = {"previous_transformer_output": previous,
                   "latest_verifier_feedback": report,
                   "allowed_source_step_ids": sorted(allowed)}
        llm = ChatOpenAI(
            model=MODEL, max_completion_tokens=MAX_COMPLETION_TOKENS
        ).with_structured_output(
            REVISION_SCHEMA, method="json_schema")
        revision = llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content=evidence + [{"type": "text", "text":
                json.dumps(strip_cove(payload), ensure_ascii=False)}])
        ])
        return apply_patches(previous, revision, allowed)


class VerifierAgent:
    def __init__(self, model: str = MODEL):
        self.llm = ChatOpenAI(
            model=model, max_completion_tokens=MAX_COMPLETION_TOKENS
        ).with_structured_output(
            verifier_json_schema, method="json_schema"
        )

    def run(self, evidence: list[dict], transformer_output: dict) -> dict:
        expected_ids = [str(record["source_step_id"])
                        for record in transformer_output.get("records", [])]
        content = evidence + [{"type": "text", "text": (
            "TRANSFORMER_OUTPUT:\n"
            + json.dumps(strip_cove(transformer_output), indent=2, ensure_ascii=False)
        )}]
        coverage_requirement = (
            "\nREQUIRED COVERAGE: Return exactly one object in records for every "
            f"transformed source_step_id in this ordered list: {', '.join(expected_ids)}."
        )
        coverage_error = None
        for attempt in range(1, MAX_VERIFIER_ATTEMPTS + 1):
            result = self.llm.invoke([
                SystemMessage(content=verifier_prompt + coverage_requirement),
                HumanMessage(content=content),
            ])
            coverage_error = verifier_record_coverage(result, expected_ids)
            if coverage_error is None:
                return result
            print(
                f"Verifier response invalid on attempt {attempt}: {coverage_error}",
                flush=True,
            )
        raise ValueError(
            "Verifier did not return one valid report per transformed step after "
            f"{MAX_VERIFIER_ATTEMPTS} attempts: {coverage_error}"
        )


def run_task(manual: Path, transformer: TransformerAgent,
             verifier: VerifierAgent) -> tuple[Path, Path]:
    started = perf_counter()
    ammo_path, manual_path, inventory_path, catalog_dir = find_task_files(manual)
    steps = get_ammo_steps(load_json(ammo_path))
    inventory = load_json(inventory_path)
    # Validate and encode all required evidence before making model calls.
    evidence = build_task_evidence(
        steps, inventory, catalog_dir, build_manual_content(manual_path)
    )
    transformer_path = OUTPUT_DIR / f"{manual.stem}_transformer.json"
    verifier_path = OUTPUT_DIR / f"{manual.stem}_intermediate.txt"
    verifier_path.parent.mkdir(parents=True, exist_ok=True)
    verifier_path.write_text("", encoding="utf-8")

    def write_trace(label, stage, output):
        with verifier_path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n{label} — {stage}\n")
            handle.write(json.dumps(output, indent=2, ensure_ascii=False))
            handle.write("\n")
    print(f"Task: {manual.stem}; source steps: {len(steps)}; maximum {MAX_ROUNDS} total rounds", flush=True)
    for step in steps:
        ids = [item["id"] for item in get_items_for_step(inventory, step["step_number"])]
        print(f"Step {step['step_number']}: {', '.join(ids)}", flush=True)

    transformed = None
    verified = None
    expected_ids = [str(step["step_number"]) for step in steps]
    for pass_index in range(MAX_ROUNDS):
        label = "Initial pass" if pass_index == 0 else f"Revision {pass_index}/{MAX_ROUNDS - 1}"
        print(f"\n{label}: Transformer started", flush=True)
        began = perf_counter()
        if pass_index == 0:
            coverage_error = None
            for attempt in range(1, MAX_INITIAL_GENERATION_ATTEMPTS + 1):
                transformed = transformer.run(evidence, expected_ids)
                coverage_error = transformed_record_coverage(transformed, expected_ids)
                if coverage_error is None:
                    break
                print(
                    f"Initial pass: incomplete transformer output on attempt {attempt}: "
                    f"{coverage_error}",
                    flush=True,
                )
            if coverage_error is not None:
                raise ValueError(
                    "Transformer did not return one aligned record per source step after "
                    f"{MAX_INITIAL_GENERATION_ATTEMPTS} attempts: {coverage_error}"
                )
        else:
            print(f"Flagged steps: {', '.join(sorted(flagged_ids(verified)))}", flush=True)
            transformed = transformer.revise(evidence, transformed, verified)
        # Final output path contains only the latest Transformer JSON, no history.
        write_trace(label, "TRANSFORMER", transformed)
        print(f"{label}: Transformer finished in {perf_counter() - began:.1f}s", flush=True)
        began = perf_counter()
        print(f"{label}: Verifier started", flush=True)
        verified = verifier.run(evidence, transformed)
        write_trace(label, "VERIFIER", verified)
        print(f"{label}: Verifier finished in {perf_counter() - began:.1f}s; "
              f"accepted={verified.get('accepted')}", flush=True)
        print(f"Summary: {verified.get('summary', '')}", flush=True)
        for record in verified.get("records", []):
            if not isinstance(record, dict):
                print("  Ignored malformed verifier record", flush=True)
                continue
            for issue in record.get("issues", []):
                print(f"  Step {record['source_step_id']}: {issue.get('severity')} — "
                      f"{issue.get('issue')}; revise: {issue.get('recommended_revision')}", flush=True)
        if verified.get("accepted") is True:
            print("PASS: stopping early.", flush=True)
            break
    else:
        print("STOP: three total rounds completed; latest result has NOT passed.", flush=True)
    save_json(transformer_path, transformed)
    print(f"Final Transformer JSON: {transformer_path}", flush=True)
    print(f"Intermediate Transformer/Verifier TXT: {verifier_path}", flush=True)
    print(f"Total task time: {perf_counter() - started:.1f}s", flush=True)
    return transformer_path, verifier_path


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY in the project root .env file.")
    transformer = TransformerAgent()
    verifier = VerifierAgent()
    failures = []
    for manual in list_source_manuals(DATASET_INPUTS):
        try:
            run_task(manual, transformer, verifier)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Failed {manual.name}: {exc}", flush=True)
            failures.append(f"{manual.name}: {exc}")
    if failures:
        raise FileNotFoundError(
            "Instruction transformation failed for "
            + str(len(failures))
            + " manual(s):\n"
            + "\n".join(failures)
        )


if __name__ == "__main__":
    main()
