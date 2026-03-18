# Context-Based Chrome Extension Architecture

## Overview
The extension has been refactored from a **workspace-based model** to a **context-based model** that supports multiple combinations of countries, products, and currencies. Each context can capture weekly data through a 3-step process and automatically analyzed using KPI-based decision logic.

---

## Data Model

### Primary Storage Key
Local storage uses a single key: **`appData`**

```javascript
{
  activeContextId: "ctx_1710345600000",
  contexts: {
    "ctx_1710345600000": {
      id: "ctx_1710345600000",
      name: "Qatar - Product A",
      country: "Qatar",           // optional
      product: "Product A",       // optional
      currency: "QAR",            // optional
      weeks: [
        {
          week_start: "2026-03-12",
          week_end: "2026-03-18",
          metrics: {
            shipped: 150, delivered: 145, returned: 5,
            revenue: 45000, income: 38000, expenses: 30000,
            shipping: 5000, cod_charges: 2000, product_cost: 20000
          },
          kpis: {
            delivery_rate: 0.9667,
            rto_rate: 0.0345,
            profit_margin: 0.1556,
            aov: 300
          },
          decision: "SCALE",
          confidence: "MEDIUM",
          reason: "SCALE with strong metrics",
          drivers: [],
          actions: [],
          qa: { qa_pass: true },
          source: "capture",
          createdAt: "2026-03-12T14:30:00.000Z"
        }
      ]
    }
  },
  draftCapture: {
    contextId: "ctx_...",
    week_start: "2026-03-12",
    week_end: "2026-03-18",
    analyticsText: "...",
    businessText: "...",
    feesText: "...",
    updatedAt: "2026-03-12T14:25:00.000Z"
  }
}
```

---

## UI Architecture

### Two Core Modes

#### 1. **Portfolio Tab** (Context List)
- Shows all contexts with search capability
- Displays context name, country, product, currency, latest decision
- Shows latest week's KPIs in mini cards
- Button: "Create Context" for adding new contexts

**Creation Form:**
- Context Name (required)
- Country (optional)
- Product (optional)
- Currency (optional)

#### 2. **Context Tab** (Single Context Detail)
- Displays active context with metadata: `"Name (Country / Product / Currency)"`
- **Weekly Date Selector (Required)**
  - `<input type="date" id="weekStartInput">`
  - `<input type="date" id="weekEndInput">`
  - Button: `id="setWeekBtn"` "Set Week"
  - Label: `id="currentWeekLabel"` shows selected date range

- **Weekly Data Capture Section**
  - Step 1 (Analytics) - badge shows: Saved / Not Saved
  - Step 2 (Business) - badge shows: Saved / Not Saved
  - Step 3 (Fees) - badge shows: Saved / Not Saved
  - Button: "Refresh Status" (re-reads storage)
  - Button: "Analyze Saved Data" (enabled only when all conditions met)
  - Status display: Success/error/loading messages

- **Weekly History & Dashboard**
  - Existing renderDetail() renders latest week with decision, confidence, reason
  - Displays KPIs, drivers, actions in expandable sections
  - QA layer if available

---

## Capture Flow

### Step 1-3: Context Menu Capture
When user right-clicks selected text on CodPartner dashboard:
1. Select text from Analytics page → Context Menu "Capture Analytics (Step 1)"
2. Background.js saves text to `appData.draftCapture.analyticsText`
3. Sets `appData.draftCapture.contextId = appData.activeContextId`
4. Sets `appData.draftCapture.updatedAt = now`
5. Repeat for Business page (Step 2) and Fees page (Step 3)

**background.js Flow:**
```javascript
chrome.contextMenus.onClicked.addListener((info) => {
  // Get appData or migrate from old draftCapture
  chrome.storage.local.get(['appData', 'draftCapture'], (result) => {
    appData = result.appData || { activeContextId: null, contexts: {}, draftCapture: {} };
    
    // Map Step ID to field name
    appData.draftCapture[fieldName] = selectedText;
    appData.draftCapture.contextId = appData.activeContextId;
    appData.draftCapture.updatedAt = new Date().toISOString();
    
    chrome.storage.local.set({ appData });
  });
});
```

---

## Analysis Pipeline

### Set Week Button
1. Validate both date inputs exist
2. Validate `week_end >= week_start`
3. Save to `appData.draftCapture.week_start` and `week_end`
4. Set `appData.draftCapture.contextId = activeContextId`
5. Update UI label
6. Re-enable/disable analyze button based on conditions

### Analyze Button Enabling Logic
Enabled **only when ALL** conditions are met:
- ✓ `appData.activeContextId` exists
- ✓ `appData.draftCapture.contextId === appData.activeContextId`
- ✓ `appData.draftCapture.week_start` is set
- ✓ `appData.draftCapture.week_end` is set
- ✓ `appData.draftCapture.analyticsText` is non-empty
- ✓ `appData.draftCapture.businessText` is non-empty
- ✓ `appData.draftCapture.feesText` is non-empty

