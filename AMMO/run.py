from pathlib import Path
from preprocess import PDFProcessor

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = REPO_ROOT / "Datasets" / "Inputs"
OUTPUT_DIR = REPO_ROOT / "Datasets" / "Outputs" / "AMMOOutputs"


def run():
    pdfs = sorted(path for path in INPUT_DIR.glob("*.pdf") if path.is_file())
    if not pdfs:
        raise FileNotFoundError(f"No PDFs found in {INPUT_DIR}")
    print(f"Processing {len(pdfs)} PDF(s) from {INPUT_DIR}")
    for pdf_path in pdfs:
        print(f"Processing PDF: {pdf_path.name}")
        processor = PDFProcessor(pdf_path=str(pdf_path), out_dir=str(OUTPUT_DIR))
        print(processor.process_pdf())

if __name__ == "__main__":
    run()



# def main():
#     pdf_relative_path = "../samples/Blender.pdf"

#     pdf_path = Path(pdf_relative_path).resolve()

#     print(f"Processing PDF: {pdf_path}")

#     # results = extract_page_data(str(pdf_path))
#     results = extract_manual_pages(str(pdf_path), max_workers=6)

#     for item in results:
#         print(f"\n--- Page {item['page']} ---")
#         print(item["text"][:300]) 
#         print(f"(Image saved at {item['image_path']})")

# if __name__ == "__main__":
#     main()
