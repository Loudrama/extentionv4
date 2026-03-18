/* popup.js - Context-based architecture */

// DATA FLOW DOCUMENTATION:
// - The single source of truth for all seller/context data is appData.contexts (persisted in chrome.storage.local).
// - On first run (when appData.contexts is empty), bundled data/cards.json is loaded and used to seed appData.contexts.
// - After that, all UI and logic always read from appData.contexts only.
// - sellersData and filteredSellers are always derived from appData.contexts.
// - Bundled data is never shown directly in the UI after initial seeding.

const API_URL = '';
let sellersData = null;
let filteredSellers = [];
let extractedMetrics = null;
let appMode = "seller"; // "seller" shows active context, "portfolio" shows all contexts
let activeSeller = null; // refers to activeContextId
let appData = { activeContextId: null, contexts: {}, draftCapture: {} };

function normalizeAppDataShape(rawAppData) {
    const safeAppData = rawAppData && typeof rawAppData === 'object' ? rawAppData : {};
    const rawContexts = safeAppData.contexts;
    const contexts = rawContexts && typeof rawContexts === 'object' && !Array.isArray(rawContexts)
        ? rawContexts
        : {};
    const draftCapture = safeAppData.draftCapture && typeof safeAppData.draftCapture === 'object'
        ? safeAppData.draftCapture
        : {};
    const activeContextId = typeof safeAppData.activeContextId === 'string' ? safeAppData.activeContextId : null;

    return {
        activeContextId,
        contexts,
        draftCapture,
    };
}

function deriveSellersFromAppData() {
    const safeContexts = appData && appData.contexts && typeof appData.contexts === 'object'
        ? appData.contexts
        : {};
    const ctxArray = Object.values(safeContexts).map((ctx) => ({
        ...ctx,
        seller_id: ctx.id
    }));
    sellersData = { sellers: ctxArray };
    filteredSellers = sellersData.sellers || [];
    activeSeller = appData.activeContextId;
}

function getCaptureAnalysisApi() {
    return (typeof window !== 'undefined' && window.captureAnalysis) ? window.captureAnalysis : null;
}

function hideModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.add('hidden');
    modalEl.style.display = '';
}

function showModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.remove('hidden');
    modalEl.style.display = 'block';
}

function closeAllModals() {
    hideModal(document.getElementById('reviewModal'));
    hideModal(document.getElementById('warningModal'));
}

const elems = {
    sellersList: document.getElementById('sellersList'),
    detailPanel: document.getElementById('detailPanel'),
    detailContent: document.getElementById('detailContent'),
    searchInput: document.getElementById('searchInput'),
    backBtn: document.getElementById('backBtn'),
    refreshBtn: document.getElementById('refreshBtn'),
    statusText: document.getElementById('statusText'),
    sellerName: document.getElementById('sellerName'),
    // error elements
    errorPanel: document.getElementById('errorPanel'),
    errorMessage: document.getElementById('errorMessage'),
    retryBtn: document.getElementById('retryBtn'),
    // paste elements
    togglePasteBtn: document.getElementById('togglePasteBtn'),
    pasteSection: document.getElementById('pasteSection'),
    pasteInput: document.getElementById('pasteInput'),
    extractBtn: document.getElementById('extractBtn'),
    // modal elements
    reviewModal: document.getElementById('reviewModal'),
    reviewContent: document.getElementById('reviewContent'),
    warningModal: document.getElementById('warningModal'),
    warningContent: document.getElementById('warningContent'),
    // capture status elements
    captureStatusSection: document.getElementById('captureStatusSection'),
    captureStep1Status: document.getElementById('captureStep1Status'),
    captureStep2Status: document.getElementById('captureStep2Status'),
    captureStep3Status: document.getElementById('captureStep3Status'),
    refreshCaptureBtn: document.getElementById('refreshCaptureBtn'),
    analyzeDraftBtn: document.getElementById('analyzeDraftBtn'),
    analyzeDraftStatus: document.getElementById('analyzeDraftStatus'),
    // context/date selector
    createContextBtn: document.getElementById('createWorkspaceBtn'),
    weekStartInput: document.getElementById('weekStartInput'),
    weekEndInput: document.getElementById('weekEndInput'),
    setWeekBtn: document.getElementById('setWeekBtn'),
    currentWeekLabel: document.getElementById('currentWeekLabel'),
    weekStatusLine: document.getElementById('weekStatusLine'),
};

document.addEventListener('DOMContentLoaded', init);

async function init() {
    closeAllModals();
    await ensureAppDataSeeded();
    loadHistory();
    loadAppData();
    loadAppMode();
    attachEventHandlers();
    renderList();
    setSourceBadge('local storage');
}

// Ensures appData.contexts is seeded from bundle if empty
async function ensureAppDataSeeded() {
    return new Promise(async (resolve) => {
        chrome.storage.local.get(['appData'], async (res) => {
            const storedAppData = normalizeAppDataShape(res.appData);
            let needsSeed = false;
            if (Object.keys(storedAppData.contexts).length === 0) {
                needsSeed = true;
            }
            if (needsSeed) {
                try {
                    const { data } = await loadCardsData();
                    const bundledSellers = data && Array.isArray(data.sellers) ? data.sellers : [];
                    const contexts = {};
                    bundledSellers.forEach((ctx) => {
                        const id = ctx.id || ctx.seller_id || ('ctx_' + Date.now() + Math.random());
                        contexts[id] = { ...ctx, id };
                    });
                    const seeded = {
                        activeContextId: Object.keys(contexts)[0] || null,
                        contexts,
                        draftCapture: storedAppData.draftCapture || {}
                    };
                    chrome.storage.local.set({ appData: seeded }, resolve);
                } catch (error) {
                    console.error('Failed to seed appData from bundle:', error);
                    chrome.storage.local.set({ appData: storedAppData }, resolve);
                }
            } else {
                chrome.storage.local.set({ appData: storedAppData }, resolve);
                resolve();
            }
        });
    });
}

