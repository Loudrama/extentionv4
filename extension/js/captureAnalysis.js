function toNullableNumber(value) {
    if (value === null || value === undefined || value === '') {
        return null;
    }
    const num = Number(value);
    return Number.isNaN(num) ? null : num;
}

const CAPTURE_CANONICAL_METRICS = [
    'shipped',
    'delivered',
    'returned',
    'sales',
    'total_income',
    'total_expenses',
    'shipping_expenses',
    'cod_operational_expenses',
    'product_cost'
];

function toCanonicalCaptureMetrics(rawMetrics) {
    const source = rawMetrics || {};
    const canonical = {};
    CAPTURE_CANONICAL_METRICS.forEach((key) => {
        canonical[key] = toNullableNumber(source[key]);
    });
    return canonical;
}

function safeDivCapture(a, b) {
    if (a === null || a === undefined || b === null || b === undefined) {
        return null;
    }
    if (b === 0 || Number.isNaN(b)) {
        return null;
    }
    return a / b;
}

function computeCaptureKpis(canonicalMetrics) {
    const denomOutcomes = (canonicalMetrics.delivered || 0) + (canonicalMetrics.returned || 0);
    const profit = (canonicalMetrics.total_income || 0) - (canonicalMetrics.total_expenses || 0);

    return {
        delivery_rate: safeDivCapture(canonicalMetrics.delivered, canonicalMetrics.shipped),
        rto_rate: safeDivCapture(canonicalMetrics.returned, denomOutcomes),
        return_on_shipped: safeDivCapture(canonicalMetrics.returned, canonicalMetrics.shipped),
        aov: safeDivCapture(canonicalMetrics.sales, canonicalMetrics.delivered),
        profit_margin: safeDivCapture(profit, canonicalMetrics.total_income),
        profit_per_delivered: safeDivCapture(profit, canonicalMetrics.delivered),
        shipping_share: safeDivCapture(canonicalMetrics.shipping_expenses, canonicalMetrics.total_expenses),
        cod_share: safeDivCapture(canonicalMetrics.cod_operational_expenses, canonicalMetrics.total_expenses),
        product_share: safeDivCapture(canonicalMetrics.product_cost, canonicalMetrics.total_expenses)
    };
}

function evaluateCaptureTriggers(kpis) {
    const rto = kpis.rto_rate;
    const dr = kpis.delivery_rate;
    const pm = kpis.profit_margin;

    const missing = rto === null || dr === null || pm === null;

    const rtoFix = rto !== null && rto >= 0.30;
    const drFix = dr !== null && dr < 0.55;
    const pmFix = pm !== null && pm < 0.10;
    const fixFirst = missing || rtoFix || drFix || pmFix;

    const rtoScale = rto !== null && rto < 0.15;
    const drScale = dr !== null && dr >= 0.70;
    const pmScale = pm !== null && pm >= 0.15;
    const scale = (!missing) && rtoScale && drScale && pmScale;

    const optimize = !(fixFirst || scale);
    return { fixFirst, scale, optimize };
}

function captureDecisionState(kpis) {
    const triggers = evaluateCaptureTriggers(kpis);
    if (triggers.fixFirst) return 'FIX FIRST';
    if (triggers.scale) return 'SCALE';
    return 'OPTIMIZE';
}

