import base64
import json
import mimetypes
import os
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from Transformer.prompts import transformer_prompt, transformer_json_schema
from Verifier.prompts import verifier_prompt, verifier_json_schema


# ============================================================================
# CONFIGURATION
# ============================================================================

MODEL = "gpt-5"

REPO_ROOT = Path(__file__).resolve().parent.parent
DATASET_INPUTS = REPO_ROOT / "Datasets" / "Inputs"
AMMO_OUTPUT = REPO_ROOT / "Datasets" / "Outputs" / "AMMOOutputs"
OUTPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "LLMOutput"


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


# ============================================================================
# FILE HELPERS
# ============================================================================

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MANUAL_EXTENSIONS = IMAGE_EXTENSIONS | {".pdf"}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            indent=2,
            ensure_ascii=False,
        )


def list_source_manuals(inputs: Path) -> list[Path]:
    if not inputs.is_dir():
        raise FileNotFoundError(f"Dataset inputs not found: {inputs}")
    manuals = sorted(
        path
        for path in inputs.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in MANUAL_EXTENSIONS
    )
    if not manuals:
        raise FileNotFoundError(f"No manuals found in {inputs}")
    return manuals


def find_task_files(manual: Path) -> tuple[Path, Path]:
    """Pair a manual from Datasets/Inputs with the AMMO score for that manual."""
    if not manual.is_file():
        raise FileNotFoundError(f"Manual not found: {manual}")

    scored = AMMO_OUTPUT / f"{manual.stem}.json"
    if scored.is_file():
        return scored, manual

    raise FileNotFoundError(
        f"No AMMO score for {manual.name}: {scored}. "
        "Run AMMO on the inventory generator output first."
    )


def file_to_data_url(path: Path) -> str:
    """
    Convert the local image/PDF into a base64 data URL.
    """

    mime_type, _ = mimetypes.guess_type(path.name)

    if path.suffix.lower() == ".pdf":
        mime_type = "application/pdf"

    elif mime_type is None:
        mime_type = "application/octet-stream"

    encoded = base64.b64encode(
        path.read_bytes()
    ).decode("utf-8")

    return f"data:{mime_type};base64,{encoded}"


def build_manual_content(manual_path: Path) -> dict:
    """
    Pass the original manual itself to the multimodal model.

    Images -> image_url
    PDFs   -> file
    """

    suffix = manual_path.suffix.lower()
    data_url = file_to_data_url(manual_path)

    if suffix in IMAGE_EXTENSIONS:
        return {
            "type": "image_url",
            "image_url": {
                "url": data_url,
                "detail": "high",
            },
        }

    if suffix == ".pdf":
        return {
            "type": "file",
            "file": {
                "filename": manual_path.name,
                "file_data": data_url,
            },
        }

    raise ValueError(
        f"Unsupported manual type: {manual_path}"
    )


# ============================================================================
# TRANSFORMER AGENT
# ============================================================================

class TransformerAgent:
    def __init__(self, model: str = MODEL):
        self.llm = ChatOpenAI(
            model=model,
        ).with_structured_output(
            transformer_json_schema,
            method="json_schema",
        )

    def run(
        self,
        ammo_output: dict,
        manual_path: Path,
    ) -> dict:
        """
        Transformer receives ONLY:
            1. Transformer system prompt
            2. AMMO JSON
            3. Original manual image/PDF

        No extra instruction text is added here.
        """

        messages = [
            SystemMessage(
                content=transformer_prompt
            ),

            HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": json.dumps(
                            ammo_output,
                            indent=2,
                            ensure_ascii=False,
                        ),
                    },

                    build_manual_content(
                        manual_path
                    ),
                ]
            ),
        ]

        return self.llm.invoke(messages)


# ============================================================================
# VERIFIER AGENT
# ============================================================================

class VerifierAgent:
    def __init__(self, model: str = MODEL):
        self.llm = ChatOpenAI(
            model=model,
        ).with_structured_output(
            verifier_json_schema,
            method="json_schema",
        )

    def run(
        self,
        ammo_output: dict,
        transformer_output: dict,
        manual_path: Path,
    ) -> dict:
        """
        Verifier receives ONLY:
            1. Verifier system prompt
            2. Original AMMO JSON
            3. Transformer output
            4. Original manual image/PDF

        No extra instruction text is added here.
        """

        verifier_input = {
            "ammo_output": ammo_output,
            "transformer_output": transformer_output,
        }

        messages = [
            SystemMessage(
                content=verifier_prompt
            ),

            HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": json.dumps(
                            verifier_input,
                            indent=2,
                            ensure_ascii=False,
                        ),
                    },

                    build_manual_content(
                        manual_path
                    ),
                ]
            ),
        ]

        return self.llm.invoke(messages)


# ============================================================================
# PIPELINE
# ============================================================================

def run_task(
    manual: Path,
    transformer: TransformerAgent,
    verifier: VerifierAgent,
) -> tuple[Path, Path]:

    ammo_path, manual_path = find_task_files(manual)

    ammo_output = load_json(
        ammo_path
    )

    print("=" * 80)
    print(f"TASK:   {manual.stem}")
    print(f"AMMO:   {ammo_path.name}")
    print(f"MANUAL: {manual_path.name}")

    # ------------------------------------------------------------------
    # 1. TRANSFORMER
    # ------------------------------------------------------------------

    print("Running Transformer...")

    transformer_output = transformer.run(
        ammo_output=ammo_output,
        manual_path=manual_path,
    )

    transformer_output_path = (
        OUTPUT_DIR
        / f"{manual.stem}_transformer.json"
    )

    save_json(
        transformer_output_path,
        transformer_output,
    )

    print(
        f"Transformer output saved: "
        f"{transformer_output_path}"
    )

    # ------------------------------------------------------------------
    # 2. VERIFIER
    # ------------------------------------------------------------------

    print("Running Verifier...")

    verifier_output = verifier.run(
        ammo_output=ammo_output,
        transformer_output=transformer_output,
        manual_path=manual_path,
    )

    verifier_output_path = (
        OUTPUT_DIR
        / f"{manual.stem}_verifier.json"
    )

    save_json(
        verifier_output_path,
        verifier_output,
    )

    print(
        f"Verifier output saved: "
        f"{verifier_output_path}"
    )

    print(
        f"Verifier accepted: "
        f"{verifier_output.get('accepted')}"
    )

    return (
        transformer_output_path,
        verifier_output_path,
    )


# ============================================================================
# MAIN
# ============================================================================

def main() -> None:

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY in the project root .env file.")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    transformer = TransformerAgent()
    verifier = VerifierAgent()

    failures = []
    for manual in list_source_manuals(DATASET_INPUTS):
        try:
            run_task(
                manual=manual,
                transformer=transformer,
                verifier=verifier,
            )
        except FileNotFoundError as exc:
            print(f"Failed {manual.name}: {exc}")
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
