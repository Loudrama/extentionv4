# Extension-Ready Project Structure

```
seller-decision-engine/
├── engine.py                      # Core decision engine
├── display_results.py             # Terminal formatter
├── run.py                         # Convenience runner
├── EXTENSION_GUIDE.md             # Chrome extension integration guide (NEW)
├── export_for_extension.py        # Export to extension format (NEW)
├── extension_workflow.py           # One-command workflow (NEW)
├── README.md                      # Main documentation
├── .gitignore                     # Git ignore (updated)
│
├── data/                          # Input CSVs
│   ├── weekly_reports_sample.csv
│   └── weekly_reports_fake_3sellers_gcc_10weeks.csv
│
├── outputs/                       # Generated artifacts (git-ignored)
│   ├── decision_output.csv
│   ├── decision_output.json
│   ├── qa_report.csv
│   ├── qa_report.json
│   ├── decision_cards_detailed.html
│   └── .gitkeep
│
├── web/                           # Extension-ready exports (NEW)
│   ├── cards.json                 # ← Use this in your extension!
│   └── .gitkeep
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
    ├── README.md                  # Full technical docs
    ├── PROJECT_STATUS.md
    ├── QA_LAYER_V2_REFERENCE.md
    └── CHANGELOG.md
```

## New Files for Extension Development

### 1. **extension_workflow.py** — One-Command Runner
```bash
python extension_workflow.py --sample
# Runs engine + exports to web/cards.json automatically
```

### 2. **export_for_extension.py** — Format Converter
Converts `decision_output.json` → extension-ready `web/cards.json`
- Groups sellers with full weekly history
- Clean JSON structure for extension consumption
- Easy to customize

### 3. **web/cards.json** — Your Extension's Data Source
```json
{
  "sellers": [
    {
      "seller_id": "S001",
      "latest_decision": "SCALE",
      "weeks": [
        {
          "decision": "SCALE",
          "kpis": { ... },
          "drivers": [ ... ]
        }
      ]
    }
  ]
}
```

### 4. **EXTENSION_GUIDE.md** — Integration Instructions
Step-by-step guide for:
- Loading data in extension
- Rendering seller cards
- Development workflow
- Sample code snippets

## Git-Clean Structure

✅ **Root** = Only essentials (code + README + guides)
✅ **outputs/** = Generated files (git-ignored, tracked via .gitkeep)
✅ **web/** = Extension exports (git-ignored, tracked via .gitkeep)
✅ **No cache** = __pycache__ removed
✅ **No junk** = Generated CSVs not polluting root

## Quick Start for Extension

```bash
# Step 1: Generate data
python extension_workflow.py --sample

# Step 2: Check output
cat web/cards.json

# Step 3: In your extension code
fetch('web/cards.json')
  .then(r => r.json())
  .then(data => {
    data.sellers.forEach(seller => {
      // Render seller card with latest decision + 4-week history
    });
  });
```

## Ready for Production

- ✅ Clean separation of concerns
- ✅ Zero generated files in root
- ✅ Extension-ready JSON format
- ✅ Git-friendly (.gitkeep + .gitignore)
- ✅ Documented workflow (EXTENSION_GUIDE.md)
- ✅ One-command deployment (extension_workflow.py)

**Now you can focus on building your Chrome extension UI!** 🚀
