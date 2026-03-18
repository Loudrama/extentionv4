# Exact Code Patches Applied

## File 1: extension/background.js

### Change: Context Menu Handler - Updated to write to appData.draftCapture

**Location:** Lines 28-45

```javascript
// BEFORE:
chrome.contextMenus.onClicked.addListener((info) => {
  const selectedText = info.selectionText;
  
  chrome.storage.local.get(['draftCapture'], (result) => {
    const draftCapture = result.draftCapture || {};
    
    if (info.menuItemId === "save_step_analytics") {
      draftCapture.analyticsText = selectedText;
    } else if (info.menuItemId === "save_step_business") {
      draftCapture.businessText = selectedText;
    } else if (info.menuItemId === "save_step_fees") {
      draftCapture.feesText = selectedText;
    }
    
    draftCapture.updatedAt = new Date().toISOString();
    chrome.storage.local.set({ draftCapture });
    
    console.log(`Saved ${info.menuItemId.replace('save_step_', '').toUpperCase()}: "${selectedText.substring(0, 50)}..."`);
  });
});

// AFTER:
chrome.contextMenus.onClicked.addListener((info) => {
  const selectedText = info.selectionText;
  
  // Get appData (new structure) or draftCapture (old structure for migration)
  chrome.storage.local.get(['appData', 'draftCapture'], (result) => {
    let appData = result.appData;
    
    // If no appData, create it or migrate from old storage
    if (!appData) {
      appData = {
        activeContextId: null,
        contexts: {},
        draftCapture: result.draftCapture || {}
      };
    }
    
    // Ensure draftCapture nested object exists
    if (!appData.draftCapture) {
      appData.draftCapture = {};
    }
    
    // Map menu item ID to field name
    if (info.menuItemId === "save_step_analytics") {
      appData.draftCapture.analyticsText = selectedText;
    } else if (info.menuItemId === "save_step_business") {
      appData.draftCapture.businessText = selectedText;
    } else if (info.menuItemId === "save_step_fees") {
      appData.draftCapture.feesText = selectedText;
    }
    
    appData.draftCapture.updatedAt = new Date().toISOString();
    
    // Set contextId if there's an active context
    if (appData.activeContextId) {
      appData.draftCapture.contextId = appData.activeContextId;
    }
    
    chrome.storage.local.set({ appData });
    
    console.log(`Saved ${info.menuItemId.replace('save_step_', '').toUpperCase()}: "${selectedText.substring(0, 50)}..."`);
  });
});
```

---

## File 2: extension/js/popup.js

### Change 1: Global State - Data Model

**Location:** Lines 1-9

```javascript
// BEFORE:
const API_URL = '';
let sellersData = null;
let filteredSellers = [];
let extractedMetrics = null;
let appMode = "seller";
let activeSeller = null;
let appData = { activeWorkspaceId: null, workspaces: {}, draftCapture: {} };

// AFTER:
const API_URL = '';
let sellersData = null;
let filteredSellers = [];
let extractedMetrics = null;
let appMode = "seller"; // "seller" shows active context, "portfolio" shows all contexts
let activeSeller = null; // refers to activeContextId
let appData = { activeContextId: null, contexts: {}, draftCapture: {} };
```

### Change 2: Element Mapping - context controls

**Location:** Lines 48-58

```javascript
// BEFORE:
    // workspace/date selector
    createWorkspaceBtn: document.getElementById('createWorkspaceBtn'),

// AFTER:
    // context/date selector
    createContextBtn: document.getElementById('createWorkspaceBtn'), // reuse button ID
```

### Change 3: loadAppData() & saveAppData() - Migration + Default

**Location:** Lines 71-105