function loadHistory() {
    chrome.storage.local.get(['seller_history'], (result) => {
        window.sellerHistory = result.seller_history || [];
    });
}

function loadAppData() {
    return new Promise((resolve) => {
        chrome.storage.local.get(['appData', 'draftCapture'], (res) => {
            // Migrate old draftCapture key if it exists and appData doesn't have it
            if (!res.appData && res.draftCapture) {
                appData = {
                    activeContextId: null,
                    contexts: {},
                    draftCapture: res.draftCapture
                };
                chrome.storage.local.remove(['draftCapture']);
            } else {
                appData = normalizeAppDataShape(res.appData);
            }
            if ((!appData.activeContextId || !appData.contexts[appData.activeContextId]) && Object.keys(appData.contexts).length > 0) {
                appData.activeContextId = Object.keys(appData.contexts)[0];
                saveAppData();
            }
            console.log('Loaded appData:', appData);
            deriveSellersFromAppData();
            renderList();
            resolve(appData);
        });
    });
}

function saveAppData() {
    console.log('Saving appData:', appData);
    return new Promise((resolve) => {
        chrome.storage.local.set({ appData }, () => resolve());
    });
}

async function createContext() {
    const name = (prompt('Context name:') || '').trim();
    const country = (prompt('Country:') || '').trim();
    const product = (prompt('Product:') || '').trim();
    const currency = (prompt('Currency:') || '').trim();
    if (!name || !country || !product || !currency) {
        alert('Please complete name, country, product, and currency before creating a workspace.');
        return;
    }
    const id = 'ctx_' + Date.now();
    if (!appData.contexts || typeof appData.contexts !== 'object') {
        appData.contexts = {};
    }
    console.log('Creating new context with data:', { id, name, country, product, currency });
    appData.contexts[id] = {
        id,
        name,
        country,
        product,
        currency,
        weeks: []
    };
    appData.activeContextId = id;
    activeSeller = id;
    await saveAppData();
    await loadAppData();
    applyMode(appMode);
}

function selectContext(id) {
    appData.activeContextId = id;
    saveAppData();
    activeSeller = id;
    applyMode(appMode);
}

function loadAppMode() {
    chrome.storage.local.get(['appMode'], (result) => {
        appMode = result.appMode || "seller";
        applyMode(appMode);
    });
}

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
    } else if (mode === "portfolio") {
        sellerSection.classList.add('hidden');
        portfolioSection.classList.remove('hidden');
        elems.captureStatusSection.classList.add('hidden');
        showList();
    }
    // Update button active state
    document.getElementById('modeSellerBtn').classList.toggle('active', mode === "seller");
    document.getElementById('modePortfolioBtn').classList.toggle('active', mode === "portfolio");
}

function loadCaptureStatus() {
    chrome.storage.local.get(['appData'], (result) => {
        const safeAppData = normalizeAppDataShape(result.appData);
        const draft = safeAppData.draftCapture || {};
        updateCaptureStatusBadge(elems.captureStep1Status, draft.analyticsText);
        updateCaptureStatusBadge(elems.captureStep2Status, draft.businessText);
        updateCaptureStatusBadge(elems.captureStep3Status, draft.feesText);
        if (draft.week_start && draft.week_end) {
            elems.currentWeekLabel.textContent = `${draft.week_start} → ${draft.week_end}`;
            elems.weekStartInput.value = draft.week_start;
            elems.weekEndInput.value = draft.week_end;
            if (elems.weekStatusLine) {
                elems.weekStatusLine.textContent = `Capture target: ${draft.week_start} → ${draft.week_end}`;
            }
        } else {
            setDefaultCaptureWeekIfEmpty();
        }
        updateAnalyzeDraftButton();
    });
}

function updateCaptureStatusBadge(element, value) {
    if (value) {
        element.textContent = "Saved";
        element.classList.remove('not-saved');
        element.classList.add('saved');
    } else {
        element.textContent = "Not Saved";
        element.classList.remove('saved');
        element.classList.add('not-saved');
    }
}

function getDraftCapture() {
    return new Promise((resolve) => {
        chrome.storage.local.get(['appData'], (result) => {
            const safeAppData = normalizeAppDataShape(result.appData);
            const draft = safeAppData.draftCapture || {};
            resolve(draft);
        });
    });
}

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
    
    // Validate minimum required metrics for capture quality
    const requiredMetrics = ['shipped', 'delivered', 'returned', 'sales', 'total_income', 'total_expenses'];
    const missingMetrics = requiredMetrics.filter(m => metrics[m] === null || metrics[m] === undefined || metrics[m] === '');
    
    if (missingMetrics.length > 0) {
        showAnalyzeDraftStatus(`Missing required metrics: ${missingMetrics.join(', ')}. Please capture more text.`, 'error');
        return;
    }
    
    const captureApi = getCaptureAnalysisApi();
    if (!captureApi || typeof captureApi.analyzeCaptureMetrics !== 'function') {
        showAnalyzeDraftStatus('Capture analysis module is unavailable. Reload extension.', 'error');
        return;
    }

    const analysis = captureApi.analyzeCaptureMetrics(metrics);
    const engineMetrics = analysis.canonicalMetrics;
    const kpis = analysis.kpis;
    const decision = analysis.decision;
    const reason = analysis.reason;
    const confidence = analysis.confidence;
    const drivers = Array.isArray(analysis.drivers) ? analysis.drivers : [];
    const actions = Array.isArray(analysis.actions) ? analysis.actions : [];
    
    const week = {
        week_start: draft.week_start,
        week_end: draft.week_end,
        metrics: engineMetrics,
        kpis: kpis,
        decision: decision,
        confidence: confidence,
        reason: reason,
        drivers: drivers,
        actions: actions,
        qa: {
            qa_pass: analysis.hardIssues.length === 0 && !analysis.warnings.some(w => String(w).startsWith('expenses_mismatch:breakdown_sum > total_expenses')),
            qa_pass_for_decision_only: analysis.hardIssues.length === 0,
            qa_confidence_match: true,
            qa_decision_reason: reason,
            qa_low_volume: analysis.overridden
        },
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
    const context = (appData.contexts || {})[ctxId];
    if (context) {
        renderDetail({ ...context, seller_id: context.id });
    }
    updateAnalyzeDraftButton();
    loadCaptureStatus();
}

