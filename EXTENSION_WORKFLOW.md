# 🚀 Complete Extension Development Workflow

## The Full Picture

```
Your Python Engine
       ↓ (generates)
web/cards.json
       ↓ (sync_extension.py)
extension/data/cards.json
       ↓ (bundle)
Chrome Extension
       ↓ (popup.js reads)
Seller List UI
       ↓ (user clicks)
Detailed View
```

---

## Step-by-Step Setup (First Time Only)

### Step 1: Generate Initial Data
```bash
python extension_workflow.py --sample
```
This creates: `web/cards.json` ✅

### Step 2: Sync to Extension
```bash
python sync_extension.py
```
This copies to: `extension/data/cards.json` ✅

### Step 3: Load in Chrome
1. Open `chrome://extensions/`
2. Toggle **Developer mode** (top right) 
3. Click **Load unpacked**
4. Select: `extension/` folder
5. Click the extension icon 🎉

**You should see 3 sellers (S001, S002, S003) with decisions and KPIs**

---

## Daily Development Workflow

Every time you want to refresh the data:

### Option A: Sample Data (Testing)
```bash
# 1. Generate from sample CSV
python extension_workflow.py --sample

# 2. Sync to extension
python sync_extension.py

# 3. Refresh in Chrome (Ctrl+Shift+R in popup)
```

### Option B: Custom Data (Your Own CSV)
```bash
# 1. Generate from your data
python extension_workflow.py --custom path/to/weekly_reports.csv

# 2. Sync to extension
python sync_extension.py

# 3. Refresh in Chrome
```

---

## What Each File Does

### Engine Files (Generate Data)
| File | Purpose |
|------|---------|
| `engine.py` | Core decision logic (1071 lines) |
| `extension_workflow.py` | Runs engine → exports to web/ |
| `export_for_extension.py` | Formats decision output for extension |

