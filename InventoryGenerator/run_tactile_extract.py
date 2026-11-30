import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.agents.tactile_extractor import TactileExtractor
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
        for path in output_dir.glob("*/catalog.json")
        if not selected or path.parent.name in selected
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract tactile identification metadata from catalog crops."
    )
    parser.add_argument(
        "--manual",
        type=str,
        default=None,
        help="Process only this manual ID (subdirectory name under output/).",
    )
    parser.add_argument(
        "--no-cove",
        action="store_true",
        help="Skip Chain of Verification (draft profiles only).",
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
        print("Run the pipeline and catalog builder first.")
        sys.exit(1)

    manual_dirs = find_manual_dirs(OUTPUT_DIR)
    if args.manual:
        manual_dirs = [path for path in manual_dirs if path.name == args.manual]

    if not manual_dirs:
        if args.manual:
            print(f"No catalog.json found for manual: {args.manual}")
        else:
            print(f"No catalog.json files found in {OUTPUT_DIR}")
        print("Run `python run_crop_parts.py` first.")
        sys.exit(1)

    use_cove = not args.no_cove

    log("=== Tactile extractor ===")
    log(f"Found {len(manual_dirs)} manual(s) in {OUTPUT_DIR}")
    log(f"Chain of Verification: {'enabled' if use_cove else 'disabled'}")

    extractor = TactileExtractor(api_key=api_key, use_cove=use_cove)
    results = []

    for index, manual_dir in enumerate(manual_dirs, start=1):
        manual_id = manual_dir.name
        log(f"[{index}/{len(manual_dirs)}] Extracting tactile data for {manual_id}...")

        try:
            result = extractor.extract_for_manual(manual_dir)
            results.append(result)
            log(
                f"  Saved tactile inventory: {result['items_extracted']}/"
                f"{result['items_total']} items -> {result['tactile_inventory']}"
            )
        except Exception as exc:
            log(f"  Failed: {exc}")

    if not results:
        log("Tactile extraction produced no inventories.")
        sys.exit(1)

    log("=== Tactile extraction complete ===")
    for result in results:
        log(f"  {result['manual_id']}: {result['tactile_inventory']}")


if __name__ == "__main__":
    main()
