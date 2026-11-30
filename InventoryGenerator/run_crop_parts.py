import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.agents.catalog_builder import CatalogBuilder, MAX_VERIFY_PASSES
from src.utils.log import log

PROJECT_ROOT = Path(__file__).resolve().parent
AMMO_ROOT = PROJECT_ROOT.parent
OUTPUT_DIR = AMMO_ROOT / "Datasets" / "Outputs" / "InventoryGenOutput"
ROOT_ENV = AMMO_ROOT / ".env"


def find_manual_dirs(output_dir: Path) -> list[Path]:
    selected = {
        item.strip()
        for item in os.environ.get("PIPELINE_MANUALS", "").split(",")
        if item.strip()
    }
    return sorted(
        path.parent
        for path in output_dir.glob("*/instructions.json")
        if not selected or path.parent.name in selected
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build part/hardware catalogs with optional crop verification."
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip crop verification and correction loop.",
    )
    parser.add_argument(
        "--max-verify-passes",
        type=int,
        default=MAX_VERIFY_PASSES,
        help=f"Maximum verification passes per page (default: {MAX_VERIFY_PASSES}).",
    )
    parser.add_argument(
        "--manual",
        type=str,
        default=None,
        help="Process only this manual ID (subdirectory name under output/).",
    )
    return parser.parse_args()


def main() -> None:
    sys.stdout.reconfigure(line_buffering=True)
    load_dotenv(ROOT_ENV, override=True)
    args = parse_args()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not set.")
        print(f"Add it to {ROOT_ENV}:")
        print("OPENAI_API_KEY=your-key-here")
        sys.exit(1)

    if not OUTPUT_DIR.exists():
        print(f"Error: Output directory not found: {OUTPUT_DIR}")
        print("Run `python run_pipeline.py` and `python run_extract_instructions.py` first.")
        sys.exit(1)

    manual_dirs = find_manual_dirs(OUTPUT_DIR)
    if args.manual:
        manual_dirs = [path for path in manual_dirs if path.name == args.manual]
    if not manual_dirs:
        if args.manual:
            print(f"No instructions.json found for manual: {args.manual}")
        else:
            print(f"No instructions.json files found in {OUTPUT_DIR}")
        sys.exit(1)

    max_verify_passes = max(1, args.max_verify_passes)

    log("=== Catalog builder ===")
    log(f"Found {len(manual_dirs)} manual(s) in {OUTPUT_DIR}")
    if args.no_verify:
        log("Crop verification: disabled")
    else:
        log(f"Crop verification: up to {max_verify_passes} pass(es)")

    builder = CatalogBuilder(
        api_key=api_key,
        verify_crops=not args.no_verify,
        max_verify_passes=max_verify_passes,
    )
    results = []

    for index, manual_dir in enumerate(manual_dirs, start=1):
        manual_id = manual_dir.name
        log(f"[{index}/{len(manual_dirs)}] Building catalog for {manual_id}...")

        try:
            result = builder.build_for_manual(manual_dir)
            results.append(result)
            log(
                f"  Saved catalog: {result['parts_cropped']} parts, "
                f"{result['hardware_cropped']} hardware -> {result['catalog']}"
            )
        except Exception as exc:
            log(f"  Failed: {exc}")

    if not results:
        log("Catalog builder produced no catalogs.")
        sys.exit(1)

    log("=== Catalog build complete ===")
    for result in results:
        log(f"  {result['manual_id']}: {result['catalog']}")


if __name__ == "__main__":
    main()