function showAnalyzeDraftStatus(message, type) {
    elems.analyzeDraftStatus.textContent = message;
    elems.analyzeDraftStatus.className = `analyze-draft-status ${type}`;
    if (type !== 'loading') {
        setTimeout(() => {
            elems.analyzeDraftStatus.textContent = '';
            elems.analyzeDraftStatus.className = 'analyze-draft-status';
        }, 5000);
    }
}

// loadData is now only used for seeding, not for UI

async function loadCardsData() {
    if (API_URL) {
        try {
            const resp = await fetch(API_URL);
            if (resp.ok) {
                const json = await resp.json();
                return { data: json, source: 'api' };
            }
        } catch (e) { /* fallback */ }
    }
    const resp = await fetch(chrome.runtime.getURL('data/cards.json'));
    if (!resp.ok) throw new Error('Failed to load local bundle');
    const json = await resp.json();
    return { data: json, source: 'local' };
}

/* Storage management helpers */

async function loadBundledCards() {
    try {
        const { data } = await loadCardsData();
        return data;
    } catch (error) {
        console.error('Failed to load bundled cards:', error);
        throw error;
    }
}

async function reloadSavedData() {
    return new Promise((resolve) => {
        chrome.storage.local.get(['appData'], (result) => {
            appData = normalizeAppDataShape(result.appData);
            if ((!appData.activeContextId || !appData.contexts[appData.activeContextId]) && Object.keys(appData.contexts).length > 0) {
                appData.activeContextId = Object.keys(appData.contexts)[0];
                saveAppData();
            }
            deriveSellersFromAppData();
            renderList();
            setSourceBadge('local storage');
            resolve(appData);
        });
    });
}

async function clearStorageAndReseed() {
    return new Promise((resolve) => {
        chrome.storage.local.clear(() => {
            console.log('[popup] clearStorageAndReseed: storage cleared, reseeding from bundle...');
            forceImportFromBundle()
                .then(() => {
                    showAnalyzeDraftStatus('Local data cleared and reseeded from bundled data.', 'success');
                    resolve();
                })
                .catch((error) => {
                    console.error('[popup] clearStorageAndReseed: failed after clear:', error);
                    showAnalyzeDraftStatus('Error: could not reseed from bundled data. Check console.', 'error');
                    resolve();
                });
        });
    });
}

async function forceImportFromBundle() {
    try {
        const bundledData = await loadBundledCards();
        const bundledSellers = bundledData && Array.isArray(bundledData.sellers) ? bundledData.sellers : [];

        // Build a completely fresh contexts object — no merge, no carry-over
        const freshContexts = {};
        bundledSellers.forEach((ctx) => {
            const id = ctx.id || ctx.seller_id || ('ctx_' + Date.now() + '_' + Math.random().toString(36).slice(2));
            freshContexts[id] = { ...ctx, id };
        });

        const importedIds = Object.keys(freshContexts);
        console.log('[popup] forceImportFromBundle: imported seller ids from bundle:', importedIds);

        // Hard replace — no old contexts, no stale sellers, no draft carry-over
        const replacement = {
            activeContextId: importedIds[0] || null,
            contexts: freshContexts,
            draftCapture: {}
        };

        await new Promise((resolve, reject) => {
            chrome.storage.local.set({ appData: replacement }, () => {
                if (chrome.runtime.lastError) {
                    reject(chrome.runtime.lastError);
                    return;
                }
                // Verify stored ids
                chrome.storage.local.get(['appData'], (result) => {
                    const storedIds = Object.keys((result.appData && result.appData.contexts) || {});
                    console.log('[popup] forceImportFromBundle: stored seller ids after save:', storedIds);
                    resolve();
                });
            });
        });

        // Update in-memory state from storage (single source of truth)
        await loadAppData();
        applyMode(appMode);
        renderList();
        setSourceBadge('bundled file');
        showAnalyzeDraftStatus('Reimported bundled data. Old sellers replaced.', 'success');
    } catch (error) {
        console.error('[popup] forceImportFromBundle: failed:', error);
        showAnalyzeDraftStatus('Error: could not import from bundled file. Check console.', 'error');
    }
}

function setSourceBadge(source) {
    const badge = document.getElementById('sourceBadge');
    if (badge) {
        badge.textContent = `Source: ${source}`;
        // Also store source hint in a data attribute for potential future use
        badge.dataset.source = source;
    }
}

/* helpers */

function confidenceClass(conf) {
    const c = (conf || '').toUpperCase();
    if (c === 'HIGH') return 'confidence-high';
    if (c === 'MEDIUM') return 'confidence-medium';
    if (c === 'LOW') return 'confidence-low';
    return '';
}

// helper to render boolean or missing value
function boolLabel(val) {
    if (val === true) return 'Yes';
    if (val === false) return 'No';
    return 'N/A';
}

function isValidNumericValue(value) {
    return typeof value === 'number' && !Number.isNaN(value) && Number.isFinite(value);
}

function formatKpiValue(value, kind, currency) {
    if (!isValidNumericValue(value)) {
        return 'N/A';
    }
    if (kind === 'percent') {
        return `${(value * 100).toFixed(1)}%`;
    }
    if (kind === 'currency') {
        const cur = currency || '$';
        return `${cur} ${value.toFixed(0)}`;
    }
    if (kind === 'number') {
        return value.toFixed(0);
    }
    return String(value);
}

