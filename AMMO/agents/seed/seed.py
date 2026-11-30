import os
import re
import json
import base64
from pathlib import Path
from typing import List, Dict, Any
import fitz
from dotenv import load_dotenv
from openai import OpenAI


# -------------------------
# Hardcoded folders
# -------------------------
REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_DIR = REPO_ROOT / "Datasets" / "Inputs"
OUTPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "AMMOOutputs"

# -------------------------
# Model + rendering params
# -------------------------
MODEL = "gpt-4o-mini"   # <-- fix (your "gpt-4.0-mini" is not a valid model id)
DPI = 170

# To avoid huge requests (you WILL hit limits on long PDFs):
MAX_PAGES = 8  # set None to disable, but recommended to keep a cap


EXTRACTION_PROMPT = """You are extracting instruction procedures from a PDF manual for downstream scoring.

Return JSON matching the schema:
{ "docs": [ { "doc_id": "...", "domain": "...", "steps": ["...", ...] }, ... ] }

Instructions for Generating Correct JSON Responses

1. Adhere Strictly to JSON Syntax Rules:
   - Ensure all keys are enclosed in double quotes (`"`).
   - All string values must also be enclosed in double quotes.
   - Numbers, booleans (`true`/`false`), and `null` should not be enclosed in quotes.

2. Escape Special Characters:
   - Use a backslash (`\`) to escape special characters inside strings, such as:
     - Double quotes (`"`) → `\"`
     - Backslashes (`\`) → `\\`
     - Newlines (`\n`)
   - Ensure these characters do not break the JSON structure.

3. Validate JSON Format:
   - Parse the JSON using a JSON validator before returning it. If validation fails, fix the issues and revalidate.
   - Only return valid JSON objects or arrays.

4. Include Commas Between Elements:
   - When creating arrays or objects, ensure elements are properly separated by commas:
     {{
       "key1": "value1",
       "key2": "value2"
     }}

5. Proper Use of Brackets and Braces:
   - Use `{{}}` for objects (key-value pairs).
   - Use `[]` for arrays (ordered lists).
   - Ensure all opening braces/brackets have matching closing braces/brackets.

6. Avoid Mixing Text and JSON:
   - The output should contain **only the JSON object** unless explicitly requested to provide explanations.
   - If explanations are required, provide them **separately**, not mixed with the JSON.

7. Handle Large or Complex JSON Objects:
   - Ensure proper indentation and formatting for readability:
     {{
       "key1": "value1",
       "key2": {{
         "nestedKey1": "nestedValue1"
       }}
     }}

8. Do Not Modify Input Data:
   - When working with user-provided JSON data, replicate it as-is without introducing errors or unrequested modifications.

9. Error Prevention Checklist:
   - Check for missing or extra commas.
   - Ensure all quotes are properly matched and escaped.
   - Validate that brackets/braces are correctly opened and closed.

10. Debugging and Error Messages:
    - If errors are unavoidable, provide a clear explanation of the issue, including:
      - The specific line and character where the issue occurs.
      - Suggestions for fixing the problem.

11. Never return double curly braces. Follow the standard JSON format.

Example Prompt for JSON Responses:
"Generate a JSON object with the following data. Ensure it follows these rules:
1. Validate the structure using a JSON parser before outputting.
2. Escape all special characters, including quotes.
3. Include no text outside the JSON unless explicitly requested.
4. Format the JSON for readability with proper indentation."

Rules:
- Identify one or more distinct procedures/tasks in the PDF. If it is is an extension of a cooking recipe then dont return multiple docs, only one is fine
- Preserve order as it appears in the PDF.
- Steps must be actionable imperatives.
- Use domain labels like: accessibility-hardware, assembly, cooking, software, etc.
- Do NOT add extra keys.
- Keep the text from the input documents the same; don't change it.
- If there is no text present on a page, infer steps from the visuals as if giving instructions to a blind person.
- Output ONLY valid JSON. No markdown, no extra text.
"""

# This is the JSON Schema the model must output (as a "text.format" json_schema)
EXTRACTION_SCHEMA_ONLY = {
    "type": "object",
    "properties": {
        "docs": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "doc_id": {"type": "string"},
                    "domain": {"type": "string"},
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 1,
                    },
                },
                "required": ["doc_id", "domain", "steps"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["docs"],
    "additionalProperties": False,
}


def slugify(s: str, max_len: int = 90) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:max_len] if len(s) > max_len else s


def pdf_pages_to_base64_pngs(pdf_path: Path, dpi: int = 170) -> List[str]:
    """
    Render each PDF page to an in-memory PNG and return list of base64 strings.
    Does NOT save images to disk.
    """
    doc = fitz.open(str(pdf_path))
    b64_pages: List[str] = []

    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    for i in range(len(doc)):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        png_bytes = pix.tobytes("png")
        b64_pages.append(base64.b64encode(png_bytes).decode("utf-8"))

    doc.close()
    return b64_pages