### Analyze Saved Data (On Button Click)
1. **Combine texts:**
   ```
   combinedText = analyticsText + "\n" + businessText + "\n" + feesText
   ```

2. **Parse metrics:**
   ```javascript
   metrics = window.parseDashboardText(combinedText)
   ```
   Returns: `{ shipped, delivered, returned, sales, total_income, total_expenses, shipping_expenses, cod_operational_expenses, product_cost }`

3. **Validate all required metrics exist:**
   - If any missing: Display clear error message listing missing fields
   - Do not proceed with save

4. **Compute KPIs:**
   ```javascript
   kpis = {
     delivery_rate: delivered / shipped,
     rto_rate: returned / delivered,
     profit_margin: (income - expenses) / revenue,
     aov: revenue / shipped
   }
   ```

5. **Determine Decision (Simple Rule-Based):**
   ```javascript
   if (delivery_rate < 55% OR rto_rate >= 30% OR profit_margin < 10%)
     decision = "FIX FIRST"
   else if (profit_margin > 20% AND delivery_rate > 80%)
     decision = "SCALE"
   else
     decision = "OPTIMIZE"
   ```

6. **Create Week Entry:**
   ```javascript
   week = {
     week_start, week_end,
     metrics: {...engineMetrics},
     kpis: {...computed},
     decision, confidence, reason, drivers,
     actions: [],
     qa: { qa_pass: true },
     source: "capture",
     createdAt: ISO timestamp
   }
   ```

7. **Append to Context:**
   ```javascript
   appData.contexts[activeContextId].weeks.push(week)
   ```

8. **Clear Draft Texts (Keep Dates):**
   ```javascript
   appData.draftCapture.analyticsText = ''
   appData.draftCapture.businessText = ''
   appData.draftCapture.feesText = ''
   // week_start, week_end retained for re-capture
   ```

9. **Save & Render:**
   - Save `appData` to storage
   - Reload `appData` (triggers `renderList()`)
   - Call `renderDetail()` to display updated context
   - Update capture status badges
   - Show success message

---

## Backwards Compatibility

### Migration Shim
On first load in `loadAppData()`:
- If storage has old top-level `draftCapture` key and no `appData`:
  - Create `appData` structure
  - Migrate old `draftCapture` into `appData.draftCapture`
  - Delete old key
- If no contexts exist:
  - Auto-create default context: `"My Context"` (id: `ctx_${Date.now()}`)
  - Set as active

---

## UI Components

### HTML Elements (Reused, No Changes Needed)
```html
<!-- Portfolio Section -->
<div id="portfolioSection">
  <div class="workspace-controls">
    <button id="createWorkspaceBtn">Create Workspace</button>
  </div>
  <div id="sellersList" class="sellers-list"><!-- contexts render here --></div>
</div>

<!-- Context Section -->
<div id="sellerSection">
  <div id="detailPanel">
    <span id="activeSellerLabel"><!-- context label with metadata --></span>
    
    <div id="weekSelector" class="week-selector">
      <input type="date" id="weekStartInput">
      <input type="date" id="weekEndInput">
      <button id="setWeekBtn">Set Week</button>
      <div id="currentWeekLabel"></div>
    </div>
    
    <div id="captureStatusSection" class="capture-status">
      <span id="captureStep1Status" class="capture-badge">Not Saved</span>
      <span id="captureStep2Status" class="capture-badge">Not Saved</span>
      <span id="captureStep3Status" class="capture-badge">Not Saved</span>
      <button id="refreshCaptureBtn">Refresh Status</button>
      <button id="analyzeDraftBtn" disabled>Analyze Saved Data</button>
      <div id="analyzeDraftStatus"></div>
    </div>
  </div>
  
  <div id="detailContent"><!-- weekly dashboard renders here --></div>
</div>
```

### CSS Classes (Already Styled)
- `.capture-status` - Container
- `.capture-step` - Individual step row
- `.capture-badge` - Status badge
- `.week-selector` - Date input container
- `.analyze-draft-btn` - Button styling
- `.analyze-draft-status` - Result messages (`.success`, `.error`, `.loading`)

---

## Key Functions

### Data Management
- `loadAppData()` - Load from storage, migrate old data, create default context
- `saveAppData()` - Save appData to storage
- `createContext(name, country, product, currency)` - Create new context
- `selectContext(id)` - Switch active context

### UI State
- `applyMode(mode)` - Switch "seller" (detail) or "portfolio" (list) mode
- `loadCaptureStatus()` - Read draft capture status and update badges
- `updateAnalyzeDraftButton()` - Enable/disable analyze button based on conditions

### Analysis
- `analyzeDraft()` - Full capture → parse → validate → compute → store → render flow
- `getDraftCapture()` - Read draft from storage (Promise-based)