function logKpiIssue(sellerId, metricName, value) {
    console.warn('Invalid KPI value in popup rendering', {
        seller_id: sellerId,
        metric: metricName,
        value,
    });
}

function createFallbackSellerCardElement(seller, error) {
    const safeSeller = seller || {};
    const decision = safeSeller.latest_decision || 'UNKNOWN';
    const decisionClass = getDecisionClass(decision);

    console.error('Failed to render seller card', {
        seller_id: safeSeller.seller_id || 'UNKNOWN',
        error: error && error.message ? error.message : error,
    });

    const card = document.createElement('div');
    card.className = `seller-card ${decisionClass}`;
    card.dataset.id = safeSeller.seller_id || '';

    const header = document.createElement('div');
    header.className = 'seller-card-header';

    const idSpan = document.createElement('span');
    idSpan.className = 'seller-id';
    idSpan.textContent = safeSeller.name || safeSeller.seller_id || 'Unknown seller';
    header.appendChild(idSpan);

    const badges = document.createElement('div');
    badges.className = 'badges';

    const decisionBadge = document.createElement('span');
    decisionBadge.className = `badge decision-badge ${decisionClass}`;
    decisionBadge.textContent = decision;
    badges.appendChild(decisionBadge);

    const issueBadge = document.createElement('span');
    issueBadge.className = 'badge data-issue-badge';
    issueBadge.textContent = 'Data issue';
    badges.appendChild(issueBadge);

    header.appendChild(badges);
    card.appendChild(header);

    return card;
}

function getQaSeverityWarningText(severity) {
    if (severity === 'warning') {
        return 'QA warning: financial reconciliation needs review.';
    }
    if (severity === 'hard') {
        return 'QA hard warning: trust the decision carefully until the data issue is reviewed.';
    }
    return '';
}

// show error panel and hide main UI
function showError(message) {
    elems.sellersList.classList.add('hidden');
    elems.detailPanel.classList.add('hidden');
    elems.errorMessage.textContent = message;
    elems.errorPanel.classList.remove('hidden');
}

function parseDateSafe(s) {
    const t = Date.parse(s);
    return isNaN(t) ? null : new Date(t);
}

function sortWeeks(weeks) {
    return weeks.slice().sort((a, b) => {
        const da = parseDateSafe(a.week_start);
        const db = parseDateSafe(b.week_start);
        if (da && db) return da - db;
        if (da) return -1;
        if (db) return 1;
        return 0;
    });
}