function computeCaptureDecisionReason(kpis, state) {
    const rto = kpis.rto_rate;
    const dr = kpis.delivery_rate;
    const pm = kpis.profit_margin;

    if (state === 'FIX FIRST') {
        const triggers = [];
        if (rto === null) triggers.push('missing:rto_rate');
        if (dr === null) triggers.push('missing:delivery_rate');
        if (pm === null) triggers.push('missing:profit_margin');
        if (rto !== null && rto >= 0.30) triggers.push(`rto_rate(${(rto * 100).toFixed(1)}%)>=30%`);
        if (dr !== null && dr < 0.55) triggers.push(`delivery_rate(${(dr * 100).toFixed(1)}%)<55%`);
        if (pm !== null && pm < 0.10) triggers.push(`profit_margin(${(pm * 100).toFixed(1)}%)<10%`);
        return `FIX FIRST because ${triggers.length > 0 ? triggers.join(' | ') : 'issues detected'}`;
    }

    if (state === 'SCALE') {
        const conds = [];
        if (rto !== null) conds.push(`rto_rate(${(rto * 100).toFixed(1)}%)<15%`);
        if (dr !== null) conds.push(`delivery_rate(${(dr * 100).toFixed(1)}%)>=70%`);
        if (pm !== null) conds.push(`profit_margin(${(pm * 100).toFixed(1)}%)>=15%`);
        return `SCALE because all conditions met: ${conds.join(' & ')}`;
    }

    const unmet = [];
    if (rto === null) unmet.push('rto_rate(missing)');
    else if (rto >= 0.15) unmet.push(`rto_rate(${(rto * 100).toFixed(1)}%)>=15%`);
    if (dr === null) unmet.push('delivery_rate(missing)');
    else if (dr < 0.70) unmet.push(`delivery_rate(${(dr * 100).toFixed(1)}%)<70%`);
    if (pm === null) unmet.push('profit_margin(missing)');
    else if (pm < 0.15) unmet.push(`profit_margin(${(pm * 100).toFixed(1)}%)<15%`);
    if (unmet.length > 0) {
        return `OPTIMIZE because not all SCALE conditions met: ${unmet[0]}`;
    }
    return 'OPTIMIZE (mixed signals or stable performance)';
}

function validateCaptureForConfidence(canonicalMetrics) {
    const hardIssues = [];
    const warnings = [];

    CAPTURE_CANONICAL_METRICS.forEach((key) => {
        const value = canonicalMetrics[key];
        if (value === null) {
            hardIssues.push(`missing:${key}`);
            return;
        }
        if (Number.isNaN(value)) {
            hardIssues.push(`nan:${key}`);
            return;
        }
        if (value < 0) {
            hardIssues.push(`negative:${key}`);
        }
    });

    const shipped = canonicalMetrics.shipped;
    const delivered = canonicalMetrics.delivered;
    const returned = canonicalMetrics.returned;
    if (shipped !== null && delivered !== null && returned !== null) {
        if (delivered + returned > shipped + 1e-6) {
            hardIssues.push('inconsistent:delivered+returned>shipped');
        }
        if (shipped < 100) {
            warnings.push('low_volume:shipped<100');
        }
    }

    const totalExpenses = canonicalMetrics.total_expenses;
    const shipping = canonicalMetrics.shipping_expenses;
    const cod = canonicalMetrics.cod_operational_expenses;
    const product = canonicalMetrics.product_cost;
    if (totalExpenses !== null && shipping !== null && cod !== null && product !== null) {
        const breakdownSum = shipping + cod + product;
        if (totalExpenses + 1e-6 < breakdownSum) {
            warnings.push('expenses_mismatch:breakdown_sum > total_expenses (incomplete/inconsistent data)');
        } else if (breakdownSum + 1e-6 < totalExpenses) {
            const gapPct = totalExpenses > 0 ? (100.0 * (totalExpenses - breakdownSum) / totalExpenses) : 0;
            warnings.push(`expenses_mismatch:breakdown_sum < total_expenses (other/unmapped costs ~${gapPct.toFixed(1)}%)`);
        }
    }

    return { hardIssues, warnings };
}

function confidenceFromIssues(hardIssues, warnings) {
    if (hardIssues.length > 0) return 'LOW';
    if (warnings.some((w) => w.indexOf('low_volume') === 0)) return 'LOW';
    if (warnings.length > 0) return 'MEDIUM';
    return 'HIGH';
}

