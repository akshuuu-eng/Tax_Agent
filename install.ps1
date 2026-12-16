$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "=== Intelligent Tax Assistant (ITA) Installer ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not installed or not in PATH. Please install Python 3.10+ first."
    exit 1
}

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment in .venv..."
    python -m venv .venv
}

& ".venv\Scripts\Activate.ps1"

Write-Host "Upgrading pip and installing dependencies..."
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

$dirs = @("data\logs", "data\reports", "data\processed", "data\dynamic_rules", "data\temp_uploads")
foreach ($d in $dirs) {
    if (-not (Test-Path $d)) {
        New-Item -ItemType Directory -Path $d -Force | Out-Null
    }
}

Write-Host ""
Write-Host "Installation complete!" -ForegroundColor Green
Write-Host "Note: For scanned PDF OCR on Windows, install Tesseract OCR and Poppler and add them to PATH."
Write-Host "Run Web UI:  .venv\Scripts\Activate.ps1; streamlit run src\gui.py"
Write-Host "Run CLI:     .venv\Scripts\Activate.ps1; ita-cli"
