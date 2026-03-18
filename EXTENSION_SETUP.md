# Chrome Extension Setup & Development

## Quick Start

### 1. Generate Seller Data
```bash
python extension_workflow.py --sample
# Output: web/cards.json
```

### 2. Sync to Extension Bundle
```bash
python sync_extension.py
# Output: extension/data/cards.json
```

### 3. Load in Chrome
1. Open `chrome://extensions/`
2. Enable **Developer mode** (top right)
3. Click **Load unpacked**
4. Select the `extension/` folder
5. Click the extension icon in Chrome toolbar

### 4. View Your Extension
- Click the extension icon
- See list of sellers with their latest decisions
- Search by seller ID
- Click any seller to see full details

---

## Workflow

### Development Workflow

Each time you update seller data:

```bash
# 1. Generate new data from engine
python extension_workflow.py --sample

# 2. Sync to extension bundle
python sync_extension.py

# 3. Refresh extension in Chrome
# Right-click extension → "Manage extensions" → Refresh
# Or: Press Ctrl+Shift+R in extension popup
```

### Custom Data

Using your own CSV instead of sample:

```bash
python extension_workflow.py --custom path/to/your/data.csv
python sync_extension.py
```

---

## Extension Structure

```
extension/
├── manifest.json          ← Extension config
├── popup.html            ← UI template
├── css/
│   └── popup.css         ← Styling
├── js/
│   └── popup.js          ← Logic & rendering
└── data/
    ├── cards.json        ← GENERATED (git-ignored)
    └── .gitkeep
```

---

## Features

### Seller List View
- ✅ Shows all sellers with latest decision
- ✅ Color-coded by decision (🔴 FIX FIRST, 🟢 SCALE, 🟡 OPTIMIZE)
- ✅ Mini KPI preview (delivery, RTO, margin, AOV)
- ✅ Search by seller ID
- ✅ Click to view details

### Seller Detail View
- ✅ Full decision with reasoning
- ✅ Complete KPI breakdown
- ✅ Key drivers (why this decision)
- ✅ Recommended actions
- ✅ Weekly history (last 4+ weeks)
- ✅ Back button to seller list

### Data Binding
- ✅ Reads from `chrome.runtime.getURL('data/cards.json')`
- ✅ No external API required (fully self-contained)
- ✅ Instant load from bundled JSON

---

## Data Format

The extension expects `extension/data/cards.json`:

```json
{
  "sellers": [
    {
      "seller_id": "S001",
      "latest_decision": "SCALE",
      "weeks": [
        {
          "decision": "SCALE",
          "reason": "Delivery rate stable at 98%, healthy margins",
          "kpis": {
            "delivery_rate": 0.98,
            "rto_rate": 0.02,
            "profit_margin": 0.25,
            "aov": 150.00
          },
          "drivers": [
            "Strong delivery performance",
            "Improving order value"
          ],
          "actions": [
            "Expand seller support team",
            "Increase inventory allocation"
          ]
        }
      ]
    }
  ]
}
```

---

## Customization

### Change Colors
Edit `css/popup.css`:
- `.decision-badge.fix-first` → Red
- `.decision-badge.scale` → Green
- `.decision-badge.optimize` → Orange

### Change Layout
Edit `popup.html` and `js/popup.js`:
- Adjust grid sizes
- Add/remove sections
- Change card styling

### Add Features
Examples:
- Export to CSV
- Filter by decision type
- Sort by KPI
- Weekly trends chart
- API integration

---

## Troubleshooting

### Extension doesn't load
- ✅ Check `extension/` folder exists with all files
- ✅ Verify `manifest.json` is valid JSON
- ✅ Check browser console for errors (right-click → Inspect)

### No sellers showing
- ✅ Run `python sync_extension.py`
- ✅ Check `extension/data/cards.json` exists
- ✅ Verify JSON format is correct
- ✅ Refresh extension (Ctrl+Shift+R)

### Data not updating
- ✅ Run `python extension_workflow.py --sample`
- ✅ Run `python sync_extension.py`
- ✅ Hard refresh extension (right-click → Manage → Refresh)

### Performance issues
- Limit to 100-200 sellers for smooth scrolling
- For larger datasets, implement pagination in `popup.js`

---

## Next Steps

### Immediate
1. ✅ Run sync workflow
2. ✅ Load extension in Chrome
3. ✅ Test with sample data

### Short Term
1. Customize colors/styling for your brand
2. Add filters (by decision type, KPI thresholds)
3. Add export functionality

### Production
1. Move to backend API (instead of bundled JSON)
2. Add real-time updates
3. Add authentication
4. Publish to Chrome Web Store

---

## Production Deployment

When ready for production:

### Option 1: Local Server
```python
# Serve data from local/remote API
# Update fetch URL in popup.js:
fetch('http://localhost:5000/api/cards')
```

### Option 2: Scheduled Sync
```bash
# Cron job (every 6 hours)
0 */6 * * * cd /path && python extension_workflow.py --custom data.csv && python sync_extension.py
```

### Option 3: Chrome Web Store
1. Package extension as `.crx`
2. Submit manifest + privacy policy
3. Users auto-update via Chrome

---

## Files Reference

| File | Purpose |
|------|---------|
| `manifest.json` | Chrome extension config |
| `popup.html` | UI structure |
| `popup.css` | Styling & layout |
| `popup.js` | Logic & data binding |
| `sync_extension.py` | Copy generated data to bundle |
| `extension_workflow.py` | Generate web/cards.json |

---

## Support

- 🐛 Issues? Check [PRODUCTION_READY.md](../docs/PRODUCTION_READY.md)
- 📖 Need engine details? See [docs/QA_LAYER_V2_REFERENCE.md](../docs/QA_LAYER_V2_REFERENCE.md)
- 📊 Data format? See [EXTENSION_GUIDE.md](../EXTENSION_GUIDE.md)