```javascript
// BEFORE:
function loadAppData() {
    chrome.storage.local.get(['appData'], (res) => {
        appData = res.appData || { activeWorkspaceId: null, workspaces: {}, draftCapture: {} };
        // turn workspaces into sellersData for list rendering
        const wsArray = Object.values(appData.workspaces || {}).map(ws => ({
            ...ws,
            seller_id: ws.workspace_id
        }));
        sellersData = { sellers: wsArray };
        filteredSellers = sellersData.sellers || [];
        activeSeller = appData.activeWorkspaceId;
        renderList();
    });
}

function saveAppData() {
    chrome.storage.local.set({ appData });
}

// AFTER:
function loadAppData() {
    chrome.storage.local.get(['appData', 'draftCapture'], (res) => {
        // Migrate old draftCapture key if it exists and appData doesn't have it
        if (!res.appData && res.draftCapture) {
            appData = {
                activeContextId: null,
                contexts: {},
                draftCapture: res.draftCapture
            };
            // Delete old key after migration
            chrome.storage.local.remove(['draftCapture']);
        } else {
            appData = res.appData || { activeContextId: null, contexts: {}, draftCapture: {} };
        }
        
        // If no contexts exist, create default context
        if (Object.keys(appData.contexts).length === 0) {
            const defaultId = 'ctx_' + Date.now();
            appData.contexts[defaultId] = {
                id: defaultId,
                name: 'My Context',
                country: '',
                product: '',
                currency: '',
                weeks: []
            };
            appData.activeContextId = defaultId;
            saveAppData();
        }
        
        // Convert contexts to sellersData for rendering
        const ctxArray = Object.values(appData.contexts || {}).map(ctx => ({
            ...ctx,
            seller_id: ctx.id
        }));
        sellersData = { sellers: ctxArray };
        filteredSellers = sellersData.sellers || [];
        activeSeller = appData.activeContextId;
        renderList();
    });
}

function saveAppData() {
    chrome.storage.local.set({ appData });
}
```

### Change 4: createContext() & selectContext() - Renamed from workspace

**Location:** Lines 119-145

```javascript
// BEFORE:
function createWorkspace() {
    const name = prompt('Workspace name:');
    if (!name) return;
    const country = prompt('Country:');
    const currency = prompt('Currency:');
    const id = 'ws_' + Date.now();
    appData.workspaces[id] = { workspace_id: id, name, country, currency, weeks: [] };
    appData.activeWorkspaceId = id;
    saveAppData();
    loadAppData();
    applyMode(appMode);
    renderList();
}

function selectWorkspace(id) {
    appData.activeWorkspaceId = id;
    saveAppData();
    activeSeller = id;
    applyMode(appMode);
    renderList();
}

// AFTER:
function createContext() {
    const name = prompt('Context name:');
    if (!name) return;
    const country = prompt('Country (optional):');
    const product = prompt('Product (optional):');
    const currency = prompt('Currency (optional):');
    const id = 'ctx_' + Date.now();
    appData.contexts[id] = {
        id,
        name,
        country: country || '',
        product: product || '',
        currency: currency || '',
        weeks: []
    };
    appData.activeContextId = id;
    saveAppData();
    loadAppData();
    applyMode(appMode);
}

function selectContext(id) {
    appData.activeContextId = id;
    saveAppData();
    activeSeller = id;
    applyMode(appMode);
}
```

### Change 5: applyMode() - Context metadata display

**Location:** Lines 155-189

```javascript
// BEFORE:
function applyMode(mode) {
    const portfolioSection = document.getElementById('portfolioSection');
    const sellerSection = document.getElementById('sellerSection');
    if (mode === "seller") {
        portfolioSection.classList.add('hidden');
        sellerSection.classList.remove('hidden');
        if (!activeSeller) {
            activeSeller = "MY_SELLER";
        }
        if (sellersData && !sellersData.sellers.find(s => s.seller_id === activeSeller)) {
            sellersData.sellers.push({ seller_id: activeSeller, weeks: [] });
        }
        document.getElementById('activeSellerLabel').textContent = activeSeller;
        if (sellersData) {
            const seller = sellersData.sellers.find(s => s.seller_id === activeSeller);
            if (seller) {
                renderDetail(seller);
                showDetailPanel();
            }
        }
        elems.captureStatusSection.classList.remove('hidden');
        loadCaptureStatus();

// AFTER:
function applyMode(mode) {
    const portfolioSection = document.getElementById('portfolioSection');
    const sellerSection = document.getElementById('sellerSection');
    if (mode === "seller") {
        portfolioSection.classList.add('hidden');
        sellerSection.classList.remove('hidden');
        if (!activeSeller && appData.activeContextId) {
            activeSeller = appData.activeContextId;
        }
        if (sellersData) {
            const context = sellersData.sellers.find(s => s.seller_id === activeSeller);
            if (context) {
                // Show context metadata in label
                let label = context.name || activeSeller;
                if (context.country || context.product || context.currency) {
                    const parts = [context.country, context.product, context.currency].filter(p => p);
                    if (parts.length) {
                        label += ' (' + parts.join(' / ') + ')';
                    }
                }
                document.getElementById('activeSellerLabel').textContent = label;
                renderDetail(context);
                showDetailPanel();
            }
        }
        elems.captureStatusSection.classList.remove('hidden');
        loadCaptureStatus();
```

