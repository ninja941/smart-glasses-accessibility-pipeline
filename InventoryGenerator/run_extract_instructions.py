import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.agents.instruction_extractor import ImageMode, InstructionExtractor
from src.utils.log import log

PROJECT_ROOT = Path(__file__).resolve().parent
AMMO_ROOT = PROJECT_ROOT.parent
OUTPUT_DIR = AMMO_ROOT / "Datasets" / "Outputs" / "InventoryGenOutput"
ROOT_ENV = AMMO_ROOT / ".env"


def write_ammo_dataset_json(instructions_path: Path) -> Path:
    """Write the instruction payload AMMO scores, beside instructions.json."""
    data = json.loads(instructions_path.read_text(encoding="utf-8"))
    manual_id = instructions_path.parent.name
    doc_id = str(data.get("doc_id") or manual_id)
    domain = str(data.get("domain") or "unknown").strip() or "unknown"
    steps = data.get("steps") or []
    if not isinstance(steps, list) or not all(isinstance(step, str) for step in steps):
        raise ValueError(
            f"{instructions_path} steps must be a list of strings for AMMO."
        )
    payload = {
        "doc_id": doc_id,
        "manual_id": manual_id,
        "domain": domain,
        "steps": steps,
    }
    out_path = instructions_path.parent / "ammo_input.json"
    out_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return out_path


def selected_manual_ids() -> set[str]:
    return {
        item.strip()
        for item in os.environ.get("PIPELINE_MANUALS", "").split(",")
        if item.strip()
    }


def find_manifests(output_dir: Path) -> list[Path]:
    selected = selected_manual_ids()
    return sorted(
        path
        for path in output_dir.glob("*/manifest.json")
        if not selected or path.parent.name in selected
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Merge manifest.json into AMMO-compatible instructions.json for each manual."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--with-images",
        action="store_true",
        help="Attach all page images (slower, legacy behavior).",
    )
    group.add_argument(
        "--no-images",
        action="store_true",
        help="Never attach page images (fastest).",
    )
    parser.add_argument(
        "--manual",
        type=str,
        default=None,
        help="Process only this manual ID (subdirectory name under output/).",
    )
    return parser.parse_args()


def resolve_image_mode(args: argparse.Namespace) -> ImageMode:
    if args.with_images:
        return "all"
    if args.no_images:
        return "none"
    return "auto"


def main() -> None:
    sys.stdout.reconfigure(line_buffering=True)
    load_dotenv(ROOT_ENV, override=True)
    args = parse_args()
    image_mode = resolve_image_mode(args)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not set.")
        print(f"Add it to {ROOT_ENV}:")
        print("OPENAI_API_KEY=your-key-here")
        sys.exit(1)

    if not OUTPUT_DIR.exists():
        print(f"Error: Output directory not found: {OUTPUT_DIR}")
        print("Run `python run_pipeline.py` first to parse PDFs.")
        sys.exit(1)

    manifests = find_manifests(OUTPUT_DIR)
    if args.manual:
        manifests = [path for path in manifests if path.parent.name == args.manual]
    if not manifests:
        print(f"No manifest.json files found in {OUTPUT_DIR}")
        sys.exit(1)

    log("=== Instruction extraction ===")
    log(f"Found {len(manifests)} manifest(s) in {OUTPUT_DIR}")
    log(f"Image mode: {image_mode}")

    extractor = InstructionExtractor(api_key=api_key, image_mode=image_mode)
    results = []

    for index, manifest_path in enumerate(manifests, start=1):
        manual_id = manifest_path.parent.name
        log(f"[{index}/{len(manifests)}] Extracting instructions for {manual_id}...")

        try:
            output_path = extractor.extract_and_save(manifest_path)
            ammo_path = write_ammo_dataset_json(output_path)
            results.append(output_path)
            log(f"  Saved: {output_path}")
            log(f"  AMMO JSON: {ammo_path}")
        except Exception as exc:
            log(f"  Failed: {exc}")

    if not results:
        log("Instruction extraction produced no instructions.json files.")
        sys.exit(1)

    log("=== Extraction complete ===")
    for path in results:
        log(f"  {path}")


if __name__ == "__main__":
    main()