def save_outputs_for_pdf(pdf_path: Path, docs: List[Dict[str, Any]], out_dir: Path) -> None:
    """
    Writes exactly ONE file per PDF:
      - extracted_<pdfstem>.json : { "<filename.pdf>": [docs...] }
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    pdf_name = pdf_path.name
    pdf_stem = pdf_path.stem

    master_obj = {pdf_name: docs}
    master_path = out_dir / f"extracted_{pdf_stem}.json"
    master_path.write_text(
        json.dumps(master_obj, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # runtime message
    total_docs = len(docs)
    total_steps = sum(len(d.get("steps", [])) for d in docs)
    print(f"  [SAVE] -> {master_path.name} | procedures={total_docs} | total_steps={total_steps}")

# def save_outputs_for_pdf(pdf_path: Path, docs: List[Dict[str, Any]], out_dir: Path) -> None:
#     """
#     Writes:
#       - extracted_<pdfstem>.json : { "<filename.pdf>": [docs...] }
#       - one file per doc: <pdfstem>__NN__<doc_id_slug>.json : doc
#     """
#     out_dir.mkdir(parents=True, exist_ok=True)

#     pdf_name = pdf_path.name
#     pdf_stem = pdf_path.stem

#     master_obj = {pdf_name: docs}
#     master_path = out_dir / f"extracted_{pdf_stem}.json"
#     master_path.write_text(json.dumps(master_obj, indent=2, ensure_ascii=False), encoding="utf-8")
#     print(f"  [SAVE] master -> {master_path.name}")

#     for idx, d in enumerate(docs, start=1):
#         doc_id = d.get("doc_id", f"{pdf_stem}__section_{idx}")
#         doc_slug = slugify(doc_id) or f"section_{idx}"
#         one_path = out_dir / f"{pdf_stem}__{idx:02d}__{doc_slug}.json"
#         one_path.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")

#         n_steps = len(d.get("steps", []))
#         print(f"  [SAVE] doc {idx}/{len(docs)} -> {one_path.name} | doc_id='{doc_id}' | steps={n_steps}")


def extract_docs_from_pdf(pdf_path: Path, client: OpenAI, model: str) -> List[Dict[str, Any]]:
    b64_pages = pdf_pages_to_base64_pngs(pdf_path, dpi=DPI)
    if MAX_PAGES is not None:
        b64_pages = b64_pages[:MAX_PAGES]

    # Responses API expects: input_text / input_image
    content: List[Dict[str, Any]] = [{"type": "input_text", "text": EXTRACTION_PROMPT}]
    for b64 in b64_pages:
        content.append({"type": "input_image", "image_url": f"data:image/png;base64,{b64}"})

    # FIX: json_schema format requires name + schema (and optional strict)
    resp = client.responses.create(
        model=model,
        input=[{"role": "user", "content": content}],
        text={
            "format": {
                "type": "json_schema",
                "name": "pdf_procedure_extractor",
                "schema": EXTRACTION_SCHEMA_ONLY,
                "strict": True,
            }
        },
    )

    data = json.loads(resp.output_text)
    return data["docs"]


def main():
    load_dotenv(REPO_ROOT / ".env", override=True)
    client = OpenAI()

    if not INPUT_DIR.exists() or not INPUT_DIR.is_dir():
        raise RuntimeError(f"INPUT_DIR does not exist or is not a directory: {INPUT_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(INPUT_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"[INFO] No PDFs found in: {INPUT_DIR}")
        return

    print(f"[INFO] Found {len(pdfs)} PDF(s) in: {INPUT_DIR}")
    print(f"[INFO] Output dir: {OUTPUT_DIR}")
    print(f"[INFO] Model: {MODEL} | DPI: {DPI} | MAX_PAGES: {MAX_PAGES}")
    print("-" * 70)

    for i, pdf_path in enumerate(pdfs, start=1):
        print(f"[PDF {i}/{len(pdfs)}] Processing: {pdf_path.name}")

        try:
            docs = extract_docs_from_pdf(pdf_path, client, MODEL)
            print(f"  [OK] Extracted {len(docs)} procedure(s) from {pdf_path.name}")
            save_outputs_for_pdf(pdf_path, docs, OUTPUT_DIR)
            print(f"  [DONE] {pdf_path.name} processed.\n")

        except Exception as e:
            print(f"  [ERROR] Failed on {pdf_path.name}: {e}\n")

    print("[ALL DONE] Finished processing all PDFs.")


if __name__ == "__main__":
    main()