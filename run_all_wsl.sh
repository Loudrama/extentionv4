#!/usr/bin/env bash
# run_all_wsl.sh - Full pipeline runner for WSL using python3
# Usage: from WSL: bash run_all_wsl.sh
set -euo pipefail
export PYTHONIOENCODING=utf-8
PROJECT_DIR="$(pwd)"

echo "Running full pipeline in WSL (python3) from: $PROJECT_DIR"

echo "\n[1/4] Generating demo dataset..."
python3 generate_demo_dataset.py

echo "\n[2/4] Running engine on demo dataset..."
python3 engine.py --input demo_dataset.csv --out_json outputs/decision_output.json --out_csv outputs/decision_output.csv --out_qa_json outputs/qa_report.json --out_qa_csv outputs/qa_report.csv

echo "\n[3/4] Exporting for extension..."
python3 export_for_extension.py outputs/decision_output.json --out web/cards.json

echo "\n[4/4] Syncing to extension bundle..."
mkdir -p extension/data
cp -f web/cards.json extension/data/cards.json

echo "\nDone. Files updated under: $PROJECT_DIR"
echo "Reload extension in chrome://extensions/ to see changes."