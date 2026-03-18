#!/usr/bin/env python3
"""
One-command workflow for Chrome extension development.

Runs the engine and exports results in extension-ready format.

Usage:
  python extension_workflow.py --sample [--explain]
  python extension_workflow.py --custom data/path.csv [--explain]
"""

from __future__ import annotations

import sys
import subprocess
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "engine.py"
EXPORT = ROOT / "export_for_extension.py"

DATA_DIR = ROOT / "data"
OUTPUTS_DIR = ROOT / "outputs"
WEB_DIR = ROOT / "web"
EXTENSION_DATA_DIR = ROOT / "extension" / "data"


def run(cmd: list[str], desc: str = "") -> bool:
    """Run command and report success/failure."""
    if desc:
        print("\n" + "=" * 70)
        print(desc)
        print("=" * 70)

    print(" ".join(cmd))
    result = subprocess.run(cmd)
    return result.returncode == 0


def print_help() -> None:
    print(
        """
Chrome Extension Workflow

Usage:
  python extension_workflow.py --sample
  python extension_workflow.py --sample --explain
  python extension_workflow.py --custom <path>
  python extension_workflow.py --custom <path> --explain

Outputs:
  outputs/decision_output.csv
  outputs/decision_output.json
  outputs/qa_report.csv
  outputs/qa_report.json
  outputs/decision_cards_detailed.html
  web/cards.json
    extension/data/cards.json

What it does:
  1) Runs engine.py on input CSV
  2) Writes outputs into outputs/
  3) Converts decision_output.json into extension format web/cards.json
    4) Syncs web/cards.json to extension/data/cards.json (used by popup)
"""
    )


def main() -> int:
    if "--help" in sys.argv or "-h" in sys.argv:
        print_help()
        return 0

    if not ENGINE.exists():
        print("Error: engine.py not found. Run from the project root.")
        return 1

    # Ensure folders exist
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    WEB_DIR.mkdir(parents=True, exist_ok=True)

    args = sys.argv[1:]
    explain = "--explain" in args

    # Determine input file
    input_file: Path | None = None

    if "--custom" in args:
        idx = args.index("--custom")
        if idx + 1 >= len(args):
            print("Error: --custom requires a path, e.g. --custom data/my.csv")
            return 1
        input_file = (ROOT / args[idx + 1]).resolve()
    elif "--sample" in args:
        input_file = (DATA_DIR / "weekly_reports_sample.csv").resolve()
    else:
        # Default behavior: be explicit (so no surprises)
        print("Error: choose an input mode: --sample OR --custom <path>\n")
        print_help()
        return 1

    if not input_file.exists():
        print(f"Error: input CSV not found: {input_file}")
        return 1

    py = sys.executable  # correct venv interpreter

    # Step 1: Run engine
    engine_cmd = [
        py, str(ENGINE),
        "--input", str(input_file),
        "--out_csv", str(OUTPUTS_DIR / "decision_output.csv"),
        "--out_json", str(OUTPUTS_DIR / "decision_output.json"),
        "--out_qa_csv", str(OUTPUTS_DIR / "qa_report.csv"),
        "--out_qa_json", str(OUTPUTS_DIR / "qa_report.json"),
        "--out_html", str(OUTPUTS_DIR / "decision_cards_detailed.html"),
    ]
    if explain:
        engine_cmd.append("--explain")

    if not run(engine_cmd, "Step 1: Running engine..."):
        return 1

    # Step 2: Export for extension
    if not EXPORT.exists():
        print(f"\nWarning: export_for_extension.py not found at {EXPORT}")
        print("Skipping Step 2. (Create export_for_extension.py to generate web/cards.json)")
        return 0

    export_cmd = [
        py, str(EXPORT),
        str(OUTPUTS_DIR / "decision_output.json"),
        "--out", str(WEB_DIR / "cards.json"),
    ]

    if not run(export_cmd, "Step 2: Exporting for Chrome extension..."):
        return 1

    # Step 3: Sync extension bundle data file
    extension_cards = EXTENSION_DATA_DIR / "cards.json"
    EXTENSION_DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(WEB_DIR / "cards.json", extension_cards)
    except Exception as exc:
        print(f"\nError: failed to sync extension data file: {exc}")
        return 1

    print("\n" + "=" * 70)
    print("✅ WORKFLOW COMPLETE")
    print("=" * 70)
    print("\n📁 Generated files:")
    print(f"   {OUTPUTS_DIR / 'decision_output.csv'}")
    print(f"   {OUTPUTS_DIR / 'decision_output.json'}")
    print(f"   {OUTPUTS_DIR / 'qa_report.csv'}")
    print(f"   {OUTPUTS_DIR / 'qa_report.json'}")
    print(f"   {OUTPUTS_DIR / 'decision_cards_detailed.html'}")
    print("\n🔌 Extension-ready:")
    print(f"   {WEB_DIR / 'cards.json'}")
    print(f"   {extension_cards}")
    print("\nExtension popup reads:")
    print(f"   {extension_cards}")
    print("\nCanonical generated datasets are always under outputs/.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
