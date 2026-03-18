# STATUS NOW (2026-03-17)

## Current state
- Python engine is strong and stable for KPI computation, decisioning, QA, and dynamic action generation.
- Chrome extension is partially integrated and capture-first: popup + capture flow works, but full parity with all Python-side reporting remains in progress.
- Canonical generated data is under `outputs/`.
- Extension runtime reads `extension/data/cards.json`.

## Canonical paths
- Engine outputs:
  - `outputs/decision_output.csv`
  - `outputs/decision_output.json`
  - `outputs/qa_report.csv`
  - `outputs/qa_report.json`
  - `outputs/decision_cards_detailed.html`
- Extension export + bundle:
  - `web/cards.json` (intermediate extension format)
  - `extension/data/cards.json` (file read by popup)

## Non-canonical legacy artifacts
- Root-level files like `decision_output.csv`, `decision_output.json`, `qa_report.csv`, `qa_report.json` are legacy/stale artifacts and should not be used by workflows.

## Verification commands
```bash
python extension_workflow.py --sample
python extension_workflow.py --custom data/weekly_reports_fake_3sellers_gcc_10weeks.csv
python test_dynamic_actions.py
python tools/check_qa_summary.py
python tools/check_qa_summary.py outputs/qa_report.json
python tools/am_validation_report.py
python tools/qa_financial_analysis.py
python tools/verify_final_fixes.py
python tools/verify_improvements.py
wsl node extension/js/captureAnalysis.smoke.test.js
```
