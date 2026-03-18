#!/usr/bin/env python3
"""
Quick run script for the Seller Decision Card Engine.
Usage:
  python run.py [--sample] [--explain] [--full]
"""

import subprocess
import sys
from pathlib import Path

def run(cmd, desc=""):
    print(f"\n{'='*70}")
    print(f"{desc}")
    print(f"{'='*70}")
    result = subprocess.run(cmd)
    return result.returncode

def main():
    root = Path(__file__).parent
    
    mode = sys.argv[1:] if len(sys.argv) > 1 else ["--help"]
    
    if "--help" in mode:
        print("""
Seller Decision Card Engine - Quick Run Script

Usage:
  python run.py --sample        # Run on sample data (default)
  python run.py --explain       # Run with console explanations
  python run.py --full          # Full run: process + QA + explain
  python run.py --qa            # Run QA validation only
  python run.py --custom <path> # Run on custom CSV

Examples:
  python run.py --sample --explain
  python run.py --custom data/my_weekly_reports.csv --explain
  python run.py --full
        """)
        return 0
    
    # Defaults
    input_file = "data/weekly_reports_sample.csv"
    explain = "--explain" in mode
    run_qa = "--full" in mode or "--qa" in mode
    
    # Custom input
    if "--custom" in mode:
        idx = mode.index("--custom")
        if idx + 1 < len(mode):
            input_file = mode[idx + 1]
    
    py = sys.executable

    # Main engine run
    cmd = [
        py, "engine.py",
        "--input", input_file,
        "--out_csv", "outputs/decision_output.csv",
        "--out_json", "outputs/decision_output.json",
    ]
    if explain:
        cmd.append("--explain")
    if run_qa:
        cmd.extend(["--out_qa_csv", "outputs/qa_report.csv", "--out_qa_json", "outputs/qa_report.json"])
    
    if run(cmd, f"Running engine on {input_file}") != 0:
        return 1
    
    # Optional: show summary
    if run_qa:
        print("\n" + "="*70)
        print("Running QA summary...")
        print("="*70)
        qa_code = run([py, "tools/check_qa_summary.py"], "")
        if qa_code != 0:
            print("\n❌ QA/helper stage failed.")
            return qa_code
    
    print("\n✅ Run completed")
    print("📊 Canonical outputs are in outputs/")
    return 0

if __name__ == "__main__":
    sys.exit(main())