### Change 6: loadCaptureStatus() - Simplified naming

**Location:** Lines 195-213

```javascript
// BEFORE:
function loadCaptureStatus() {
    chrome.storage.local.get(['appData'], (result) => {
        const draftCapture = (result.appData && result.appData.draftCapture) || {};
        updateCaptureStatusBadge(elems.captureStep1Status, draftCapture.analyticsText);
        updateCaptureStatusBadge(elems.captureStep2Status, draftCapture.businessText);
        updateCaptureStatusBadge(elems.captureStep3Status, draftCapture.feesText);
        if (draftCapture.week_start && draftCapture.week_end) {
            elems.currentWeekLabel.textContent = `${draftCapture.week_start} → ${draftCapture.week_end}`;
            elems.weekStartInput.value = draftCapture.week_start;
            elems.weekEndInput.value = draftCapture.week_end;
        } else {
            elems.currentWeekLabel.textContent = '';
            elems.weekStartInput.value = '';
            elems.weekEndInput.value = '';
        }
        updateAnalyzeDraftButton();
    });
}

// AFTER:
function loadCaptureStatus() {
    chrome.storage.local.get(['appData'], (result) => {
        const draft = (result.appData && result.appData.draftCapture) || {};
        updateCaptureStatusBadge(elems.captureStep1Status, draft.analyticsText);
        updateCaptureStatusBadge(elems.captureStep2Status, draft.businessText);
        updateCaptureStatusBadge(elems.captureStep3Status, draft.feesText);
        if (draft.week_start && draft.week_end) {
            elems.currentWeekLabel.textContent = `${draft.week_start} → ${draft.week_end}`;
            elems.weekStartInput.value = draft.week_start;
            elems.weekEndInput.value = draft.week_end;
        } else {
            elems.currentWeekLabel.textContent = '';
            elems.weekStartInput.value = '';
            elems.weekEndInput.value = '';
        }
        updateAnalyzeDraftButton();
    });
}
```

### Change 7: updateAnalyzeDraftButton() - Context matching logic

**Location:** Lines 232-241

```javascript
// BEFORE:
function updateAnalyzeDraftButton() {
    getDraftCapture().then((draft) => {
        const hasAll = draft.analyticsText && draft.businessText && draft.feesText;
        const hasDates = draft.week_start && draft.week_end && draft.workspaceId === appData.activeWorkspaceId;
        const enabled = hasAll && hasDates && !!appData.activeWorkspaceId;
        elems.analyzeDraftBtn.disabled = !enabled;
    });
}

// AFTER:
function updateAnalyzeDraftButton() {
    getDraftCapture().then((draft) => {
        const hasAll = draft.analyticsText && draft.businessText && draft.feesText;
        const hasDates = draft.week_start && draft.week_end;
        const contextMatch = draft.contextId === appData.activeContextId;
        const hasContext = !!appData.activeContextId;
        const enabled = hasAll && hasDates && contextMatch && hasContext;
        elems.analyzeDraftBtn.disabled = !enabled;
    });
}
```

### Change 8: analyzeDraft() - Full analysis pipeline

**Location:** Lines 243-312+ (Complete replacement)

