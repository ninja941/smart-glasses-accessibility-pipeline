import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.pipeline import Pipeline
from src.utils.log import log

PROJECT_ROOT = Path(__file__).resolve().parent
AMMO_ROOT = PROJECT_ROOT.parent
DATASET_DIR = AMMO_ROOT / "Datasets" / "Inputs"
OUTPUT_DIR = AMMO_ROOT / "Datasets" / "Outputs" / "InventoryGenOutput"
ROOT_ENV = AMMO_ROOT / ".env"


def main() -> None:
    sys.stdout.reconfigure(line_buffering=True)
    load_dotenv(ROOT_ENV, override=True)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not set.")
        print(f"Add it to {ROOT_ENV}:")
        print("OPENAI_API_KEY=your-key-here")
        sys.exit(1)

    log("=== PDF/image parsing pipeline ===")
    log(f"Dataset: {DATASET_DIR}")
    log(f"Output:  {OUTPUT_DIR}")

    pipeline = Pipeline(dataset_dir=DATASET_DIR, output_dir=OUTPUT_DIR, api_key=api_key)
    results = pipeline.run()

    if results:
        log("=== Pipeline complete ===")
        for result in results:
            log(f"  {result['manual_id']}: {result['manifest']}")


if __name__ == "__main__":
    main()
