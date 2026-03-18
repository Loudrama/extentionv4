const assert = require('assert');
const {
    analyzeCaptureMetrics
} = require('./captureAnalysis');

function runSmokeTests() {
    const healthy = {
        shipped: 1000,
        delivered: 900,
        returned: 50,
        sales: 500000,
        total_income: 200000,
        total_expenses: 120000,
        shipping_expenses: 30000,
        cod_operational_expenses: 10000,
        product_cost: 80000
    };

    const healthyResult = analyzeCaptureMetrics(healthy);
    assert.strictEqual(healthyResult.decision, 'SCALE', 'Healthy case should be SCALE');
    assert.strictEqual(healthyResult.overridden, false, 'Healthy case should not be overridden');
    assert.strictEqual(healthyResult.confidence, 'HIGH', 'Healthy case confidence should be HIGH');

    const lowVolumeWouldScale = {
        shipped: 80,
        delivered: 70,
        returned: 3,
        sales: 40000,
        total_income: 20000,
        total_expenses: 10000,
        shipping_expenses: 2000,
        cod_operational_expenses: 1000,
        product_cost: 7000
    };

    const lowVolumeResult = analyzeCaptureMetrics(lowVolumeWouldScale);
    assert.strictEqual(lowVolumeResult.overridden, true, 'Low-volume case should trigger override');
    assert.strictEqual(lowVolumeResult.decision, 'OPTIMIZE', 'Low-volume case should be OPTIMIZE after override');
    assert.ok(
        lowVolumeResult.reason.includes('low volume override: shipped < 100'),
        'Low-volume reason should mention override'
    );

    console.log('Smoke tests passed');
}

runSmokeTests();
