# Chrome Extension Integration Guide

## Quick Start

### One-Command Workflow

```bash
# Run engine + export to extension format
python extension_workflow.py --sample
```

This will:
1. ✅ Process sample data (3 sellers, 10 weeks)
2. ✅ Generate outputs to `outputs/`
3. ✅ Export extension-ready JSON to `web/cards.json`

### Output Files

**For analysis/testing:**
- `outputs/decision_output.csv` — Full decision table
- `outputs/decision_output.json` — Structured decisions
- `outputs/qa_report.csv` — QA audit trail
- `outputs/decision_cards_detailed.html` — Standalone HTML cards

**For your Chrome extension:**
- `web/cards.json` — **Use this!** (sellers grouped with weekly history)

---

## Extension JSON Format

`web/cards.json` structure:

```json
{
  "version": "1.0",
  "generated": true,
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
            "Healthy reliability and economics...",
            "..."
          ],
          "actions": [
            "Reduce RTO by ~5 points...",
            "..."
          ]
        },
        { ... }  // more weeks
      ]
    },
    { ... }  // more sellers
  ],
  "summary": {
    "total_sellers": 3,
    "total_weeks": 30
  }
}
```

---

## How to Use in Your Extension

### Option 1: Load from Local File (Development)

```javascript
// manifest.json
"permissions": ["file://"]

// popup.js or background.js
fetch('file:///path/to/web/cards.json')
  .then(r => r.json())
  .then(data => {
    const sellers = data.sellers;
    sellers.forEach(seller => {
      // Render seller card
      const latest = seller.weeks[seller.weeks.length - 1];
      console.log(`${seller.seller_id}: ${latest.decision}`);
    });
  });
```

### Option 2: Load from Server (Production)

```javascript
// Once you deploy the engine to a backend:
fetch('https://your-api.com/decisions.json')
  .then(r => r.json())
  .then(data => { /* use data */ });
```

### Option 3: Embed Data in Extension

```javascript
// In extension, include the data directly
const cardData = require('./web/cards.json');
const sellers = cardData.sellers;
```

---

## Development Loop

**Quick iteration:**

```bash
# 1. Run engine on test data
python extension_workflow.py --sample --explain

# 2. Check web/cards.json was generated
cat web/cards.json

# 3. In your Chrome extension:
#    - Load web/cards.json (locally or via fetch)
#    - Render the seller cards
#    - Test styling/interactions
#    - Iterate

# 4. When ready, adjust paths for production API
```

---

## Customizing Export Format

Edit `export_for_extension.py` to:
- Add more KPI fields to each week
- Group sellers differently (by region, performance, etc.)
- Add aggregated stats (monthly trends, etc.)
- Format currency/percentages for display

Example customization:

```python
# In export_for_extension.py, add this to week_data:
"kpis": {
    "delivery_rate": f"{d.get('delivery_rate')*100:.1f}%",
    "profit_margin_pct": f"{d.get('profit_margin')*100:.1f}%",
    ...
}
```

Then run:
```bash
python export_for_extension.py
```

---

## Files in This Directory

- `extension_workflow.py` — One-command engine + export runner
- `export_for_extension.py` — Converts decision_output.json to extension format
- `web/cards.json` — Generated extension-ready data (ignored in git)
- `outputs/` — All generated artifacts (CSVs, JSONs, HTMLs)

---

## Next: Chrome Extension Code

Once you have `web/cards.json`, build your extension:

1. **manifest.json** — Define permissions, icons, UI
2. **popup.html** — UI for seller cards (decision state + KPIs + drivers)
3. **popup.js** — Load cards.json, render sellers
4. **styles.css** — Style decision cards (colors for FIX/SCALE/OPTIMIZE)

Recommended:
- Show latest decision + confidence prominently
- List top 3 drivers (cost, RTO, delivery)
- Show last 4 weeks of trend (decision history)
- Color-code: 🔴 FIX FIRST | 🟢 SCALE | 🟡 OPTIMIZE

---

## Questions?

See [../docs/README.md](../docs/README.md) for full engine documentation.

---

**Ready to build! 🚀**
