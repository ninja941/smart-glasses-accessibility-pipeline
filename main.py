"""Run the manual pipeline: inventory generator, then AMMO, then instruction transformation.

Manuals are read from Datasets/Inputs. Each stage writes under Datasets/Outputs
and the next stage reads that output:

1. Inventory generator -> Datasets/Outputs/InventoryGenOutput
2. AMMO scores each */ammo_input.json -> Datasets/Outputs/AMMOOutputs/<manual>.json
3. Instruction transformation reads those scores plus the inventory bundle
   -> Datasets/Outputs/LLMOutput
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent
DATASET_INPUTS = ROOT / "Datasets" / "Inputs"
OUTPUTS = ROOT / "Datasets" / "Outputs"
LOG_DIR = OUTPUTS / "logs"
INVENTORY_OUTPUT = OUTPUTS / "InventoryGenOutput"
AMMO_OUTPUT = OUTPUTS / "AMMOOutputs"
LLM_OUTPUT = OUTPUTS / "LLMOutput"

INVENTORY_DIR = ROOT / "InventoryGenerator"
AMMO_DIR = ROOT / "AMMO"
TRANSFORM_DIR = ROOT / "AMMO-Instruction-Transformation"

# How many manuals from Datasets/Inputs to process, in alphabetical order.
INPUT_FILE_LIMIT = 10

MANUAL_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".bmp",
    ".tif",
    ".tiff",
}


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ[key] = value


def source_manuals() -> list[Path]:
    if not DATASET_INPUTS.is_dir():
        raise FileNotFoundError(f"Dataset input folder not found: {DATASET_INPUTS}")
    manuals = sorted(
        path
        for path in DATASET_INPUTS.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in MANUAL_EXTENSIONS
    )
    if not manuals:
        raise FileNotFoundError(f"No manuals found in {DATASET_INPUTS}")
    if INPUT_FILE_LIMIT is not None:
        if not isinstance(INPUT_FILE_LIMIT, int) or INPUT_FILE_LIMIT < 1:
            raise ValueError(
                "INPUT_FILE_LIMIT must be a positive integer, or None to run every manual."
            )
        manuals = manuals[:INPUT_FILE_LIMIT]
    return manuals


def resolve_python(required_modules: tuple[str, ...], preferred: list[Path]) -> str:
    candidates: list[Path] = []
    for path in preferred:
        if path.is_file() and path not in candidates:
            candidates.append(path)
    current = Path(sys.executable)
    if current not in candidates:
        candidates.append(current)

    probe = "import " + ", ".join(required_modules)
    for candidate in candidates:
        result = subprocess.run(
            [str(candidate), "-c", probe],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return str(candidate)

    tried = ", ".join(str(path) for path in candidates)
    names = ", ".join(required_modules)
    raise RuntimeError(f"No Python interpreter can import {names}. Tried: {tried}")


def format_elapsed(seconds: float) -> str:
    total = int(round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        clock = f"{hours}h {minutes}m {secs}s"
    elif minutes:
        clock = f"{minutes}m {secs}s"
    else:
        clock = f"{secs}s"
    return f"{clock} ({seconds:.1f}s)"


class PipelineTimer:
    """Append start, finish, and elapsed time for one input manual."""

    def __init__(self, manual: Path) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.manual = manual
        self.path = LOG_DIR / f"{manual.stem}.log"
        self.started_at = datetime.now()
        self.started = perf_counter()
        self.records: list[tuple[str, str, float, str]] = []
        self._append(
            f"\n=== {manual.name} {self.started_at.strftime('%Y-%m-%d %H:%M:%S')} ===\n"
        )

    def _append(self, text: str) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(text)
            if not text.endswith("\n"):
                handle.write("\n")

    def run(self, part: str, stage: str, python: str, script: Path, cwd: Path) -> None:
        print(f"\n=== {stage} ===", flush=True)
        print(f"python: {python}", flush=True)
        print(f"script: {script}", flush=True)
        started_at = datetime.now()
        started = perf_counter()
        status = "ok"
        try:
            subprocess.run([python, str(script)], cwd=cwd, check=True, env=os.environ.copy())
        except subprocess.CalledProcessError:
            status = "failed"
            raise
        finally:
            elapsed = perf_counter() - started
            self.records.append((part, stage, elapsed, status))
            self._append(
                f"{stage}\n"
                f"  part: {part}\n"
                f"  started: {started_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"  finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"  elapsed: {format_elapsed(elapsed)}\n"
                f"  status: {status}\n"
            )
            print(f"{stage} elapsed: {format_elapsed(elapsed)}", flush=True)

    def finish(self, status: str) -> None:
        totals: dict[str, float] = {}
        for part, _stage, elapsed, _status in self.records:
            totals[part] = totals.get(part, 0.0) + elapsed
        lines = ["Summary"]
        for part, elapsed in totals.items():
            lines.append(f"  {part}: {format_elapsed(elapsed)}")
        lines.append(f"  Total: {format_elapsed(perf_counter() - self.started)}")
        lines.append(f"  status: {status}")
        self._append("\n".join(lines) + "\n")
        print(f"\nTiming log: {self.path}", flush=True)
        for line in lines:
            print(line, flush=True)


def require_files(paths: list[Path], stage: str) -> None:
    missing = [path for path in paths if not path.is_file()]
    if not missing:
        return
    listed = "\n".join(str(path) for path in missing)
    raise FileNotFoundError(f"{stage} did not produce {len(missing)} required file(s):\n{listed}")


def main() -> None:
    sys.stdout.reconfigure(line_buffering=True)
    load_env_file(ROOT / ".env")

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to .env in the project root."
        )

    manuals = source_manuals()
    limit_label = "all" if INPUT_FILE_LIMIT is None else str(INPUT_FILE_LIMIT)
    print(f"Input file limit: {limit_label}", flush=True)
    print(f"Manuals ({len(manuals)}) from {DATASET_INPUTS}:", flush=True)
    for manual in manuals:
        print(f"  {manual.name}", flush=True)

    inventory_python = resolve_python(
        ("dotenv", "openai"),
        [INVENTORY_DIR / "venv" / "bin" / "python", INVENTORY_DIR / ".venv" / "bin" / "python"],
    )
    ammo_python = resolve_python(
        ("dotenv", "langchain_openai"),
        [AMMO_DIR / ".venv" / "bin" / "python", AMMO_DIR / "venv" / "bin" / "python"],
    )

    for index, manual in enumerate(manuals, start=1):
        print(f"\n##### {index}/{len(manuals)} {manual.name} #####", flush=True)
        os.environ["PIPELINE_MANUALS"] = manual.stem
        stem = manual.stem
        timer = PipelineTimer(manual)
        try:
            timer.run(
                "Inventory generator",
                "1/6 Inventory generator: parse manuals",
                inventory_python,
                INVENTORY_DIR / "run_pipeline.py",
                INVENTORY_DIR,
            )
            require_files(
                [INVENTORY_OUTPUT / stem / "manifest.json"],
                "Inventory parsing",
            )

            timer.run(
                "Inventory generator",
                "2/6 Inventory generator: extract instructions",
                inventory_python,
                INVENTORY_DIR / "run_extract_instructions.py",
                INVENTORY_DIR,
            )
            require_files(
                [INVENTORY_OUTPUT / stem / "ammo_input.json"],
                "Instruction extraction",
            )

            timer.run(
                "Inventory generator",
                "3/6 Inventory generator: crop parts",
                inventory_python,
                INVENTORY_DIR / "run_crop_parts.py",
                INVENTORY_DIR,
            )
            require_files(
                [INVENTORY_OUTPUT / stem / "catalog.json"],
                "Catalog builder",
            )

            timer.run(
                "Inventory generator",
                "4/6 Inventory generator: tactile inventory",
                inventory_python,
                INVENTORY_DIR / "run_tactile_extract.py",
                INVENTORY_DIR,
            )
            require_files(
                [INVENTORY_OUTPUT / stem / "tactile_inventory.json"],
                "Tactile extraction",
            )

            timer.run(
                "AMMO",
                "5/6 AMMO: score inventory instructions",
                ammo_python,
                AMMO_DIR / "llm.py",
                AMMO_DIR,
            )
            require_files(
                [AMMO_OUTPUT / f"{stem}.json"],
                "AMMO",
            )

            timer.run(
                "LLM",
                "6/6 AMMO instruction transformation",
                ammo_python,
                TRANSFORM_DIR / "main.py",
                TRANSFORM_DIR,
            )
            require_files(
                [LLM_OUTPUT / f"{stem}_transformer.json"],
                "Instruction transformation",
            )
        except Exception:
            timer.finish("failed")
            raise
        timer.finish("complete")

    print("\n=== Pipeline complete ===", flush=True)
    print(f"Inventory: {INVENTORY_OUTPUT}", flush=True)
    print(f"AMMO:      {AMMO_OUTPUT}", flush=True)
    print(f"Transformed instructions: {LLM_OUTPUT}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from exc
