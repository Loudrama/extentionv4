# What You Should See - Feature Display Guide

## Step 1: Open Extension Popup
You'll see a list of sellers with badges:
```
┌─────────────────────────────────────┐
│ Seller Performance        [Refresh]  │
│ Search: [            ]              │
├─────────────────────────────────────┤
│ ┌─ S1 — Latest Week v10 ──────────┐ │
│ │ Decision: FIX FIRST [MEDIUM]     │ │
│ └─────────────────────────────────┘ │
│ ┌─ S2 — Latest Week ───────────────┐ │
│ │ Decision: SCALE [MEDIUM]         │ │
│ └─────────────────────────────────┘ │
│ ┌─ S3 — Latest Week ───────────────┐ │
│ │ Decision: OPTIMIZE [HIGH]        │ │
│ └─────────────────────────────────┘ │
└─────────────────────────────────────┘
```

## Step 2: Click on S1 Card
You'll see the detail panel with **WEEK SELECTOR** at the top:
```
┌─ S1 (Detail View) ──────────────────────────┐
│ Week Selector (NEW!) ▼                       │
│ ┌────────────────────────────────────────┐ │
│ │ [2024-02-25 → 2024-03-03]  v           │ │
│ │  (dropdown with both week options)      │ │
│ └────────────────────────────────────────┘ │
│                                             │
│ FIX FIRST  (Confidence: MEDIUM)            │
│ Reason: FIX FIRST because rto_rate...     │
│                                             │
│ ─── QA ─────────────────────────────────── │
│ [✓] Decision Validated: Yes                │
│ [•] Unique: Yes                            │
│ [⚠] Severity: hard                         │
│ [✓] Pass Decision: Yes                     │
│ [✗] Pass Financials: No                    │
│ [Show QA details] (NEW!)                   │
│                                             │
│ ─── Performance Metrics ────────────────── │
│ ┌────┬────┬────┬────┐                       │
│ │Deliv│ RTO │Prof│ AOV│                     │
│ │56.8 │39.5 │22.5│52.8│                    │
│ │ %   │ %   │ %  │ $  │                     │
│ │▲1.7%│▼4.1%│▲2.4│▲3.1│  ← Trend Arrows!  │
│ └────┴────┴────┴────┘                       │
│                                             │
│ ─── Key Drivers ────────────────────────── │
│ • High RTO (returns) is the main...        │
│                                             │
│ ─── Recommended Actions ────────────────── │
│ • Reduce RTO by ~5 points                  │
│ • Reduce cost-to-serve waste ~10%          │
│                                             │
│ ─── Weekly History ─────────────────────── │
│ Week 2: FIX FIRST                          │
│ Week 1: OPTIMIZE                           │
│                                             │
└─[← Back]───────────────────────────────────┘
```

## What Each New Feature Does

### 1. Week Selector Dropdown ✅
- Located at the very top of detail panel
- Shows all available weeks for this seller in format: `YYYY-MM-DD → YYYY-MM-DD`
- Default selection is the latest week
- Click dropdown to view metrics from previous weeks
- Detail content updates when you select a different week

**Expected behavior:**
- Initial selection: "2024-03-04 → 2024-03-10" (latest)
- Can change to: "2024-02-25 → 2024-03-03" (previous)
- KPI values and trends update accordingly

### 2. Trend Indicators (▲/▼) ✅
- Visible in the "Performance Metrics" section
- Shows week-over-week percentage change
- **Green/Up Arrow (▲)** = Improvement for Delivery/Margin OR Reduction for RTO
- **Red/Down Arrow (▼)** = Decline for Delivery/Margin OR Increase for RTO
- **N/A** = Can't compare (oldest week or no previous data)

**Current data showing:**
- Delivery Rate: ▲1.7% (improved from 55.12% to 56.80%)
- RTO Rate: ▼4.1% (improved from 41.15% to 39.52%)
- Profit Margin: ▲2.4% (improved from 20.54% to 22.54%)
- AOV: ▲3.1% (improved from $49.75 to $52.82)

### 3. QA Details Expandable Section ✅
- Located in the QA section below the status badges
- Button labeled "Show QA details" (or "Hide QA details" when expanded)
- Click button to toggle visibility of additional QA information
- Expanded panel shows:
  - **Warnings:** Any QA-specific warnings
  - **Hard Issues:** Severe QA problems found
  - **Expense Gap %:** Financial discrepancy percentage
  - **Decision Reason:** Why QA made this decision

**Initial state:** Collapsed (user sees only summary badges)
**After clicking "Show QA details":**
- Panel expands below the button
- Shows detailed QA findings
- Button text changes to "Hide QA details"

### 4. Latest Week Date ✅
- Displayed in the week selector dropdown
- Also stored in JSON as `latest_week_start` and `latest_week_end`
- Latest week is pre-selected when you first open a seller's detail

## Testing Checklist

Run through this to confirm everything works:

- [ ] Extension loads without errors
- [ ] Click S1 seller card → detail panel opens
- [ ] **Week Selector** visible at top with dropdown control
  - [ ] Shows "2024-02-25 → 2024-03-03" option
  - [ ] Shows "2024-03-04 → 2024-03-10" option (pre-selected)
  - [ ] Can click dropdown and change weeks
  - [ ] Metrics update when you select different week
  
- [ ] **Trend Arrows** visible in Performance Metrics
  - [ ] ▲1.7% shown for Delivery Rate
  - [ ] ▼4.1% shown for RTO Rate  
  - [ ] ▲2.4% shown for Profit Margin
  - [ ] Arrows are colored (green for good, red for bad)
  
- [ ] **QA Details Toggle** visible in QA section
  - [ ] Shows "Show QA details" button
  - [ ] Can click button to expand panel
  - [ ] Button text changes to "Hide QA details"
  - [ ] Can click again to collapse
  
- [ ] **Back Button** works
  - [ ] Click "← Back" returns to seller list
  - [ ] List shows all sellers again

## If Features Don't Display

**Week Selector not showing?**
- Check: Does seller have multiple weeks in data?
- Solution: If only 1 week, selector won't show (by design)

**Trend Arrows not showing?**
- Check: Is the current week the first week? (Can't compare to previous)
- Solution: Switch to a later week using the selector
- Check: Are KPI values numbers? (Not null/undefined)

**QA Details button missing?**
- Check: Does the week have a `qa` object in the data?
- Check: Browser console (F12 → Console tab) for errors

**All blank/white screen?**
- Check: Browser console (F12 → Console) for errors
- Check: extension/data/cards.json is valid JSON
- Try: Reload extension (Ctrl+Shift+R in popup)

## Browser DevTools Tips

To debug, press **F12** in the popup:
1. Go to **Console** tab
2. Look for `renderSellerDetail for S1 week index 1` logs
3. Look for any red ERROR messages
4. Check if onClick events fire when clicking dropdown/buttons

Common logs you should see:
```
loadCardsData
refreshData called  
showDetail called with S1
renderSellerDetail for S1 week index 1
populateQaDetails
```

If you don't see these, the JavaScript isn't running.

