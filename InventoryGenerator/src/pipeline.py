import os
from pathlib import Path

from src.file_detector import FileType, detect_file_type
from src.parsers.pdf_parser import PDFParser
from src.utils.log import log


class Pipeline:
    """Route dataset files to the appropriate parser based on file type."""

    def __init__(self, dataset_dir: Path, output_dir: Path, api_key: str):
        self.dataset_dir = Path(dataset_dir)
        self.output_dir = Path(output_dir)
        self.pdf_parser = PDFParser(api_key=api_key)

    def run(self) -> list[dict]:
        if not self.dataset_dir.exists():
            raise FileNotFoundError(f"Dataset directory not found: {self.dataset_dir}")

        self.output_dir.mkdir(parents=True, exist_ok=True)

        results = []
        # Only manuals placed directly in Datasets/Inputs. Nested files are
        # generated handoffs (for example AMMO step JSON) and are not manuals.
        selected = {
            item.strip()
            for item in os.environ.get("PIPELINE_MANUALS", "").split(",")
            if item.strip()
        }
        files = sorted(
            path
            for path in self.dataset_dir.iterdir()
            if path.is_file()
            and not path.name.startswith(".")
            and (not selected or path.stem in selected)
        )

        if not files:
            log(f"No files found in {self.dataset_dir}")
            return results

        log(f"Found {len(files)} file(s) in {self.dataset_dir}")

        for index, file_path in enumerate(files, start=1):
            file_type = detect_file_type(file_path)
            log(f"[{index}/{len(files)}] Processing {file_path.name} -> {file_type.value}")

            if file_type in {FileType.PDF, FileType.IMAGE}:
                manual_output_dir = self.output_dir / file_path.stem
                result = self.pdf_parser.parse(file_path, manual_output_dir)
                results.append(result)
                log(f"  Finished {file_path.name}: {result['page_count']} pages -> {result['manifest']}")
            elif file_type == FileType.DOCUMENT:
                log(f"  Skipping document file (not implemented yet): {file_path.name}")
            else:
                log(f"  Skipping unsupported file type: {file_path.name}")

        return results