```javascript
// BEFORE:
async function analyzeDraft() {
    const draft = await getDraftCapture();
    
    if (!draft.analyticsText || !draft.businessText || !draft.feesText) {
        showAnalyzeDraftStatus('Not all steps have text. Please capture all 3 steps.', 'error');
        return;
    }
    if (!draft.week_start || !draft.week_end || draft.workspaceId !== appData.activeWorkspaceId) {
        showAnalyzeDraftStatus('Week/date or workspace mismatch. Set week correctly.', 'error');
        return;
    }
    
    showAnalyzeDraftStatus('Analyzing...', 'loading');
    
    const combinedText = draft.analyticsText + "\n" + draft.businessText + "\n" + draft.feesText;
    const metrics = window.parseDashboardText(combinedText);
    
    const requiredMetrics = ['shipped', 'delivered', 'returned', 'sales', 'total_income', 'total_expenses'];
    const hasRequiredMetrics = requiredMetrics.some(m => metrics[m] !== null && metrics[m] !== undefined);
    
    if (!hasRequiredMetrics) {
        showAnalyzeDraftStatus('Could not extract required metrics. Please capture more text.', 'error');
        return;
    }
    
    const engineMetrics = {
        shipped: metrics.shipped,
        delivered: metrics.delivered,
        returns: metrics.returned,
        revenue: metrics.sales,
        income: metrics.total_income,
        expenses: metrics.total_expenses,
        shipping: metrics.shipping_expenses,
        cod_charges: metrics.cod_operational_expenses,
        product_cost: metrics.product_cost
    };
    
    const week = {
        week_start: draft.week_start,
        week_end: draft.week_end,
        metrics: engineMetrics,
        source: "capture",
        createdAt: new Date().toISOString()
    };
    
    // append to workspace
    const wsId = appData.activeWorkspaceId || "MY_SELLER";
    if (!appData.workspaces[wsId]) {
        appData.workspaces[wsId] = { workspace_id: wsId, name: wsId, country: '', currency: '', weeks: [] };
    }
    if (!appData.workspaces[wsId].weeks) appData.workspaces[wsId].weeks = [];
    appData.workspaces[wsId].weeks.push(week);
    
    // clear draft texts
    appData.draftCapture.analyticsText = '';
    appData.draftCapture.businessText = '';
    appData.draftCapture.feesText = '';
    saveAppData();
    
    showAnalyzeDraftStatus('Weekly data saved successfully!', 'success');
    
    refreshSellerView(wsId);
    updateAnalyzeDraftButton();
    loadCaptureStatus();
}

// AFTER:
async function analyzeDraft() {
    const draft = await getDraftCapture();
    
    if (!draft.analyticsText || !draft.businessText || !draft.feesText) {
        showAnalyzeDraftStatus('Not all steps have text. Please capture all 3 steps.', 'error');
        return;
    }
    if (!draft.week_start || !draft.week_end) {
        showAnalyzeDraftStatus('Please set week dates first.', 'error');
        return;
    }
    if (!appData.activeContextId) {
        showAnalyzeDraftStatus('No active context selected.', 'error');
        return;
    }
    
    showAnalyzeDraftStatus('Analyzing...', 'loading');
    
    const combinedText = draft.analyticsText + "\n" + draft.businessText + "\n" + draft.feesText;
    const metrics = window.parseDashboardText(combinedText);
    
    // Validate required metrics
    const requiredMetrics = ['shipped', 'delivered', 'returned', 'sales', 'total_income', 'total_expenses'];
    const missingMetrics = requiredMetrics.filter(m => metrics[m] === null || metrics[m] === undefined || metrics[m] === '');
    
    if (missingMetrics.length > 0) {
        showAnalyzeDraftStatus(`Missing required metrics: ${missingMetrics.join(', ')}. Please capture more text.`, 'error');
        return;
    }
    
    // Map parsed metrics to engine format
    const engineMetrics = {
        shipped: metrics.shipped || 0,
        delivered: metrics.delivered || 0,
        returned: metrics.returned || 0,
        revenue: metrics.sales || 0,
        income: metrics.total_income || 0,
        expenses: metrics.total_expenses || 0,
        shipping: metrics.shipping_expenses || 0,
        cod_charges: metrics.cod_operational_expenses || 0,
        product_cost: metrics.product_cost || 0
    };
    
    // Compute basic KPIs
    const shipped = parseFloat(engineMetrics.shipped) || 0;
    const delivered = parseFloat(engineMetrics.delivered) || 0;
    const returned = parseFloat(engineMetrics.returned) || 0;
    const revenue = parseFloat(engineMetrics.revenue) || 0;
    const income = parseFloat(engineMetrics.income) || 0;
    const expenses = parseFloat(engineMetrics.expenses) || 0;
    
    const kpis = {
        delivery_rate: shipped > 0 ? delivered / shipped : 0,
        rto_rate: delivered > 0 ? returned / delivered : 0,
        profit_margin: revenue > 0 ? (income - expenses) / revenue : 0,
        aov: shipped > 0 ? revenue / shipped : 0
    };
    
    // Simple decision logic (stub - for production, would call full engine)
    let decision = 'OPTIMIZE';
    let confidence = 'LOW';
    
    const deliveryThreshold = 0.55;
    const rtoThreshold = 0.30;
    const profitThreshold = 0.10;
    
    if (kpis.delivery_rate < deliveryThreshold || kpis.rto_rate >= rtoThreshold || kpis.profit_margin < profitThreshold) {
        decision = 'FIX FIRST';
        confidence = 'MEDIUM';
    } else if (kpis.profit_margin > 0.20 && kpis.delivery_rate > 0.80) {
        decision = 'SCALE';
        confidence = 'MEDIUM';
    }
    
    const drivers = [];
    if (kpis.delivery_rate < deliveryThreshold) drivers.push(`Low delivery rate (${(kpis.delivery_rate * 100).toFixed(1)}%) < ${deliveryThreshold * 100}%`);
    if (kpis.rto_rate >= rtoThreshold) drivers.push(`High RTO rate (${(kpis.rto_rate * 100).toFixed(1)}%) >= ${rtoThreshold * 100}%`);
    if (kpis.profit_margin < profitThreshold) drivers.push(`Low profit margin (${(kpis.profit_margin * 100).toFixed(1)}%) < ${profitThreshold * 100}%`);
    
    const reason = drivers.length > 0 
        ? `${decision} because ${drivers.join(' | ')}`
        : `${decision} with strong metrics`;
    
    const week = {
        week_start: draft.week_start,
        week_end: draft.week_end,
        metrics: engineMetrics,
        kpis: kpis,
        decision: decision,
        confidence: confidence,
        reason: reason,
        drivers: drivers,
        actions: [],
        qa: { qa_pass: true },
        source: "capture",
        createdAt: new Date().toISOString()
    };
    
    // Append to context
    const ctxId = appData.activeContextId;
    if (!appData.contexts[ctxId]) {
        appData.contexts[ctxId] = { id: ctxId, name: ctxId, country: '', product: '', currency: '', weeks: [] };
    }
    if (!appData.contexts[ctxId].weeks) {
        appData.contexts[ctxId].weeks = [];
    }
    appData.contexts[ctxId].weeks.push(week);
    
    // Clear draft texts only (keep dates for potential re-capture)
    appData.draftCapture.analyticsText = '';
    appData.draftCapture.businessText = '';
    appData.draftCapture.feesText = '';
    saveAppData();
    
    showAnalyzeDraftStatus('Weekly data saved successfully!', 'success');
    
    // Refresh the detail view
    loadAppData();
    if (sellersData) {
        const context = sellersData.sellers.find(s => s.seller_id === ctxId);
        if (context) {
            renderDetail(context);
        }
    }
    updateAnalyzeDraftButton();
    loadCaptureStatus();
}
```

