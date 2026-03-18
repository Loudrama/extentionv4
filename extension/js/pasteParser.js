// extension/js/pasteParser.js

const PASTE_FIELD_ALIASES = {
    shipped: ["shipped", "orders shipped", "shipped orders"],
    delivered: ["delivered", "successful deliveries", "delivered orders"],
    returned: ["returned", "returns", "returned orders", "rto", "return to origin"],
    sales: ["sales", "revenue", "total revenue", "gross sales"],
    total_income: ["total income", "income", "net income", "total incomes"],
    total_expenses: ["total expenses", "expenses", "costs", "total expanses"],
    shipping_expenses: ["shipping expenses", "shipping fees", "shipping cost", "shipping costs"],
    cod_operational_expenses: ["cod operational expenses", "cod charges", "cod fees", "cod operational", "cod cost"],
    product_cost: ["product cost", "product costs", "cost of goods", "cogs"]
};

const PASTE_OBJECT_KEY_ALIASES = {
    returns: "returned",
    revenue: "sales",
    income: "total_income",
    expenses: "total_expenses",
    shipping: "shipping_expenses",
    shipping_cost: "shipping_expenses",
    shipping_fees: "shipping_expenses",
    cod_charges: "cod_operational_expenses",
    cod_fees: "cod_operational_expenses",
    cod_cost: "cod_operational_expenses"
};

function getEmptyParsedMetrics() {
    return {
        shipped: null,
        delivered: null,
        returned: null,
        sales: null,
        total_income: null,
        total_expenses: null,
        shipping_expenses: null,
        cod_operational_expenses: null,
        product_cost: null
    };
}

function normalizeParsedMetrics(rawMetrics) {
    const normalized = getEmptyParsedMetrics();
    const source = rawMetrics || {};

    Object.keys(source).forEach((key) => {
        const canonicalKey = PASTE_OBJECT_KEY_ALIASES[key] || key;
        if (Object.prototype.hasOwnProperty.call(normalized, canonicalKey) && normalized[canonicalKey] == null) {
            const value = source[key];
            normalized[canonicalKey] = value == null || value === '' ? null : Number(value);
        }
    });

    return normalized;
}

/**
 * Parses raw pasted dashboard text to extract key metrics.
 * @param {string} text - The raw text from dashboard paste.
 * @returns {object} - Object with canonical engine-aligned metric keys.
 */
function parseDashboardText(text) {
    const labelVariations = PASTE_FIELD_ALIASES;

    const result = getEmptyParsedMetrics();

    // Helper to extract number after a label
    function extractNumber(label) {
        const regex = new RegExp(`${label}\\s*[:\\-]?\\s*([\\d,]+(?:\\.\\d+)?)`, 'i');
        const match = text.match(regex);
        if (match) {
            const numStr = match[1].replace(/,/g, '');
            return parseFloat(numStr);
        }
        return null;
    }

    // Process each metric
    for (const metric in labelVariations) {
        for (const label of labelVariations[metric]) {
            const value = extractNumber(label);
            if (value !== null) {
                result[metric] = value;
                break; // Stop at first match for this metric
            }
        }
    }

    return normalizeParsedMetrics(result);
}

// Attach to global window object
window.parseDashboardText = parseDashboardText;
window.normalizeParsedMetrics = normalizeParsedMetrics;
window.PASTE_FIELD_ALIASES = PASTE_FIELD_ALIASES;