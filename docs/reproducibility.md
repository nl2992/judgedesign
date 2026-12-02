# Reproducibility

`uv sync && uv run pytest -q && uv run python scripts/run_pilot.py`; `uv run python scripts/fetch_papers.py` then `scripts/extract_papers.py`; `scripts/benchmark_hardware.py`. Seeds are fixed in scripts. Raw data and PDFs are gitignored; manifests and hashes are tracked.