function getCurrentWeekRange() {
    const today = new Date();
    const day = today.getDay();
    const diffToMonday = day === 0 ? -6 : 1 - day;
    const monday = new Date(today);
    monday.setDate(today.getDate() + diffToMonday);
    monday.setHours(0, 0, 0, 0);

    const sunday = new Date(monday);
    sunday.setDate(monday.getDate() + 6);

    const toIso = (date) => {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const dayOfMonth = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${dayOfMonth}`;
    };

    return {
        week_start: toIso(monday),
        week_end: toIso(sunday)
    };
}

function setDefaultCaptureWeekIfEmpty() {
    const hasStart = !!elems.weekStartInput.value;
    const hasEnd = !!elems.weekEndInput.value;
    if (hasStart && hasEnd) {
        return;
    }

    const currentWeek = getCurrentWeekRange();
    if (!hasStart) elems.weekStartInput.value = currentWeek.week_start;
    if (!hasEnd) elems.weekEndInput.value = currentWeek.week_end;

    elems.currentWeekLabel.textContent = `${elems.weekStartInput.value} → ${elems.weekEndInput.value}`;
    if (elems.weekStatusLine) {
        elems.weekStatusLine.textContent = `Capture target: ${elems.weekStartInput.value} → ${elems.weekEndInput.value}`;
    }
}

function pctDiff(curr, prev) {
    if (curr == null || prev == null || prev === 0) return null;
    return ((curr - prev) / prev) * 100;
}

function trendClass(metric, diff) {
    if (diff === null) return 'trend-na';
    if (metric === 'rto_rate') {
        return diff <= 0 ? 'trend-good' : 'trend-bad';
    } else {
        return diff >= 0 ? 'trend-good' : 'trend-bad';
    }
}

function getDecisionClass(decision) {
    if (!decision) return 'unknown';
    const upper = decision.toUpperCase();
    if (upper === 'FIX FIRST') return 'fix-first';
    if (upper === 'SCALE') return 'scale';
    if (upper === 'OPTIMIZE') return 'optimize';
    return 'unknown';
}

/* rendering */

function renderList() {
    const container = elems.sellersList;
    container.innerHTML = '';
    if (!filteredSellers || filteredSellers.length === 0) {
        container.textContent = 'No sellers found';
        return;
    }
    filteredSellers.forEach(seller => {
        try {
            container.appendChild(createSellerCardElement(seller));
        } catch (err) {
            container.appendChild(createFallbackSellerCardElement(seller, err));
        }
    });
}

function createSellerCardElement(seller) {
    const decision = seller.latest_decision || 'UNKNOWN';
    const decisionClass = getDecisionClass(decision);
    const weeks = sortWeeks(seller.weeks || []);
    const lastWeek = weeks[weeks.length - 1] || {};
    const conf = lastWeek.confidence || seller.latest_confidence || '';
    const confCls = confidenceClass(conf);

    const card = document.createElement('div');
    card.className = `seller-card ${decisionClass}`;
    card.dataset.id = seller.seller_id;

    const header = document.createElement('div');
    header.className = 'seller-card-header';
    const idSpan = document.createElement('span');
    idSpan.className = 'seller-id';
    idSpan.textContent = seller.name || seller.seller_id;
    header.appendChild(idSpan);
    if (seller.country || seller.product || seller.currency) {
        const infoSpan = document.createElement('span');
        infoSpan.className = 'seller-info';
        infoSpan.textContent = [seller.country, seller.product, seller.currency].filter(Boolean).join(' / ');
        header.appendChild(infoSpan);
    }

    const badges = document.createElement('div');
    badges.className = 'badges';
    const decisionBadge = document.createElement('span');
    decisionBadge.className = `badge decision-badge ${decisionClass}`;
    decisionBadge.textContent = decision;
    badges.appendChild(decisionBadge);
    const confBadge = document.createElement('span');
    confBadge.className = `badge confidence-badge ${confCls}`;
    confBadge.textContent = conf || 'N/A';
    badges.appendChild(confBadge);
    header.appendChild(badges);

    card.appendChild(header);

    if (lastWeek.kpis) {
        const summary = document.createElement('div');
        summary.className = 'seller-summary';
        const metrics = [
            ['delivery_rate','Delivery Rate','percent'],
            ['rto_rate','RTO Rate','percent'],
            ['profit_margin','Margin','percent']
        ];
        metrics.forEach(([key,label,kind])=> {
            if (lastWeek.kpis[key] !== undefined) {
                const mini = document.createElement('div');
                mini.className = 'kpi-mini';
                const lab = document.createElement('div');
                lab.className = 'kpi-mini-label';
                lab.textContent = label;
                const val = document.createElement('div');
                val.className = 'kpi-mini-value';
                const rawValue = lastWeek.kpis[key];
                const formatted = formatKpiValue(rawValue, kind, seller.currency);
                if (formatted === 'N/A' && rawValue !== null && rawValue !== undefined) {
                    logKpiIssue(seller.seller_id, key, rawValue);
                }
                val.textContent = formatted;
                mini.appendChild(lab);
                mini.appendChild(val);
                summary.appendChild(mini);
            }
        });
        card.appendChild(summary);
    }
    return card;
}

function renderWeekSelector(weeks, selectedIndex) {
    let html = `<div class="saved-weeks-label">Saved weeks</div><select id="weekSelect" ${weeks.length === 0 ? 'disabled' : ''}>`;
    if (weeks.length === 0) {
        html += `<option value="">No saved weeks yet</option>`;
    } else {
        for (let i = weeks.length - 1; i >= 0; i--) {
            const w = weeks[i];
            const label = `${w.week_start || 'N/A'} → ${w.week_end || 'N/A'}`;
            html += `<option value="${i}" ${i === selectedIndex ? 'selected' : ''}>${label}</option>`;
        }
    }
    html += `</select>`;
    return html;
}

function populateQaDetails(container, qa) {
    container.innerHTML = '';
    const addRow = (label, value) => {
        const div = document.createElement('div');
        div.className = 'qa-detail-row';
        const lbl = document.createElement('span');
        lbl.className = 'qa-detail-label';
        lbl.textContent = label + ': ';
        const val = document.createElement('span');
        val.className = 'qa-detail-value';
        val.textContent = value;
        div.appendChild(lbl);
        div.appendChild(val);
        container.appendChild(div);
    };
    addRow('Financial severity', qa.qa_financial_severity || 'none');
    if (qa.qa_expense_gap_share != null) {
        addRow('Expense gap %', formatKpiValue(qa.qa_expense_gap_share, 'percent'));
    }
    addRow('Decision unique', boolLabel(qa.qa_decision_unique));
    addRow('Pass Decision', boolLabel(qa.qa_pass_for_decision_only));
    addRow('Pass Financials', boolLabel(qa.qa_pass_for_financials));
    addRow('Confidence expected', qa.qa_confidence_expected || 'N/A');
    addRow('Confidence match', boolLabel(qa.qa_confidence_match));

    if (qa.warnings && qa.warnings.length) {
        const section = document.createElement('div');
        section.className = 'qa-detail-section';
        const title = document.createElement('div');
        title.textContent = 'Warnings:';
        section.appendChild(title);
        const ul = document.createElement('ul');
        qa.warnings.forEach(w=>{ const li=document.createElement('li'); li.textContent=w; ul.appendChild(li);});
        section.appendChild(ul);
        container.appendChild(section);
    }
    if (qa.hard_issues && qa.hard_issues.length) {
        const section = document.createElement('div');
        section.className = 'qa-detail-section';
        const title = document.createElement('div');
        title.textContent = 'Hard issues:';
        section.appendChild(title);
        const ul = document.createElement('ul');
        qa.hard_issues.forEach(h=>{ const li=document.createElement('li'); li.textContent=h; ul.appendChild(li);});
        section.appendChild(ul);
        container.appendChild(section);
    }
}

function renderDetail(seller, idx) {
    try {
        const activeContextWeeks = appMode === 'seller' && appData.activeContextId && seller.seller_id === appData.activeContextId
            ? (((appData.contexts || {})[appData.activeContextId] || {}).weeks || [])
            : (seller.weeks || []);
        const weeks = sortWeeks(activeContextWeeks);
        if (weeks.length === 0) {
            elems.detailContent.innerHTML = `<div id="weekSelectorContainer">${renderWeekSelector([], 0)}</div><div class="empty">No weekly data available</div>`;
            elems.sellerName.textContent = seller.seller_id;
            showDetailPanel();
            return;
        }
        const selected = (idx != null ? idx : weeks.length - 1);
        let html = '';
        html += `<div id="weekSelectorContainer">${renderWeekSelector(weeks, selected)}</div>`;
        const week = weeks[selected];
        const prev = selected > 0 ? weeks[selected - 1] : null;
        const decision = week.decision || seller.latest_decision || 'UNKNOWN';
        const decisionClass = getDecisionClass(decision);
        const conf = week.confidence || seller.latest_confidence || '';
        const confCls = confidenceClass(conf);
        const shippedValue = week.metrics ? week.metrics.shipped : null;
        const sourceValue = week.source || seller.source || 'bundle';
        const qaSeverity = week.qa && week.qa.qa_financial_severity ? String(week.qa.qa_financial_severity).toLowerCase() : '';
        const qaWarningText = getQaSeverityWarningText(qaSeverity);

        // Declare variables for QA reason
        let showQaReason = false;
        let qaReason = '';

        html += `<div class="detail-section">`;
        html += `<div class="decision-display ${decisionClass}">`;
        html += `<div class="decision-label ${decisionClass}">${decision}</div>`;
        html += `<div class="detail-badges">`;
        html += `<span class="badge confidence-badge ${confCls}">Confidence: ${conf || 'N/A'}</span>`;
        html += `<span class="badge neutral-badge">Shipped: ${formatKpiValue(shippedValue, 'number')}</span>`;
        html += `<span class="badge neutral-badge">Source: ${sourceValue}</span>`;
        html += `</div>`;
        // placeholder for reason; fill after innerHTML to avoid injection
        html += `<div class="decision-reason"></div>`;
        if (qaWarningText) {
            html += `<div class="decision-inline-warning ${qaSeverity}">${qaWarningText}</div>`;
        }
        html += `</div>`;
        html += `</div>`;

        if (week.qa) {
            const qa = week.qa;
            const engineReason = week.reason || '';
            qaReason = qa.qa_decision_reason || '';
            showQaReason = qaReason && qaReason !== engineReason;
            html += `<div class="detail-section">`;
            html += `<div class="detail-section-title">QA</div>`;
            html += `<div class="qa-row">`;
            html += `<span class="qa-badge ${qa.qa_decision_matches_engine ? 'qa-ok' : 'qa-fail'}">QA Validated: ${qa.qa_decision_matches_engine ? 'Yes' : 'No'}</span>`;
            let sev = (qa.qa_financial_severity || 'none').toLowerCase();
            if (!['ok','warning','hard','none'].includes(sev)) sev = 'none';
            html += `<span class="qa-badge qa-severity-${sev}">Severity: ${sev}</span>`;
            html += `</div>`;
            if (showQaReason) {
                // placeholder container; populate later
                html += `<div id="qaReasonContainer" style="margin-top:8px; font-size:12px; color:#444;"></div>`;
            }
            html += `<button id="qaToggleBtn" class="qa-toggle-btn">Show QA details</button>`;
            html += `<div id="qaDetailsPanel" class="qa-details hidden"></div>`;
            html += `</div>`;
        }

        if (week.kpis) {
            html += `<div class="detail-section">`;
            html += `<div class="detail-section-title">Performance Metrics</div>`;
            html += `<div class="kpi-grid">`;
            const metrics = [
                { key: 'delivery_rate', label: 'Delivery Rate', kind: 'percent' },
                { key: 'rto_rate', label: 'RTO Rate', kind: 'percent' },
                { key: 'profit_margin', label: 'Profit Margin', kind: 'percent' },
                { key: 'aov', label: 'Average Order Value', kind: 'currency' }
            ];
            metrics.forEach(m => {
                if (week.kpis[m.key] !== undefined) {
                    const curr = week.kpis[m.key];
                    const prevVal = prev && prev.kpis ? prev.kpis[m.key] : null;
                    const diff = isValidNumericValue(curr) && isValidNumericValue(prevVal) ? pctDiff(curr, prevVal) : null;
                    const tclass = trendClass(m.key, diff);
                    const arrow = diff === null ? '' : (diff >= 0 ? '▲' : '▼');
                    const disp = diff === null ? 'N/A' : `${arrow}${Math.abs(diff).toFixed(1)}%`;
                    const formattedValue = formatKpiValue(curr, m.kind, seller.currency);
                    if (formattedValue === 'N/A' && curr !== null && curr !== undefined) {
                        logKpiIssue(seller.seller_id, m.key, curr);
                    }
                    html += `<div class="kpi-card">`;
                    html += `<div class="kpi-label">${m.label}</div>`;
                    html += `<div class="kpi-value">${formattedValue}</div>`;
                    if (m.key !== 'aov') {
                        html += `<span class="trend-badge ${tclass}">${disp}</span>`;
                    }
                    html += `</div>`;
                }
            });
            html += `</div></div>`;
        }

        if (week.drivers && week.drivers.length>0) {
            html += `<div class="detail-section"><div class="detail-section-title">Key Drivers</div><ul class="drivers-list"></ul></div>`;
        }

        if (week.actions && week.actions.length>0) {
            html += `<div class="detail-section"><div class="detail-section-title">Recommended Actions</div><ul class="actions-list"></ul></div>`;
        }

        if (weeks.length > 1) {
            html += `<div class="detail-section"><div class="detail-section-title">Weekly History</div><div class="weekly-history">`;
            const reversed = weeks.slice().reverse();
            for (let i=0;i<reversed.length;i++) {
                const w = reversed[i];
                const weekDecision = w.decision || 'UNKNOWN';
                const weekClass = getDecisionClass(weekDecision);
                const weekNum = weeks.length - i;
                html += `<div class="week-card"><div class="week-label">Week ${weekNum}</div><div class="week-decision ${weekClass}">${weekDecision}</div></div>`;
            }
            html += `</div></div>`;
        }

        elems.detailContent.innerHTML = html;
        elems.sellerName.textContent = seller.seller_id;

        // safely fill in dynamic strings that were placed as placeholders
        const reasonEl = elems.detailContent.querySelector('.decision-reason');
        if (reasonEl) reasonEl.textContent = week.reason || 'No reason provided';

        // drivers
        if (week.drivers && week.drivers.length > 0) {
            const list = elems.detailContent.querySelector('.drivers-list');
            if (list) {
                list.innerHTML = '';
                week.drivers.forEach(d => {
                    const li = document.createElement('li');
                    li.textContent = d;
                    list.appendChild(li);
                });
            }
        }
        // actions
        if (week.actions && week.actions.length > 0) {
            const list = elems.detailContent.querySelector('.actions-list');
            if (list) {
                list.innerHTML = '';
                week.actions.forEach(a => {
                    const li = document.createElement('li');
                    li.textContent = a;
                    list.appendChild(li);
                });
            }
        }
        // QA reason
        if (showQaReason) {
            const cont = elems.detailContent.querySelector('#qaReasonContainer');
            if (cont) cont.textContent = qaReason;
        }

        // reattach listener for selector
        const select = elems.detailContent.querySelector('#weekSelect');
        if (select && weeks.length > 0) {
            select.addEventListener('change', e => {
                const selectedIdx = Number(e.target.value);
                const selectedWeek = weeks[selectedIdx];
                if (selectedWeek && elems.weekStatusLine) {
                    elems.weekStatusLine.textContent = `Viewing saved week: ${selectedWeek.week_start || 'N/A'} → ${selectedWeek.week_end || 'N/A'}`;
                }
                renderDetail(seller, selectedIdx);
            });
        }

        const qaToggle = elems.detailContent.querySelector('#qaToggleBtn');
        const qaPanel = elems.detailContent.querySelector('#qaDetailsPanel');
        if (qaToggle && qaPanel && week.qa) {
            qaToggle.addEventListener('click', () => {
                // toggle returns true when the class is now present (panel hidden)
                const isHiddenNow = qaPanel.classList.toggle('hidden');
                qaToggle.textContent = isHiddenNow ? 'Show QA details' : 'Hide QA details';
            });
            populateQaDetails(qaPanel, week.qa);
        }

        showDetailPanel();
    } catch (err) {
        console.error('renderDetail error', err);
        elems.detailContent.innerHTML = `<div class="empty" style="color:red;">ERROR: ${err.message}</div>`;
        showDetailPanel();
    }
}

function showDetailPanel() {
    elems.sellersList.classList.add('hidden');
    elems.detailPanel.classList.remove('hidden');
}

function showList() {
    elems.sellersList.classList.remove('hidden');
    elems.detailPanel.classList.add('hidden');
}

// paste functionality functions
function togglePasteSection() {
    elems.pasteSection.classList.toggle('hidden');
}

function extractPasteData() {
    const text = elems.pasteInput.value;
    if (!text.trim()) {
        alert('Please paste some dashboard data first.');
        return;
    }
    const result = window.normalizeParsedMetrics
        ? window.normalizeParsedMetrics(parseDashboardText(text))
        : parseDashboardText(text);
    const hasData = Object.values(result).some(v => v !== null);
    if (!hasData) {
        alert('Could not detect metrics. Please check pasted text.');
        return;
    }
    const validation = validateMetrics(result);
    if (!validation.valid) {
        showWarningModal(validation.message);
        return;
    }
    extractedMetrics = result;
    showReviewModal(result);
}

function showReviewModal(metrics) {
    const content = `
        <h3>Extracted Metrics Preview</h3>
        <p>Shipped: ${metrics.shipped || 'Not detected'}</p>
        <p>Delivered: ${metrics.delivered || 'Not detected'}</p>
        <p>Returned: ${metrics.returned || 'Not detected'}</p>
        <p>Sales: ${metrics.sales || 'Not detected'}</p>
        <p>Total income: ${metrics.total_income || 'Not detected'}</p>
        <p>Total expenses: ${metrics.total_expenses || 'Not detected'}</p>
        <p>Shipping expenses: ${metrics.shipping_expenses || 'Not detected'}</p>
        <p>COD Charges: ${metrics.cod_operational_expenses || 'Not detected'}</p>
        <p>Product Cost: ${metrics.product_cost || 'Not detected'}</p>
        <button id="cancelBtn">Cancel</button>
        <button id="confirmBtn">Confirm & Analyze</button>
    `;
    elems.reviewContent.innerHTML = content;
    showModal(elems.reviewModal);
    document.getElementById('cancelBtn').addEventListener('click', () => {
        hideModal(elems.reviewModal);
    });
    document.getElementById('confirmBtn').addEventListener('click', () => {
        integratePastedData(metrics);
        hideModal(elems.reviewModal);
    });
}

function validateMetrics(metrics) {
    const canonicalMetrics = window.normalizeParsedMetrics
        ? window.normalizeParsedMetrics(metrics)
        : metrics;
    const requiredFields = ['shipped', 'delivered', 'returned', 'sales', 'total_income', 'total_expenses'];
    const labelMap = {
        shipped: 'shipped',
        delivered: 'delivered',
        returned: 'returned',
        sales: 'sales',
        total_income: 'total_income',
        total_expenses: 'total_expenses'
    };

    const missingFields = requiredFields.filter((field) => {
        const value = canonicalMetrics[field];
        return value === null || value === undefined || value === '' || Number.isNaN(Number(value));
    });
    if (missingFields.length > 0) {
        const aliasHints = missingFields.map((field) => {
            const aliases = (window.PASTE_FIELD_ALIASES && window.PASTE_FIELD_ALIASES[field]) || [field];
            return `${labelMap[field]} (accepted labels: ${aliases.join(', ')})`;
        });
        return {
            valid: false,
            message: `Missing or unrecognized required fields: ${aliasHints.join(' | ')}.`
        };
    }

    if ((canonicalMetrics.delivered || 0) + (canonicalMetrics.returned || 0) > (canonicalMetrics.shipped || 0)) {
        return {
            valid: false,
            message: 'Invalid funnel data: delivered + returned cannot be greater than shipped.'
        };
    }

    const breakdown = (canonicalMetrics.shipping_expenses || 0)
        + (canonicalMetrics.cod_operational_expenses || 0)
        + (canonicalMetrics.product_cost || 0);
    const totalExpenses = canonicalMetrics.total_expenses || 0;
    if (totalExpenses > 0) {
        const gap = Math.abs(breakdown - totalExpenses) / totalExpenses;
        if (gap > 0.2) {
            return {
                valid: false,
                message: 'Expense breakdown mismatch: shipping_expenses + cod_operational_expenses + product_cost does not align with total_expenses.'
            };
        }
    }

    return { valid: true };
}

function integratePastedData(metrics) {
    const canonicalMetrics = window.normalizeParsedMetrics
        ? window.normalizeParsedMetrics(metrics)
        : metrics;
    const validation = validateMetrics(canonicalMetrics);
    if (!validation.valid) {
        showWarningModal(validation.message);
        return;
    }
    const pastedSeller = {
        seller_id: "Pasted Data",
        shipped: canonicalMetrics.shipped,
        delivered: canonicalMetrics.delivered,
        returned: canonicalMetrics.returned,
        sales: canonicalMetrics.sales,
        total_income: canonicalMetrics.total_income,
        total_expenses: canonicalMetrics.total_expenses,
        shipping_expenses: canonicalMetrics.shipping_expenses,
        cod_operational_expenses: canonicalMetrics.cod_operational_expenses,
        product_cost: canonicalMetrics.product_cost,
        weeks: []
    };
    if (!sellersData) sellersData = { sellers: [] };
    if (!sellersData.sellers) sellersData.sellers = [];
    sellersData.sellers.unshift(pastedSeller);
    filteredSellers = sellersData.sellers;
    renderList();
    saveWeek(canonicalMetrics, pastedSeller); // analysisResult as the seller object for now
    if (appMode === "seller") {
        activeSeller = pastedSeller.seller_id;
        document.getElementById('activeSellerLabel').textContent = activeSeller;
        renderDetail(pastedSeller);
        showDetailPanel();
    }
}

function showWarningModal(message) {
    elems.warningContent.innerHTML = `<p>${message}</p><button id="warningOkBtn">OK</button>`;
    showModal(elems.warningModal);
    document.getElementById('warningOkBtn').addEventListener('click', () => {
        hideModal(elems.warningModal);
    });
}

function saveWeek(metrics, analysisResult) {
    const now = new Date();
    const dateStr = now.toISOString().split('T')[0];
    const week = {
        week_start: dateStr,
        week_end: dateStr,
        metrics: metrics,
        analysisResult: analysisResult
    };
    chrome.storage.local.get(['seller_history'], (result) => {
        const history = result.seller_history || [];
        history.push(week);
        chrome.storage.local.set({ seller_history: history });
    });
}

function attachEventHandlers() {
    elems.searchInput.addEventListener('input', onSearch);
    elems.backBtn.addEventListener('click', showList);
    elems.refreshBtn.addEventListener('click', async () => {
        await reloadSavedData();
        applyMode(appMode);
    });
    elems.sellersList.addEventListener('click', onSellerClick);
    elems.retryBtn.addEventListener('click', async () => {
        showError('Retrying...');
        try {
            await ensureAppDataSeeded();
            loadAppData();
            applyMode(appMode);
        } catch (e) {
            showError(e.message || 'Retry failed');
        }
    });
    // paste functionality
    elems.togglePasteBtn.addEventListener('click', togglePasteSection);
    elems.extractBtn.addEventListener('click', extractPasteData);
    // modal close functionality
    document.getElementById("closeModal").addEventListener("click", function() {
            hideModal(document.getElementById("reviewModal"));
    });
    window.addEventListener("click", function(event) {
            const reviewModal = document.getElementById("reviewModal");
            const warningModal = document.getElementById("warningModal");
            if (event.target === reviewModal) hideModal(reviewModal);
            if (event.target === warningModal) hideModal(warningModal);
    });
    window.addEventListener("keydown", function(event) {
      if (event.key === "Escape") {
        closeAllModals();
      }
    });
    // mode toggle
    document.getElementById('modeSellerBtn').addEventListener('click', () => {
        appMode = "seller";
        chrome.storage.local.set({ appMode: appMode });
        applyMode(appMode);
    });
    document.getElementById('modePortfolioBtn').addEventListener('click', () => {
        appMode = "portfolio";
        chrome.storage.local.set({ appMode: appMode });
        applyMode(appMode);
    });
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
        if (!start || !end) {
            if (elems.weekStatusLine) {
                elems.weekStatusLine.textContent = 'Please set both week start and week end.';
            }
            return;
        }
        if (end < start) {
            if (elems.weekStatusLine) {
                elems.weekStatusLine.textContent = 'Week end must be on or after week start.';
            }
            return;
        }
        if (!appData.draftCapture) appData.draftCapture = {};
        appData.draftCapture.week_start = start;
        appData.draftCapture.week_end = end;
        appData.draftCapture.contextId = appData.activeContextId;
        saveAppData();
        elems.currentWeekLabel.textContent = `${start} → ${end}`;
        if (elems.weekStatusLine) {
            elems.weekStatusLine.textContent = `Capture target: ${start} → ${end}`;
        }
        updateAnalyzeDraftButton();
    });
    // new storage management buttons
    const resetLocalBtn = document.getElementById('resetLocalBtn');
    if (resetLocalBtn) {
        resetLocalBtn.addEventListener('click', clearStorageAndReseed);
    }
    const reImportBundleBtn = document.getElementById('reImportBundleBtn');
    if (reImportBundleBtn) {
        reImportBundleBtn.addEventListener('click', forceImportFromBundle);
    }
}

function onSearch(e) {
    const q = e.target.value.toLowerCase();
    filteredSellers = (sellersData && sellersData.sellers || []).filter(s => {
        return (s.seller_id && s.seller_id.toLowerCase().includes(q)) ||
               (s.name && s.name.toLowerCase().includes(q));
    });
    renderList();
}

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

