# Quick Start: Testing the Context-Based Extension

## Prerequisites
- Chrome browser with extension loaded
- CodPartner dashboard access (or test data)

---

## Testing Workflow

### Step 1: Load Extension
1. Open Chrome DevTools (F12)
2. Go to `chrome://extensions/`
3. Enable "Developer mode" (top right)
4. Click "Load unpacked" → Select `extension/` folder
5. Open extension side panel (click icon or right-click → "Open side panel")

### Step 2: Verify Default Context
- Side panel opens to Portfolio view
- Should show: 1 context card labeled "My Context"
- Click on it → switches to Context view
- Should show: "Active Context: My Context"

### Step 3: Create New Context
1. Click "Create Context" button
2. Prompted for:
   - Context name: `e.g., "Qatar - Premium Products"`
   - Country: `e.g., "Qatar"` (optional - just press Enter)
   - Product: `e.g., "Electronics"` (optional)
   - Currency: `e.g., "QAR"` (optional)
3. Should auto-switch to new context view
4. Label should show: `"Qatar - Premium Products (Qatar / Electronics / QAR)"`
5. Return to Portfolio → see both contexts in list

### Step 4: Test Week Selector
1. In Context view, locate "Week start" and "Week end" date inputs
2. Enter dates: e.g., `2026-03-12` to `2026-03-18`
3. Click "Set Week" button
4. Should see label update: `"2026-03-12 → 2026-03-18"`
5. Check that "Analyze Saved Data" button is **STILL DISABLED** (no captures yet)

### Step 5: Test Capture Status
1. All 3 status badges should show: "Not Saved"
2. Click "Refresh Status" button
3. Badges should still show "Not Saved" (expected - no data captured yet)

### Step 6: Simulate Data Capture (Context Menu)
**Method A: Using CodPartner**
1. Navigate to CodPartner Analytics page
2. Select some text (e.g., table with shipped/delivered numbers)
3. Right-click → "Capture Analytics (Step 1)"
4. Status badge for Step 1 should change to "Saved"
5. Repeat for Business page (Step 2) and Fees page (Step 3)

**Method B: Manual Testing (Paste)**
1. In Portfolio view, click "Paste Data"
2. Paste sample dashboard text (can use demo data)
3. Click "Extract Metrics"
4. This should populate capture fields

### Step 7: Analyze Captured Data
1. After capturing all 3 steps, verify:
   - ✓ All status badges show "Saved"
   - ✓ Week dates are set
   - ✓ "Analyze Saved Data" button is **ENABLED**
2. Click "Analyze Saved Data"
3. Should see: "Analyzing..." message
4. After success: "Weekly data saved successfully!"
5. Status badges should reset to "Not Saved" (texts cleared)
6. Main dashboard should display:
   - Decision badge (FIX FIRST / SCALE / OPTIMIZE)
   - Confidence badge (MEDIUM / LOW / HIGH)
   - Reason: "... because ..."
   - KPIs: Delivery Rate, RTO Rate, Profit Margin, AOV

### Step 8: Test Multiple Contexts & Weeks
1. Return to Portfolio view
2. Create another context (e.g., "India - Standard Products")
3. Set different week dates
4. Capture data from different source (different numbers)
5. Analyze
6. Switch contexts → verify each shows its own weeks/decision
7. Back to Portfolio → both contexts show their latest decisions

### Step 9: Test Data Persistence
1. Close the side panel
2. Reopen side panel (should show same data)
3. Refresh page (data persists in localStorage)
4. Clear localStorage (`DevTools → Application → Local Storage → Clear all`)
5. Reopen side panel → should see default context again (migration works)

---

## Expected Results

### Portfolio View ✅
- Shows list of all contexts (cards)
- Each card has: name, (country / product / currency), latest decision badge, confidence badge
- Latest week KPIs displayed in mini cards
- Search works by context name/metadata
- Click context → switches to detail view

