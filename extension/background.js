// background.js - Side Panel Manager + Context Menu

chrome.runtime.onInstalled.addListener(() => {
  // Enable side panel for all contexts
  chrome.sidePanel.setOptions({
    tabId: undefined,
    path: "popup.html",
    enabled: true
  }).catch(err => console.log("Side panel setup:", err));

  // Create context menu items for text capture
  chrome.contextMenus.create({
    id: "save_step_analytics",
    title: "Save selection as Step 1 (Analytics)",
    contexts: ["selection"]
  });

  chrome.contextMenus.create({
    id: "save_step_business",
    title: "Save selection as Step 2 (Business)",
    contexts: ["selection"]
  });

  chrome.contextMenus.create({
    id: "save_step_fees",
    title: "Save selection as Step 3 (Fees)",
    contexts: ["selection"]
  });
});

// Handle context menu clicks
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

// Handle extension icon click to open side panel
chrome.action.onClicked.addListener((tab) => {
  chrome.sidePanel.open({
    tabId: tab.id
  }).catch(err => console.log("Failed to open side panel:", err));
});