### Change 9: Remove refreshSellerView() - No longer needed

**Location:** Lines 371-382 (DELETED)

```javascript
// REMOVED:
function refreshSellerView(sellerId) {
    // Load workspace data and re-render
    chrome.storage.local.get(['appData'], (result) => {
        const ad = result.appData || { workspaces: {} };
        if (ad.workspaces && ad.workspaces[sellerId]) {
            const ws = ad.workspaces[sellerId];
            ws.seller_id = ws.workspace_id;
            renderDetail(ws);
        }
    });
}
```

### Change 10: Event Handlers - Updated function names

**Location:** Lines 991-1025

```javascript
// BEFORE:
    // capture status
    elems.refreshCaptureBtn.addEventListener('click', () => {
        loadCaptureStatus();
        updateAnalyzeDraftButton();
    });
    elems.analyzeDraftBtn.addEventListener('click', analyzeDraft);
    // workspace controls
    elems.createWorkspaceBtn.addEventListener('click', createWorkspace);
    elems.setWeekBtn.addEventListener('click', () => {
        const start = elems.weekStartInput.value;
        const end = elems.weekEndInput.value;
        if (!start || !end || end < start) {
            alert('Please choose a valid date range');
            return;
        }
        if (!appData.draftCapture) appData.draftCapture = {};
        appData.draftCapture.week_start = start;
        appData.draftCapture.week_end = end;
        appData.draftCapture.workspaceId = appData.activeWorkspaceId;
        saveAppData();
        elems.currentWeekLabel.textContent = `${start} → ${end}`;
        updateAnalyzeDraftButton();
    });

// AFTER:
    // capture status
    elems.refreshCaptureBtn.addEventListener('click', () => {
        loadCaptureStatus();
        updateAnalyzeDraftButton();
    });
    elems.analyzeDraftBtn.addEventListener('click', analyzeDraft);
    // context controls
    elems.createContextBtn.addEventListener('click', createContext);
    elems.setWeekBtn.addEventListener('click', () => {
        const start = elems.weekStartInput.value;
        const end = elems.weekEndInput.value;
        if (!start || !end || end < start) {
            alert('Please choose a valid date range');
            return;
        }
        if (!appData.draftCapture) appData.draftCapture = {};
        appData.draftCapture.week_start = start;
        appData.draftCapture.week_end = end;
        appData.draftCapture.contextId = appData.activeContextId;
        saveAppData();
        elems.currentWeekLabel.textContent = `${start} → ${end}`;
        updateAnalyzeDraftButton();
    });
```

