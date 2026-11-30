"""Extract tactile identification metadata from catalog crop images."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from openai import OpenAI

from src.schemas.instructions import ManualInstructions
from src.schemas.tactile_cove import (
    TactileCoveResult,
    TactileVerificationAnswers,
    TactileVerificationPlan,
)
from src.schemas.tactile_inventory import (
    TactileInventory,
    TactileInventoryItem,
    TactilePartProfile,
)
from src.utils.log import log, log_step
from src.utils.vision import build_image_message

MODEL = "gpt-5-nano"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPT_PATH = PROJECT_ROOT / "prompts" / "tactile_extraction.txt"
COVE_PLAN_PROMPT_PATH = PROJECT_ROOT / "prompts" / "tactile_cove_plan.txt"
COVE_ANSWER_PROMPT_PATH = PROJECT_ROOT / "prompts" / "tactile_cove_answer.txt"
COVE_REVISE_PROMPT_PATH = PROJECT_ROOT / "prompts" / "tactile_cove_revise.txt"
SYSTEM_PROMPT = (
    "You are a tactile-accessibility specialist for assembly manuals. "
    "Return only valid JSON matching the requested schema."
)
COVE_SYSTEM_PROMPT = (
    "You are running Chain of Verification for tactile assembly guidance. "
    "Return only valid JSON matching the requested schema."
)


class TactileExtractor:
    """Build tactile_inventory.json from catalog crops and assembly steps."""

    def __init__(
        self,
        api_key: str,
        model: str = MODEL,
        prompt_path: Path | None = None,
        use_cove: bool = True,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.prompt_path = prompt_path or DEFAULT_PROMPT_PATH
        self.use_cove = use_cove

    def _load_json(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def _load_prompt(self, path: Path | None = None) -> str:
        return (path or self.prompt_path).read_text(encoding="utf-8").strip()

    def _steps_by_item(
        self, instructions: ManualInstructions
    ) -> tuple[dict[str, list[int]], dict[str, list[int]]]:
        part_steps: dict[str, list[int]] = defaultdict(list)
        hardware_steps: dict[str, list[int]] = defaultdict(list)

        for step in instructions.assembly_steps:
            for part_id in step.parts:
                part_steps[part_id].append(step.step_number)
            for hardware_id in step.hardware:
                hardware_steps[hardware_id].append(step.step_number)

        return part_steps, hardware_steps

    def _inventory_context(self, catalog: dict) -> list[dict]:
        items: list[dict] = []
        for part in catalog.get("parts", []):
            items.append(
                {
                    "id": part["id"],
                    "name": part["name"],
                    "item_type": "part",
                }
            )
        for item in catalog.get("hardware", []):
            items.append(
                {
                    "id": item["id"],
                    "name": item["name"],
                    "item_type": "hardware",
                }
            )
        return items

    def _step_context(
        self,
        instructions: ManualInstructions,
        item_id: str,
        item_type: str,
    ) -> list[dict]:
        relevant: list[dict] = []
        for step in instructions.assembly_steps:
            ids = step.parts if item_type == "part" else step.hardware
            if item_id not in ids:
                continue
            relevant.append(
                {
                    "step_number": step.step_number,
                    "title": step.title,
                    "instructions": step.instructions,
                }
            )
        return relevant

    def _context_json(
        self,
        inventory_context: list[dict],
        step_context: list[dict],
    ) -> str:
        return json.dumps(
            {
                "inventory": inventory_context,
                "assembly_steps_for_this_item": step_context,
            },
            indent=2,
        )

    def _extract_profile(
        self,
        catalog_item: dict,
        item_type: str,
        instructions: ManualInstructions,
        inventory_context: list[dict],
        manual_dir: Path,
    ) -> TactilePartProfile | None:
        image_rel = catalog_item.get("image")
        if not image_rel:
            return None

        image_path = manual_dir / image_rel
        if not image_path.exists():
            return None

        step_context = self._step_context(
            instructions,
            catalog_item["id"],
            item_type,
        )
        context_json = self._context_json(inventory_context, step_context)

        log(
            f"    Extracting tactile profile for {catalog_item['id']} "
            f"({catalog_item['name']})..."
        )

        with log_step(f"    Tactile extract {catalog_item['id']}"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"{self._load_prompt()}\n\n"
                                    f"Object ID: {catalog_item['id']}\n"
                                    f"Object name: {catalog_item['name']}\n"
                                    f"Object type: {item_type}\n"
                                    f"Quantity: {catalog_item.get('quantity')}\n"
                                    f"Page: {catalog_item.get('page')}\n\n"
                                    f"Kit inventory and step context:\n{context_json}\n\n"
                                    "Cropped inventory illustration:"
                                ),
                            },
                            build_image_message(image_path),
                        ],
                    },
                ],
                response_format=TactilePartProfile,
            )

        return response.choices[0].message.parsed

    def _cove_plan(
        self,
        catalog_item: dict,
        item_type: str,
        draft: TactilePartProfile,
        inventory_context: list[dict],
        step_context: list[dict],
    ) -> TactileVerificationPlan:
        context_json = self._context_json(inventory_context, step_context)
        draft_json = json.dumps(draft.model_dump(), indent=2)

        with log_step(f"    CoVe plan {catalog_item['id']}"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": COVE_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"{self._load_prompt(COVE_PLAN_PROMPT_PATH)}\n\n"
                            f"Object ID: {catalog_item['id']}\n"
                            f"Object name: {catalog_item['name']}\n"
                            f"Object type: {item_type}\n\n"
                            f"Draft tactile profile:\n{draft_json}\n\n"
                            f"Kit inventory and step context:\n{context_json}"
                        ),
                    },
                ],
                response_format=TactileVerificationPlan,
            )

        plan = response.choices[0].message.parsed
        if plan is None:
            return TactileVerificationPlan(questions=[])
        return plan

    def _cove_answer(
        self,
        catalog_item: dict,
        item_type: str,
        plan: TactileVerificationPlan,
        step_context: list[dict],
        image_path: Path,
    ) -> TactileVerificationAnswers:
        questions_json = json.dumps(
            [q.model_dump() for q in plan.questions],
            indent=2,
        )
        steps_json = json.dumps(step_context, indent=2)

        with log_step(f"    CoVe answer {catalog_item['id']}"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": COVE_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"{self._load_prompt(COVE_ANSWER_PROMPT_PATH)}\n\n"
                                    f"Object ID: {catalog_item['id']}\n"
                                    f"Object name: {catalog_item['name']}\n"
                                    f"Object type: {item_type}\n\n"
                                    f"Verification questions:\n{questions_json}\n\n"
                                    f"Assembly-step context:\n{steps_json}\n\n"
                                    "Cropped inventory illustration:"
                                ),
                            },
                            build_image_message(image_path),
                        ],
                    },
                ],
                response_format=TactileVerificationAnswers,
            )

        answers = response.choices[0].message.parsed
        if answers is None:
            return TactileVerificationAnswers(answers=[])
        return answers

    def _cove_revise(
        self,
        catalog_item: dict,
        item_type: str,
        draft: TactilePartProfile,
        plan: TactileVerificationPlan,
        answers: TactileVerificationAnswers,
        inventory_context: list[dict],
        step_context: list[dict],
        image_path: Path,
    ) -> TactileCoveResult:
        context_json = self._context_json(inventory_context, step_context)
        draft_json = json.dumps(draft.model_dump(), indent=2)
        qa_json = json.dumps(
            {
                "questions": [q.model_dump() for q in plan.questions],
                "answers": [a.model_dump() for a in answers.answers],
            },
            indent=2,
        )

        with log_step(f"    CoVe revise {catalog_item['id']}"):
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": COVE_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"{self._load_prompt(COVE_REVISE_PROMPT_PATH)}\n\n"
                                    f"Object ID: {catalog_item['id']}\n"
                                    f"Object name: {catalog_item['name']}\n"
                                    f"Object type: {item_type}\n\n"
                                    f"Draft tactile profile:\n{draft_json}\n\n"
                                    f"Verification Q&A:\n{qa_json}\n\n"
                                    f"Kit inventory and step context:\n{context_json}\n\n"
                                    "Cropped inventory illustration:"
                                ),
                            },
                            build_image_message(image_path),
                        ],
                    },
                ],
                response_format=TactileCoveResult,
            )

        result = response.choices[0].message.parsed
        if result is None:
            return TactileCoveResult(
                profile=draft,
                questions=plan.questions,
                answers=answers.answers,
                revisions_made=["cove_revise_failed_kept_draft"],
            )

        # Ensure audit trail is present even if the model drops it.
        if not result.questions:
            result.questions = plan.questions
        if not result.answers:
            result.answers = answers.answers
        return result

    def _apply_cove(
        self,
        catalog_item: dict,
        item_type: str,
        draft: TactilePartProfile,
        instructions: ManualInstructions,
        inventory_context: list[dict],
        image_path: Path,
        cove_dir: Path,
    ) -> tuple[TactilePartProfile, dict]:
        step_context = self._step_context(
            instructions,
            catalog_item["id"],
            item_type,
        )

        log(f"    CoVe for {catalog_item['id']} ({catalog_item['name']})...")
        plan = self._cove_plan(
            catalog_item,
            item_type,
            draft,
            inventory_context,
            step_context,
        )
        if not plan.questions:
            audit = {
                "questions": [],
                "answers": [],
                "revisions_made": ["cove_plan_empty_kept_draft"],
            }
            return draft, audit

        answers = self._cove_answer(
            catalog_item,
            item_type,
            plan,
            step_context,
            image_path,
        )
        result = self._cove_revise(
            catalog_item,
            item_type,
            draft,
            plan,
            answers,
            inventory_context,
            step_context,
            image_path,
        )

        audit = {
            "questions": [q.model_dump() for q in result.questions],
            "answers": [a.model_dump() for a in result.answers],
            "revisions_made": result.revisions_made,
        }

        cove_dir.mkdir(parents=True, exist_ok=True)
        safe_id = str(catalog_item["id"]).replace("/", "_")
        audit_path = cove_dir / f"{item_type}_{safe_id}_cove.json"
        audit_path.write_text(
            json.dumps(
                {
                    "object_id": catalog_item["id"],
                    "object_name": catalog_item["name"],
                    "item_type": item_type,
                    "draft_profile": draft.model_dump(),
                    "verified_profile": result.profile.model_dump(),
                    **audit,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        log(f"    CoVe audit saved: {audit_path.name}")

        return result.profile, audit

    def _write_cove_log(self, log_path: Path, entries: list[dict]) -> None:
        """Write the Chain of Verification trail to a log, not the inventory file."""
        lines = ["Chain of Verification", ""]
        for entry in entries:
            lines.append(
                f"=== {entry['item_type']} {entry['id']} — {entry['name']} ==="
            )
            if entry.get("note"):
                lines.append(entry["note"])
            audit = entry.get("audit") or {}
            for question in audit.get("questions") or []:
                lines.append(
                    f"Q {question.get('id')} [{question.get('claim_field')}]: "
                    f"{question.get('question')}"
                )
                if question.get("claim_excerpt"):
                    lines.append(f"  claim: {question.get('claim_excerpt')}")
            for answer in audit.get("answers") or []:
                lines.append(
                    f"A {answer.get('question_id')} supported={answer.get('supported')}: "
                    f"{answer.get('answer')}"
                )
                if answer.get("evidence"):
                    lines.append(f"  evidence: {answer.get('evidence')}")
            revisions = audit.get("revisions_made") or []
            if revisions:
                lines.append("revisions:")
                lines.extend(f"  - {revision}" for revision in revisions)
            lines.append("")
        log_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        log(f"  Wrote CoVe log: {log_path}")

    def _build_item(
        self,
        catalog_item: dict,
        item_type: str,
        used_in_steps: list[int],
        instructions: ManualInstructions,
        inventory_context: list[dict],
        manual_dir: Path,
        cove_dir: Path,
    ) -> tuple[TactileInventoryItem, dict | None]:
        base = {
            "id": catalog_item["id"],
            "name": catalog_item["name"],
            "item_type": item_type,
            "quantity": catalog_item.get("quantity"),
            "page": catalog_item.get("page"),
            "image": catalog_item.get("image"),
            "used_in_steps": used_in_steps,
        }

        if not catalog_item.get("image"):
            return TactileInventoryItem(
                **base,
                extraction_error="missing_catalog_image",
            ), None

        image_path = manual_dir / catalog_item["image"]
        if not image_path.exists():
            return TactileInventoryItem(
                **base,
                extraction_error="catalog_image_not_found",
            ), None

        try:
            profile = self._extract_profile(
                catalog_item,
                item_type,
                instructions,
                inventory_context,
                manual_dir,
            )
        except Exception as exc:
            return TactileInventoryItem(
                **base,
                extraction_error=str(exc),
            ), None

        if profile is None:
            return TactileInventoryItem(
                **base,
                extraction_error="tactile_extraction_failed",
            ), None

        cove_audit = None
        note = None
        if self.use_cove:
            try:
                profile, cove_audit = self._apply_cove(
                    catalog_item,
                    item_type,
                    profile,
                    instructions,
                    inventory_context,
                    image_path,
                    cove_dir,
                )
            except Exception as exc:
                cove_audit = {
                    "questions": [],
                    "answers": [],
                    "revisions_made": [f"cove_failed_kept_draft: {exc}"],
                }
                note = f"CoVe failed; draft profile kept ({exc})"
                log(f"    CoVe failed for {catalog_item['id']}; keeping draft ({exc})")

        log_entry = None
        if cove_audit is not None:
            log_entry = {
                "id": catalog_item["id"],
                "name": catalog_item["name"],
                "item_type": item_type,
                "audit": cove_audit,
                "note": note,
            }
        return TactileInventoryItem(**base, profile=profile), log_entry

    def extract_for_manual(self, manual_dir: Path) -> dict:
        manual_dir = Path(manual_dir)
        catalog_path = manual_dir / "catalog.json"
        instructions_path = manual_dir / "instructions.json"

        if not catalog_path.exists():
            raise FileNotFoundError(f"catalog.json not found: {catalog_path}")
        if not instructions_path.exists():
            raise FileNotFoundError(f"instructions.json not found: {instructions_path}")

        catalog = self._load_json(catalog_path)
        instructions = ManualInstructions.model_validate(
            self._load_json(instructions_path)
        )
        part_steps, hardware_steps = self._steps_by_item(instructions)
        inventory_context = self._inventory_context(catalog)
        cove_dir = manual_dir / "tactile_cove"

        log(
            f"  Tactile extract: {len(catalog.get('parts', []))} parts, "
            f"{len(catalog.get('hardware', []))} hardware"
        )
        if self.use_cove:
            log("  Chain of Verification: enabled")
        else:
            log("  Chain of Verification: disabled")

        tactile_parts = []
        tactile_hardware = []
        cove_log_entries = []
        for item_type, catalog_items, step_map, collected in (
            ("part", catalog.get("parts", []), part_steps, tactile_parts),
            ("hardware", catalog.get("hardware", []), hardware_steps, tactile_hardware),
        ):
            for item in catalog_items:
                built, log_entry = self._build_item(
                    item,
                    item_type,
                    step_map.get(item["id"], []),
                    instructions,
                    inventory_context,
                    manual_dir,
                    cove_dir,
                )
                collected.append(built)
                if log_entry is not None:
                    cove_log_entries.append(log_entry)

        pipeline = "gpt_tactile_extraction"
        if self.use_cove:
            pipeline += "+cove"

        tactile_inventory = TactileInventory(
            manual_id=instructions.manual_id,
            source_file=instructions.source_file,
            product_name=instructions.product_name,
            model=self.model,
            pipeline=pipeline,
            cove_enabled=self.use_cove,
            parts=tactile_parts,
            hardware=tactile_hardware,
        )

        output_path = manual_dir / "tactile_inventory.json"
        output_path.write_text(
            json.dumps(tactile_inventory.model_dump(), indent=2),
            encoding="utf-8",
        )
        log(f"  Wrote tactile inventory: {output_path}")
        if cove_log_entries:
            self._write_cove_log(manual_dir / "tactile_cove.log", cove_log_entries)

        extracted = sum(
            1
            for item in tactile_parts + tactile_hardware
            if item.profile is not None
        )
        return {
            "manual_id": instructions.manual_id,
            "tactile_inventory": str(output_path),
            "items_extracted": extracted,
            "items_total": len(tactile_parts) + len(tactile_hardware),
            "cove_enabled": self.use_cove,
        }
