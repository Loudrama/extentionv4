# Seller Decision Engine + Extension

**Status:** Active development (not marked production-ready)

This repo contains:
- A strong Python decision engine (`engine.py`) for KPI calculation, decisioning, QA checks, and action suggestions.
- A partially integrated Chrome extension (`extension/`) with a capture-first popup flow.

## What is canonical
- Generated datasets are canonical only in `outputs/`.
- Extension consumes `extension/data/cards.json`.
- `extension_workflow.py` now generates `web/cards.json` and syncs it into `extension/data/cards.json` automatically.

## What is not canonical
- Root-level `decision_output.csv`, `decision_output.json`, `qa_report.csv`, `qa_report.json` are legacy/stale artifacts.
- Do not use root-level artifacts for workflows or validation.

## Quick run
```bash
python extension_workflow.py --sample
```

Custom dataset:
```bash
python extension_workflow.py --custom data/weekly_reports_fake_3sellers_gcc_10weeks.csv
```

## Capture flow notes
- Capture analysis logic is extracted to `extension/js/captureAnalysis.js` and used by `extension/js/popup.js`.
- Canonical metric keys are preserved:
  - `shipped`, `delivered`, `returned`, `sales`, `total_income`, `total_expenses`, `shipping_expenses`, `cod_operational_expenses`, `product_cost`
- Decision thresholds and formulas mirror `engine.py`.
- Low-volume override is applied in capture flow:
  - If state would be `SCALE` but `shipped < 100`, final state is `OPTIMIZE`.

## Verification
Engine + workflow:
```bash
python extension_workflow.py --sample
python extension_workflow.py --custom data/weekly_reports_fake_3sellers_gcc_10weeks.csv
python test_dynamic_actions.py
```

Helper tools:
```bash
python tools/check_qa_summary.py
python tools/am_validation_report.py
python tools/qa_financial_analysis.py
python tools/verify_final_fixes.py
python tools/verify_improvements.py
```

JS smoke test:
```bash
wsl node extension/js/captureAnalysis.smoke.test.js
```

## Additional status
See `STATUS_NOW.md` for current integration reality and path conventions.