### Rendering (Unchanged)
- `renderList()` - Renders all contexts as cards (reuses createSellerCardElement)
- `renderDetail(context)` - Renders single context with weeks, KPIs, decision
- All existing detail renderers work as-is

---

## Event Flow: Complete User Journey

### 1. **First Load**
   - `init()` calls `loadAppData()`
   - No existing contexts → Create default context
   - Auto-activate default context
   - Load portfolio view

### 2. **Create Context**
   - Click "Create Context" button
   - Prompt for name, country, product, currency
   - Generate ID: `ctx_${Date.now()}`
   - Save to storage
   - Switch to context detail view

### 3. **Capture Data**
   - On CodPartner, select text from Analytics page
   - Right-click → "Capture Analytics (Step 1)"
   - background.js saves to `appData.draftCapture.analyticsText`
   - Repeat for Business (Step 2) and Fees (Step 3)
   - Capture status badges update to "Saved"

### 4. **Set Week**
   - Enter week start and end dates
   - Click "Set Week"
   - Dates saved to `appData.draftCapture.week_start/week_end`
   - "Analyze Saved Data" button becomes enabled

### 5. **Analyze & Store**
   - Click "Analyze Saved Data"
   - Parse combined text → extract metrics
   - Validate all required metrics present
   - Compute KPIs → apply decision rules
   - Create week entry with analysis
   - Append to context.weeks
   - Clear text fields (keep dates)
   - Render updated detail view
   - Show success message

### 6. **View Results**
   - Dashboard renders latest week with decision, confidence, reason
   - KPIs displayed in grid
   - Weekly history available (if multiple weeks)
   - Can click back to portfolio and switch contexts

---

## Files Modified

### 1. **extension/background.js** ✅
- Updated context menu handler to write to `appData.draftCapture`
- Added migration support for old `draftCapture` key
- Maintains backwards compatibility

### 2. **extension/js/popup.js** ✅
- Global state: Changed `activeWorkspaceId` → `activeContextId`, `workspaces` → `contexts`
- `loadAppData()` - Migrates old data, creates default context, converts to sellersData
- `createContext()`, `selectContext()` - New context management functions
- `applyMode()` - Updated to display context metadata in label
- `loadCaptureStatus()` - Reads from `appData.draftCapture`
- `updateAnalyzeDraftButton()` - Checks context matching and all required conditions
- `analyzeDraft()` - Complete analysis pipeline with KPI computation and simple decision logic
- Event handlers updated for new function names
- Removed old `refreshSellerView()` function

### 3. **extension/popup.html** ✅
- No changes needed (elements already present)
- Button ID "createWorkspaceBtn" kept for backwards compatibility

### 4. **extension/css/popup.css** ✅
- No changes needed (styles already present)

### 5. **extension/manifest.json** ✅
- No changes needed (already configured correctly)

---

## Testing Checklist

- [ ] **First Load:** App creates default context automatically
- [ ] **Create Context:** Can create context with name, country, product, currency
- [ ] **Portfolio List:** Shows all contexts with names, metadata, latest decision
- [ ] **Context Tab:** Shows active context with full metadata label
- [ ] **Date Selector:** Can set week dates, "Analyze" button disabled until valid
- [ ] **Capture:** Right-click context menu saves to correct `appData.draftCapture` fields
- [ ] **Status Badges:** Update when each step is captured
- [ ] **Analyze Button:** Enabled only when all 6 conditions met
- [ ] **Analysis:** Parses metrics, computes KPIs, determines decision correctly
- [ ] **Storage:** All data persists across reloads
- [ ] **Rendering:** Dashboard displays with decision, confidence, KPIs, drivers
- [ ] **Multiple Weeks:** Can capture multiple weeks, history displays correctly
- [ ] **Context Switching:** Selecting different context updates all UI elements
- [ ] **Migration:** Old storage format migrates to new format on load

---

## Notes

### Decision Logic
The current implementation uses simple threshold-based rules:
- **FIX FIRST:** If delivery_rate < 55% OR rto_rate ≥ 30% OR profit_margin < 10%
- **SCALE:** If profit_margin > 20% AND delivery_rate > 80%
- **OPTIMIZE:** Otherwise

For production, this could be replaced with a full call to the Python engine via API.

### KPI Calculations
```
delivery_rate = delivered / shipped
rto_rate = returned / delivered
profit_margin = (income - expenses) / revenue
aov = revenue / shipped
```

### Metrics Mapping
Parsed metrics from `parseDashboardText()` are mapped to engine metric names to ensure consistency across the system.

### Future Enhancements
1. Implement full Python engine analysis via backend API
2. Add context editing/deletion UI
3. Add export/import functionality for contexts
4. Add date range filtering in portfolio view
5. Add bulk capture from multiple pages at once
6. Add QA layer with detailed validation logic

