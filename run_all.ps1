# run_all.ps1 - Full pipeline runner for the extension project
# Usage (PowerShell):
#   .\run_all.ps1

$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "Running full pipeline: generate -> engine -> export -> sync"

# 1) Generate demo dataset
Write-Host "\n[1/4] Generating demo dataset..."
python generate_demo_dataset.py

# 2) Run engine
Write-Host "\n[2/4] Running engine on demo dataset..."
python engine.py --input demo_dataset.csv --out_json outputs/decision_output.json --out_csv outputs/decision_output.csv --out_qa_json outputs/qa_report.json --out_qa_csv outputs/qa_report.csv

# 3) Export to web/cards.json
Write-Host "\n[3/4] Exporting for extension..."
python export_for_extension.py outputs/decision_output.json --out web/cards.json

# 4) Sync to extension bundle (copy fallback)
Write-Host "\n[4/4] Syncing to extension/data/cards.json..."
$src = Join-Path -Path $PSScriptRoot -ChildPath "web/cards.json"
$dstDir = Join-Path -Path $PSScriptRoot -ChildPath "extension/data"
$dst = Join-Path -Path $dstDir -ChildPath "cards.json"

if (-not (Test-Path $src)) {
    Write-Error "Export file not found: $src"
    exit 2
}

if (-not (Test-Path $dstDir)) {
    New-Item -ItemType Directory -Path $dstDir -Force | Out-Null
}

Copy-Item -Path $src -Destination $dst -Force
Write-Host "Synced: $src -> $dst"

Write-Host "\nAll done. Reload the extension at chrome://extensions/ to see changes."