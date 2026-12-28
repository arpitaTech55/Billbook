# BillBook: GST invoice extractor
Upload a GST invoice (PDF or photo), get structured data, review flagged fields and export CSV.

## Features
Login, per-user records, PDF text extraction with OCR fallback, optional LLM extraction, GSTIN check-digit, tax type and total validation, duplicate detection, summary cards, CI, review screen, CSV export, accuracy script.

## Run
    docker compose up --build
Open http://localhost:8000. Set ANTHROPIC_API_KEY in `.env` for LLM extraction (invoice text is then sent to Anthropic). Without it, rule-based extraction runs.
Set SECRET_KEY in `.env` to stay signed in across restarts.

Without Docker: install Tesseract, then `pip install -r requirements.txt` and `uvicorn app.main:app`. SQLite is used by default.

## Demo
    docker compose exec web python make_sample.py
    docker compose cp web:/srv/demo_invoice.png .

## Test and measure
    python -m pytest
    python evaluate.py

## Live Demo
[Open Billbook](https://billbook-0v6h.onrender.com)

*Hosted on a free plan, so the first load may take up to a minute.*

## Limitations
Rule-based mode suits simple printed layouts. Handwritten bills are unreliable. This is a learning project, not hardened for public hosting (no rate limiting or HTTPS).