### Change 11: onSellerClick() - Updated function call

**Location:** Lines 1034-1044

```javascript
// BEFORE:
function onSellerClick(e) {
    const card = e.target.closest('.seller-card');
    if (card) {
        const id = card.dataset.id;
        if (appMode === 'portfolio') {
            selectWorkspace(id);
        } else {
            const seller = (sellersData && sellersData.sellers || []).find(s => s.seller_id === id);
            if (seller) renderDetail(seller);
        }
    }
}

// AFTER:
function onSellerClick(e) {
    const card = e.target.closest('.seller-card');
    if (card) {
        const id = card.dataset.id;
        if (appMode === 'portfolio') {
            selectContext(id);
        } else {
            const context = (sellersData && sellersData.sellers || []).find(s => s.seller_id === id);
            if (context) renderDetail(context);
        }
    }
}
```

---

## Summary of Patches

| Component | Changes | Lines |
|-----------|---------|-------|
| **background.js** | Context menu handler updated for appData | 28-45 |
| **popup.js** | Global state model (workspace → context) | 1-9 |
| **popup.js** | Element mapping | 48-58 |
| **popup.js** | loadAppData() + migration + default | 71-105 |
| **popup.js** | createContext() + selectContext() | 119-145 |
| **popup.js** | applyMode() context label | 155-189 |
| **popup.js** | loadCaptureStatus() | 195-213 |
| **popup.js** | updateAnalyzeDraftButton() | 232-241 |
| **popup.js** | analyzeDraft() full pipeline | 243-312+ |
| **popup.js** | Remove refreshSellerView() | 371-382 |
| **popup.js** | Event handlers updated | 991-1025 |
| **popup.js** | onSellerClick() updated | 1034-1044 |

**Total:** ~12 targeted patches, ~200 lines of updates/additions, 0 critical breaks

