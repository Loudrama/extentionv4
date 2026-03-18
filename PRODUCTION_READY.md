# Extension Structure Reference (Historical)

## Final Directory Layout

```
seller-decision-engine/
│
├── 🔧 CORE (what you run daily for extension development)
│   ├── engine.py                    # Decision engine (1071 lines)
│   ├── extension_workflow.py        # One-command: engine → export → cards.json
│   ├── export_for_extension.py      # Convert to extension-ready format
│   └── display_results.py           # Optional: format output for terminal
│
├── 📖 DOCUMENTATION (reference)
│   ├── README.md                    # Quick start + overview
│   ├── EXTENSION_GUIDE.md           # Integration guide for extension
│   ├── PROJECT_STRUCTURE.md         # This structure
│   └── WORKFLOW_IMPROVEMENTS.md     # Implementation details
│
├── 🧪 UTILITIES (run when needed for validation)
│   └── tools/
│       ├── check_qa.py              # Raw QA inspection
│       ├── check_qa_summary.py      # QA statistics
│       ├── qa_financial_analysis.py # Cost analysis
│       ├── am_validation_report.py  # AM audit report
│       └── verify_*.py              # Test suites
│
├── 📁 DATA (inputs)
│   └── data/
│       ├── weekly_reports_sample.csv
│       └── weekly_reports_fake_3sellers_gcc_10weeks.csv
│
├── 📊 OUTPUTS (generated, git-ignored)
│   └── outputs/
│       ├── decision_output.csv
│       ├── decision_output.json
│       ├── qa_report.csv
│       ├── qa_report.json
│       ├── decision_cards_detailed.html
│       └── .gitkeep               # Track folder in git
│
├── 🔌 EXTENSION ASSETS (your extension reads this!)
│   └── web/
│       ├── cards.json             # ← Main: seller cards grouped by week
│       └── .gitkeep               # Track folder in git
│
└── ⚙️ CONFIG
    └── .gitignore                 # Python + IDE + outputs rules
```

---

## What Gets Committed to Git

```
✅ COMMIT:
  - engine.py
  - extension_workflow.py
  - export_for_extension.py
  - display_results.py
  - README.md
  - EXTENSION_GUIDE.md
  - docs/
  - tools/
  - data/
  - outputs/.gitkeep
  - web/.gitkeep
  - .gitignore

❌ IGNORE (in .gitignore):
  - outputs/*.csv
  - outputs/*.json
  - outputs/*.html
  - web/cards.json
  - __pycache__/
  - *.pyc
```

---

## Extension Development Workflow

### Daily Loop

```bash
# 1. Run engine + export (one command)
python extension_workflow.py --sample

# This creates:
# ✓ outputs/decision_output.json (for analysis)
# ✓ web/cards.json               (← your extension reads this!)

# 2. In your extension (manifest.json):
{
  "permissions": ["file://"],
  "content_scripts": [{
    "matches": ["<all_urls>"],
    "js": ["popup.js"]
  }]
}

# 3. In your extension (popup.js):
fetch('web/cards.json')
  .then(r => r.json())
  .then(data => {
    data.sellers.forEach(seller => {
      // Render seller card with latest decision + 4-week history
    });
  });

# 4. Style & iterate
# → Refresh extension
# → Test UI
# → Repeat
```

---

## Key Files for Extension

### `web/cards.json` — What Your Extension Reads

```json
{
  "version": "1.0",
  "sellers": [
    {
      "seller_id": "S001",
      "country": "UAE",
      "currency": "AED",
      "latest_decision": "SCALE",
      "latest_confidence": "HIGH",
      "weeks": [
        {
          "week_start": "2024-03-04",
          "week_end": "2024-03-10",
          "decision": "SCALE",
          "confidence": "HIGH",
          "reason": "SCALE because all conditions met: ...",
          "kpis": {
            "delivery_rate": 0.888,
            "rto_rate": 0.011,
            "profit_margin": 0.204,
            "aov": 450.25
          },
          "drivers": [
            "Healthy reliability...",
            "..."
          ],
          "actions": ["Reduce RTO by ~5 points..."]
        },
        { ... }  // more weeks
      ]
    }
  ],
  "summary": {
    "total_sellers": 3,
    "total_weeks": 30
  }
}
```

### `extension_workflow.py` — Your One-Command Runner

```bash
python extension_workflow.py --sample [--explain]
python extension_workflow.py --custom data/path.csv [--explain]
```

Does:
1. Runs engine on input CSV
2. Writes outputs to outputs/
3. Exports cards.json to web/
4. Shows summary

---

## For Production Deployment

When you deploy:

1. **Backend API**: Replace local `web/cards.json` with API endpoint
   ```javascript
   // Instead of fetch('web/cards.json')
   fetch('https://your-api.com/api/decisions.json')
   ```

2. **Chrome Web Store**: Package extension with manifest.json + your UI files (not the backend)

3. **Keep tools separate**: QA scripts stay in `tools/` (not shipped to extension)

---

## File Purposes

| File | Purpose | Ship with Extension? |
|------|---------|----------------------|
| `engine.py` | Decision logic | ❌ No (stay on backend) |
| `extension_workflow.py` | Dev tool | ❌ No (dev only) |
| `export_for_extension.py` | Dev tool | ❌ No (dev only) |
| `web/cards.json` | Data source | ✅ Yes (or replace with API) |
| `tools/*.py` | QA validation | ❌ No (dev only) |
| Extension UI (you build) | User interface | ✅ Yes |

---

## Next Steps

1. ✅ Structure is ready for extension development
2. ✅ One-command workflow (`python extension_workflow.py --sample`)
3. ✅ Clean separation: engine/tools/outputs/web
4. ✅ Git-friendly (.gitignore configured)
5. → **Now build your Chrome extension UI!**

---

## Quick Reference

```bash
# Generate extension data
python extension_workflow.py --sample

# See what was generated
cat web/cards.json | head -50

# With explanations (for debugging)
python extension_workflow.py --sample --explain

# Run QA validation (optional)
python tools/check_qa_summary.py

# Custom data
python extension_workflow.py --custom my_sellers.csv
```

---

**Ready to build! 🚀**

Structure is locked, optimized for your extension development loop.
