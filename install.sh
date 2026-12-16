#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "=== Intelligent Tax Assistant (ITA) Installer ==="

# 1. Check Python 3
if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is not installed. Please install Python 3.10+ and re-run."
    exit 1
fi

PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Found Python $PY_VER"

# 2. Check optional OCR / PDF system tools
if ! command -v tesseract >/dev/null 2>&1 || ! command -v pdftoppm >/dev/null 2>&1; then
    echo "Note: tesseract-ocr and/or poppler-utils not detected (needed for scanned PDF OCR)."
    if [[ "${1:-}" == "--with-system-deps" ]]; then
        if command -v apt-get >/dev/null 2>&1; then
            sudo apt-get update && sudo apt-get install -y tesseract-ocr poppler-utils libgl1
        elif command -v brew >/dev/null 2>&1; then
            brew install tesseract poppler
        else
            echo "Please install tesseract-ocr and poppler-utils using your OS package manager."
        fi
    else
        echo "Tip: Re-run with './install.sh --with-system-deps' to install them automatically (apt/brew)."
    fi
fi

# 3. Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment in .venv..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

# 4. Install Python dependencies
echo "Upgrading pip and installing dependencies..."
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# 5. Ensure runtime directories exist
mkdir -p data/logs data/reports data/processed data/dynamic_rules data/temp_uploads

echo ""
echo "Installation complete!"
echo "To run the web app:"
echo "  source .venv/bin/activate"
echo "  streamlit run src/gui.py"
echo ""
echo "To run the CLI:"
echo "  source .venv/bin/activate"
echo "  ita-cli"