**Output**: `web/cards.json` (buyers' ready, extension-formatted)

### Extension Files (Display Data)
| File | Purpose |
|------|---------|
| `extension/manifest.json` | Chrome extension config |
| `extension/popup.html` | UI template |
| `extension/js/popup.js` | Load JSON + render sellers |
| `extension/css/popup.css` | Styling + colors |
| `extension/data/cards.json` | **BUNDLED DATA** (synced from web/) |

**Input**: `extension/data/cards.json` (from sync)
**Output**: Popup showing sellers

### Sync Bridge
| File | Purpose |
|------|---------|
| `sync_extension.py` | Copy `web/` → `extension/data/` |

---

## Extension UI Behavior

### List View (Default)
```
┌─────────────────────────────────┐
│ Search: [seller ID...]          │
├─────────────────────────────────┤
│ S001          SCALE (🟢)        │
│  Delivery: 98% | RTO: 2%        │
│  Margin: 25% | AOV: $150        │
├─────────────────────────────────┤
│ S002          FIX FIRST (🔴)    │
│  Delivery: 85% | RTO: 10%       │
│  Margin: 10% | AOV: $120        │
├─────────────────────────────────┤
│ S003          OPTIMIZE (🟡)     │
│  Delivery: 95% | RTO: 4%        │
│  Margin: 20% | AOV: $180        │
└─────────────────────────────────┘
```

### Detail View (Click Any Seller)
```
┌─────────────────────────────────┐
│ ← Back                      S001 │
├─────────────────────────────────┤
│ SCALE (Green Box)               │
│ "Delivery rate stable at 98%,   │
│  healthy margins..."            │
├─────────────────────────────────┤
│ PERFORMANCE METRICS             │
│ [Delivery: 98%] [RTO: 2%]       │
│ [Margin: 25%]   [AOV: $150]    │
├─────────────────────────────────┤
│ KEY DRIVERS                     │
│ 📊 Strong delivery performance  │
│ 📊 Improving order value        │
├─────────────────────────────────┤
│ RECOMMENDED ACTIONS             │
│ ✓ Expand seller support team    │
│ ✓ Increase inventory allocation │
├─────────────────────────────────┤
│ WEEKLY HISTORY                  │
│ [Week 1: SCALE] [Week 2: SCALE] │
│ [Week 3: SCALE] [Week 4: SCALE] │
└─────────────────────────────────┘
```

---

## Data Flow Example

### 1. Engine Generates Decision
```python
# engine.py processes: S001 weekly_reports.csv
{
    "seller_id": "S001",
    "delivery_rate": 0.98,  # 98%
    "rto_rate": 0.02,       # 2%
    "profit_margin": 0.25,  # 25%
    "aov": 150.00           # $150
}
↓
# Decision: "SCALE" (all metrics healthy)
```

### 2. Export Formats for Extension
```python
# export_for_extension.py converts to:
{
    "seller_id": "S001",
    "latest_decision": "SCALE",
    "weeks": [{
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
    }]
}
```

### 3. Sync to Extension
```bash
python sync_extension.py
# web/cards.json → extension/data/cards.json
```

### 4. Extension Loads & Renders
```javascript
// popup.js
fetch(chrome.runtime.getURL('data/cards.json'))
  .then(r => r.json())
  .then(data => {
    // Render sellers list with color-coded decisions
    // Show S001 with green "SCALE" badge
  });
```

---

## Customization Examples

### Example 1: Change Decision Colors
**File**: `extension/css/popup.css`

Find these sections:
```css
/* Red for FIX FIRST */
.decision-badge.fix-first {
    background: #ffebee;  /* Light red */
    color: #d32f2f;       /* Dark red */
}

/* Green for SCALE */
.decision-badge.scale {
    background: #e8f5e9;  /* Light green */
    color: #388e3c;       /* Dark green */
}
```

Change colors to match your brand! 🎨

### Example 2: Add a New Column
**File**: `extension/popup.html` (in seller card)

```html
<!-- Add KPI in the card grid -->
<div class="kpi-mini">
    <div class="kpi-mini-label">Ship Time</div>
    <div class="kpi-mini-value">2.5 days</div>
</div>
```

Then in `export_for_extension.py`, export that field from engine.

### Example 3: Filter by Decision Type
**File**: `extension/js/popup.js` (in handleSearch)

```javascript
function filterByDecision(decision) {
    filteredSellers = sellersData.sellers.filter(seller =>
        seller.latest_decision === decision.toUpperCase()
    );
    renderSellersList();
}

// Add buttons to HTML for quick filtering
// [FIX FIRST] [SCALE] [OPTIMIZE]
```

---

## Troubleshooting

### "No sellers found"
```bash
# 1. Check cards.json exists
ls extension/data/cards.json

# 2. If not, sync it
python sync_extension.py

# 3. If still empty, regenerate
python extension_workflow.py --sample
python sync_extension.py

# 4. Refresh extension (Ctrl+Shift+R)
```

### "Extension not loading"
```bash
# 1. Verify files exist
ls extension/manifest.json
ls extension/popup.html

# 2. Check console for errors
# Right-click extension → Inspect → Console tab

# 3. Look for JSON syntax errors
# Run: python -m json.tool extension/data/cards.json
```

### "Data not updating"
```bash
# 1. Regenerate
python extension_workflow.py --sample

# 2. Resync
python sync_extension.py

# 3. Hard refresh Chrome
# Right-click extension → Manage extensions → Refresh
```

---

## Git Configuration

**Commit these**:
```
extension/manifest.json
extension/popup.html
extension/css/popup.css
extension/js/popup.js
extension/data/.gitkeep
sync_extension.py
```

**Don't commit** (auto-generated):
```
extension/data/cards.json
web/cards.json
```

Your `.gitignore` should have:
```
web/*.json
extension/data/*.json
```

---

## Production Checklist

- [ ] Extension loads in Chrome (chrome://extensions/)
- [ ] Sample data shows 3 sellers
- [ ] Can search by seller ID
- [ ] Click seller → shows detail view
- [ ] All KPIs display correctly
- [ ] Styling looks good
- [ ] No errors in console (F12)

---

## Ready to Build?

```bash
# 1. Generate sample data
python extension_workflow.py --sample

# 2. Sync to extension
python sync_extension.py

# 3. Load in Chrome
# chrome://extensions/ → Load unpacked → select extension/

# 4. Click icon to open popup
# Test search, click sellers, view details

# 5. Start customizing!
# Edit popup.css for colors
# Edit popup.html for layout
# Edit popup.js for new features
```

**You're all set!** 🎉

See [EXTENSION_SETUP.md](EXTENSION_SETUP.md) for more details.