### Context View ✅
- Shows active context with full metadata label
- Week selector with date inputs and "Set Week" button
- 3 capture status badges (Saved / Not Saved)
- "Analyze Saved Data" button enabled only when all conditions met
- On analysis, new week entry added to dashboard view
- Dashboard shows decision, confidence, reason, KPIs

### Data Model ✅
- `appData` stored in localStorage with all contexts
- Each context has `weeks` array
- Each week has `metrics`, `kpis`, `decision`, `confidence`, `reason`, `drivers`
- `draftCapture` persists between sessions

---

## Common Issues & Troubleshooting

### Issue: "Analyze Saved Data" button disabled
**Check:**
- Are all 3 status badges showing "Saved"?
- Are week start and end dates both filled in?
- Is a context active (context ID in label)?
- DevTools → Application → Storage → Check `appData.draftCapture` has all fields

### Issue: Capture badges not updating
**Check:**
- Context menu items appear on right-click in CodPartner?
- Check browser console for errors (F12 → Console tab)
- Is `background.js` registered? (chrome://extensions/ → check "Service worker")

### Issue: Data lost after refresh
**Check:**
- Open DevTools → Application → Local Storage → Check `appData` key exists
- Is localStorage.clear() being called somewhere?
- Try manually adding data via DevTools Console:
  ```js
  chrome.storage.local.get(['appData'], console.log)
  ```

### Issue: No metrics extracted
**Check:**
- Did you select the correct text from CodPartner?
- Does the pasted text contain the metric labels that `parseDashboardText()` expects?
- Check `pasteParser.js` for expected field names and formats

---

## Sample Test Data

If needed, manually create a context with test week:

```javascript
// In DevTools Console:
chrome.storage.local.set({
  appData: {
    activeContextId: 'ctx_test',
    contexts: {
      'ctx_test': {
        id: 'ctx_test',
        name: 'Test Context',
        country: 'QAT',
        product: 'Test',
        currency: 'QAR',
        weeks: [{
          week_start: '2026-03-12',
          week_end: '2026-03-18',
          metrics: { shipped: 100, delivered: 95, returned: 3, revenue: 50000, income: 40000, expenses: 30000, shipping: 5000, cod_charges: 2000, product_cost: 15000 },
          kpis: { delivery_rate: 0.95, rto_rate: 0.0316, profit_margin: 0.2, aov: 500 },
          decision: 'SCALE',
          confidence: 'MEDIUM',
          reason: 'SCALE with strong metrics',
          drivers: [],
          actions: [],
          qa: { qa_pass: true },
          source: 'test',
          createdAt: new Date().toISOString()
        }]
      }
    },
    draftCapture: {}
  }
});
```

---

## Quick Debug Commands

```javascript
// Check current appData structure:
chrome.storage.local.get(['appData'], (r) => console.log(JSON.stringify(r.appData, null, 2)));

// Clear all storage:
chrome.storage.local.clear();

// Check background service worker:
chrome.runtime.getBackgroundPage(console.log); // Should show options & globals

// Simulate context menu capture:
chrome.storage.local.get(['appData'], (r) => {
  const ad = r.appData || { activeContextId: 'ctx_1', contexts: {}, draftCapture: {} };
  ad.draftCapture.analyticsText = "Shipped: 100, Delivered: 95";
  ad.draftCapture.contextId = ad.activeContextId;
  chrome.storage.local.set({ appData: ad });
});
```

---

## Sign-Off Checklist

- [ ] Extension loads without errors
- [ ] Default context created on first run
- [ ] Can create new contexts with all fields
- [ ] Context metadata displays correctly
- [ ] Date selector works and enables/disables analyze button
- [ ] Capture status badges update on context menu use
- [ ] Analysis completes and displays decision/KPIs
- [ ] Data persists across reloads
- [ ] Multiple contexts can coexist
- [ ] Old storage format migrates cleanly