function applyLowVolumeOverrideCapture(state, warnings) {
    const lowVolume = warnings.some((w) => w.indexOf('low_volume') === 0);
    if (state === 'SCALE' && lowVolume) {
        return { state: 'OPTIMIZE', overridden: true };
    }
    return { state, overridden: false };
}

function deriveCaptureDrivers(kpis, decision, overridden) {
    const drivers = [];
    const rto = kpis.rto_rate;
    const dr = kpis.delivery_rate;
    const pm = kpis.profit_margin;

    if (overridden) {
        drivers.push('Low volume (<100 shipped): scaling is deferred until we have a larger sample');
    }

    if (decision === 'FIX FIRST') {
        if (rto === null) drivers.push('Missing rto_rate');
        else if (rto >= 0.30) drivers.push(`High RTO (${(rto * 100).toFixed(1)}%)`);
        if (dr === null) drivers.push('Missing delivery_rate');
        else if (dr < 0.55) drivers.push(`Low delivery rate (${(dr * 100).toFixed(1)}%)`);
        if (pm === null) drivers.push('Missing profit_margin');
        else if (pm < 0.10) drivers.push(`Low profit margin (${(pm * 100).toFixed(1)}%)`);
    } else if (decision === 'SCALE') {
        drivers.push('All SCALE thresholds are met');
    } else {
        drivers.push('Not all SCALE thresholds are met');
    }

    return drivers;
}

function deriveCaptureActions(decision, overridden) {
    if (overridden) {
        return [
            'Collect additional weeks until shipped volume is at least 100 before scaling.'
        ];
    }
    if (decision === 'FIX FIRST') {
        return [
            'Investigate primary KPI leak (RTO, delivery, or margin) and apply corrective actions before growth.'
        ];
    }
    if (decision === 'SCALE') {
        return [
            'Scale gradually while monitoring RTO, delivery rate, and profit margin weekly.'
        ];
    }
    return [
        'Optimize operations and pricing to close the gap to SCALE thresholds.'
    ];
}

function analyzeCaptureMetrics(rawMetrics) {
    const canonicalMetrics = toCanonicalCaptureMetrics(rawMetrics);
    const kpis = computeCaptureKpis(canonicalMetrics);
    const validation = validateCaptureForConfidence(canonicalMetrics);

    let decision = captureDecisionState(kpis);
    if (validation.hardIssues.length > 0) {
        decision = 'FIX FIRST';
    }

    const overrideResult = applyLowVolumeOverrideCapture(decision, validation.warnings);
    const finalDecision = overrideResult.state;

    let reason = computeCaptureDecisionReason(kpis, finalDecision);
    if (overrideResult.overridden) {
        let baseReason = reason;
        if (baseReason.indexOf('OPTIMIZE ') === 0) {
            baseReason = baseReason.substring(9);
        }
        reason = `OPTIMIZE (low volume override: shipped < 100) — ${baseReason}`;
    }

    const confidence = confidenceFromIssues(validation.hardIssues, validation.warnings);
    const drivers = deriveCaptureDrivers(kpis, finalDecision, overrideResult.overridden);
    const actions = deriveCaptureActions(finalDecision, overrideResult.overridden);

    return {
        canonicalMetrics,
        kpis,
        decision: finalDecision,
        reason,
        confidence,
        drivers,
        actions,
        hardIssues: validation.hardIssues,
        warnings: validation.warnings,
        overridden: overrideResult.overridden
    };
}

const exported = {
    CAPTURE_CANONICAL_METRICS,
    toCanonicalCaptureMetrics,
    computeCaptureKpis,
    evaluateCaptureTriggers,
    captureDecisionState,
    computeCaptureDecisionReason,
    validateCaptureForConfidence,
    confidenceFromIssues,
    applyLowVolumeOverrideCapture,
    deriveCaptureDrivers,
    deriveCaptureActions,
    analyzeCaptureMetrics
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = exported;
}

if (typeof window !== 'undefined') {
    window.captureAnalysis = exported;
}
