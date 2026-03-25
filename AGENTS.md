# Seller Decision Engine + Chrome Extension

## Purpose

This repository contains a **Seller Decision Card Engine** that analyzes weekly seller performance metrics and automatically determines what action should be taken for each seller:

- **FIX** - Issues detected, needs remediation
- **SCALE** - Performing well, expand operations
- **OPTIMIZE** - Good but can improve efficiency

The project also includes a **Chrome Extension** (`extension/`) that provides a capture-first popup flow for visualizing and using the decision engine's output in a browser environment.

## Setup

### Prerequisites
- Python 3.8+
- See `requirements.txt` for dependencies

### Quick Start

```bash
# Run with sample data
python extension_workflow.py --sample

# Run with custom dataset
python extension_workflow.py --custom data/weekly_reports_fake_3sellers_gcc_10weeks.csv
```

### Core Components

| File | Description |
|------|-------------|
| `engine.py` | Core decision engine - KPI calculation, decision logic, QA checks |
| `extension_workflow.py` | One-command workflow (runs engine + exports) |
| `export_for_extension.py` | Converts engine output to extension-ready JSON |
| `sync_extension.py` | Syncs web/cards.json to extension/data/ |
| `display_results.py` | Terminal formatter for decision output |
| `run.py` | Convenience runner |

## Repository Structure

```
seller-decision-engine/
├── engine.py                      # Core decision engine
├── display_results.py             # Terminal formatter
├── run.py                         # Convenience runner
├── extension_workflow.py          # One-command workflow
├── export_for_extension.py        # Export to extension format
├── sync_extension.py              # Sync to extension
│
├── data/                          # Input CSVs
│   ├── weekly_reports_sample.csv
│   └── weekly_reports_fake_3sellers_gcc_10weeks.csv
│
├── outputs/                       # Generated artifacts (git-ignored)
│   ├── decision_output.csv
│   ├── decision_output.json
│   ├── qa_report.csv
│   └── qa_report.json
│
├── web/                           # Extension-ready exports (git-ignored)
│   └── cards.json                 # ← Extension consumes this
│
├── extension/                     # Chrome extension
│   ├── manifest.json
│   ├── popup.html
│   ├── background.js
│   ├── css/popup.css
│   ├── js/
│   │   ├── popup.js
│   │   ├── captureAnalysis.js
│   │   └── pasteParser.js
│   └── data/cards.json            # Synced from web/cards.json
│
├── tools/                         # Analysis & validation utilities
│   ├── check_qa.py
│   ├── check_qa_summary.py
│   ├── qa_financial_analysis.py
│   ├── am_validation_report.py
│   ├── verify_final_fixes.py
│   └── verify_improvements.py
│
└── docs/                          # Documentation
    ├── README.md
    ├── PROJECT_STATUS.md
    ├── QA_LAYER_V2_REFERENCE.md
    └── CHANGELOG.md
```

## Data Flow

1. **Input**: CSV files in `data/` with weekly seller metrics (shipped, delivered, returned, income, expenses, etc.)
2. **Processing**: `engine.py` computes KPIs, makes decisions, runs QA checks
3. **Export**: `export_for_extension.py` converts to extension format → `web/cards.json`
4. **Sync**: `sync_extension.py` syncs to `extension/data/cards.json`
5. **Extension**: Chrome extension reads from `extension/data/cards.json`

## CI / GitHub Workflows

**None configured.** This repository does not have a `.github/` folder with GitHub Actions workflows.

## Key Metrics & Decision Logic

The engine evaluates:
- **Delivery Rate**: delivered / shipped
- **RTO (Return to Origin) Rate**: returned / shipped
- **Return Rate**: returns / delivered
- **Profit Margin**: (total_income - total_expenses) / total_income
- **Cost Ratios**: shipping, COD as percentage of income

Decisions are made based on thresholds (see `engine.py` for full logic):
- **FIX**: Issues like low delivery rate (<70%), high RTO (>15%), negative margin
- **SCALE**: Strong metrics - high delivery (>85%), low RTO (<10%), good margin (>20%)
- **OPTIMIZE**: In between FIX and SCALE

## Testing

```bash
# Run engine + extension workflow
python extension_workflow.py --sample

# Run dynamic action tests
python test_dynamic_actions.py

# Run QA validation
python tools/check_qa_summary.py

# Run extension smoke test (requires Node.js)
wsl node extension/js/captureAnalysis.smoke.test.js
```