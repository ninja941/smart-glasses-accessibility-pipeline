# Smart Glasses

Turns assembly manuals and recipes into scored, rewritten accessible step instructions. Drop a PDF or image in `Datasets/Inputs`, then run the pipeline. Product manuals are parsed into parts and steps; recipes use their source and scored cooking steps directly. AMMO scores the steps, and a transformer rewrites the weak ones.

## Setup

Python 3.10 or newer. The pipeline uses two virtual environments.

```bash
python3 -m venv InventoryGenerator/.venv
InventoryGenerator/.venv/bin/pip install -r InventoryGenerator/requirements.txt

python3 -m venv AMMO/.venv
AMMO/.venv/bin/pip install python-dotenv langchain-openai langchain-core
```

Create `.env` in the project root:

```
OPENAI_API_KEY=your-key-here
```

`.env` is gitignored.

## Run

Put manuals directly in `Datasets/Inputs`. Supported types: PDF, PNG, JPG, JPEG, WEBP, GIF, BMP, TIF, TIFF.

```bash
python3 main.py
```

`main.py` processes the first 10 manuals in alphabetical order. Set `INPUT_FILE_LIMIT` in `main.py` to another number, or to `None` to run every file.

## Outputs

| Path | Contents |
| --- | --- |
| `Datasets/Outputs/InventoryGenOutput/<manual>/` | Parsed pages, `ammo_input.json`, `catalog.json`, `tactile_inventory.json` |
| `Datasets/Outputs/AMMOOutputs/<manual>.json` | AMMO scores |
| `Datasets/Outputs/LLMOutput/<manual>_transformer.json` | Rewritten instructions |
| `Datasets/Outputs/logs/<manual>.log` | Per-manual timing |
