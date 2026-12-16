---
title: Intelligent Tax Assistant
emoji: 🏛️
colorFrom: blue
colorTo: green
sdk: streamlit
sdk_version: "1.32.0"
app_file: src/gui.py
pinned: false
---

# Intelligent Tax Assistant (ITA)

A multi-country tax calculation, transaction classification, and advisory assistant built with Python and Streamlit.

## Features

- **Multi-Country Tax Engines:** Plugin architecture supporting India (`IndiaTaxEngine`, GST helpers) and the United States (`USATaxEngine`), plus dynamic JSON-driven regimes (`UniversalTaxEngine`).
- **Document Parsing & OCR:** Extracts bank statement transactions from PDFs (`pdfplumber`) with OCR fallback (`pytesseract` + `pdf2image`).
- **Cognitive Transaction Classifier:** Combines heuristic rules, `SentenceTransformer` embeddings + `SGDClassifier`, and a JSON knowledge base (`data/tax_knowledge.json`).
- **Interactive Wizard & PDF Reports:** 3-step Streamlit UI with what-if sliders, Plotly charts, agent strategy insights, and downloadable PDF reports.

## Repository Structure

```text
Tax_Agent-main/
├── install.sh              # Linux/macOS installer
├── install.ps1             # Windows PowerShell installer
├── pyproject.toml          # Package metadata & CLI entrypoint
├── requirements.txt        # Python dependencies
├── packages.txt            # System packages (for Streamlit/HF Spaces)
├── data/
│   ├── model.pkl           # Pre-trained classifier head
│   ├── tax_knowledge.json  # Semantic classification knowledge base
│   ├── processed/          # Sample processed statements
│   ├── logs/               # Runtime logs
│   └── reports/            # Generated PDF reports
├── src/
│   ├── gui.py              # Streamlit web application
│   ├── main.py             # CLI entrypoint
│   ├── agent.py            # Advisor, Auditor, and Law Synthesizer agents
│   ├── classifier.py       # Transaction tagging pipeline
│   ├── model.py            # Transformer + SGD classifier
│   ├── neural_parser.py    # PDF & OCR transaction extractor
│   ├── reporter.py         # FPDF report generator
│   ├── core/               # BaseTaxEngine, CountryManager, UniversalTaxEngine
│   └── countries/          # Country-specific engines and JSON rule schemas
└── tests/
    └── test_tax_engines.py # Unit tests
```

## Installation

### Linux / macOS
```bash
./install.sh
# Or include system OCR dependencies (tesseract-ocr, poppler-utils):
./install.sh --with-system-deps
```

### Windows (PowerShell)
```powershell
.\install.ps1
```

### Manual Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Usage

**Web App (Streamlit):**
```bash
streamlit run src/gui.py
```

**CLI Mode:**
```bash
ita-cli
# or: python -m src.main
```

**Run Tests:**
```bash
pip install pytest
pytest -v
```
