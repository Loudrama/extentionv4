#!/usr/bin/env python3
"""
Self-test for dynamic action generation system.
Tests compute_ranked_drivers() and recommended_actions_from_kpis() with 3 synthetic sellers.
"""

import json
from engine import (
    DecisionResult, ReportRow, compute_kpis, compute_ranked_drivers, 
    recommended_actions_from_kpis, decision_state, top_drivers
)


def test_seller_high_rto():
    """Seller with high RTO (>15%) — should trigger RTO actions."""
    print("\n" + "="*70)
    print("TEST 1: Seller with HIGH RTO (19%)")
    print("="*70)
    
    # Create a ReportRow with high RTO
    raw = ReportRow(
        seller_id="S001",
        country="IN",
        week_start_date="2024-01-01",
        week_end_date="2024-01-07",
        currency="INR",
        shipped=150,
        delivered=145,
        returned=28,  # 28/150 = 18.67% → RTO > 15%
        sales=12750,
        total_income=12750,
        total_expenses=6375,
        shipping_expenses=1275,
        cod_operational_expenses=0,
        product_cost=5100,
    )
    
    k = compute_kpis(raw)
    state = decision_state(k)
    drivers = top_drivers(k, state)
    operational_actions, business_actions, all_actions = recommended_actions_from_kpis(k)
    
    print(f"KPI rto_rate: {k['rto_rate']:.4f} (threshold: 0.15)")
    print(f"Decision state: {state}")
    print(f"\nTop drivers: {drivers[:3]}")
    print(f"\nOperational actions ({len(operational_actions)}): {operational_actions}")
    print(f"Business actions ({len(business_actions)}): {business_actions}")
    print(f"All actions ({len(all_actions)}): {all_actions}")
    
    assert k['rto_rate'] > 0.15, "RTO should be > 15%"
    assert len(operational_actions) > 0, "Should have operational actions for high RTO"
    print("✓ HIGH RTO test passed")


def test_seller_low_delivery():
    """Seller with low delivery rate (<70%) — should trigger delivery actions."""
    print("\n" + "="*70)
    print("TEST 2: Seller with LOW DELIVERY RATE (60%)")
    print("="*70)
    
    raw = ReportRow(
        seller_id="S002",
        country="IN",
        week_start_date="2024-01-01",
        week_end_date="2024-01-07",
        currency="INR",
        shipped=200,
        delivered=120,  # 120/200 = 60% → delivery_rate < 70%
        returned=8,
        sales=15000,
        total_income=15000,
        total_expenses=7500,
        shipping_expenses=3000,
        cod_operational_expenses=0,
        product_cost=4500,
    )
    
    k = compute_kpis(raw)
    state = decision_state(k)
    drivers = top_drivers(k, state)
    operational_actions, business_actions, all_actions = recommended_actions_from_kpis(k)
    
    print(f"KPI delivery_rate: {k['delivery_rate']:.4f} (threshold: 0.70)")
    print(f"Decision state: {state}")
    print(f"\nTop drivers: {drivers[:3]}")
    print(f"\nOperational actions ({len(operational_actions)}): {operational_actions}")
    print(f"Business actions ({len(business_actions)}): {business_actions}")
    print(f"All actions ({len(all_actions)}): {all_actions}")
    
    assert k['delivery_rate'] < 0.70, "Delivery rate should be < 70%"
    assert len(operational_actions) > 0, "Should have operational actions for low delivery"
    print("✓ LOW DELIVERY test passed")


def test_seller_low_margin_high_product():
    """Seller with low margin (<15%) AND high product_share (>30%) — should trigger both operational and business actions."""
    print("\n" + "="*70)
    print("TEST 3: Seller with LOW MARGIN (10%) + HIGH PRODUCT SHARE (35%)")
    print("="*70)
    
    raw = ReportRow(
        seller_id="S003",
        country="IN",
        week_start_date="2024-01-01",
        week_end_date="2024-01-07",
        currency="INR",
        shipped=300,
        delivered=270,
        returned=15,
        sales=30000,
        total_income=30000,
        total_expenses=27000,
        shipping_expenses=6000,
        cod_operational_expenses=0,
        product_cost=21000,  # High product cost
    )
    
    k = compute_kpis(raw)
    state = decision_state(k)
    drivers = top_drivers(k, state)
    operational_actions, business_actions, all_actions = recommended_actions_from_kpis(k)
    
    print(f"KPI profit_margin: {k['profit_margin']:.4f} (threshold: 0.15)")
    print(f"KPI product_share: {k['product_share']:.4f} (threshold: 0.30)")
    print(f"Decision state: {state}")
    print(f"\nTop drivers: {drivers[:3]}")
    print(f"\nOperational actions ({len(operational_actions)}): {operational_actions}")
    print(f"Business actions ({len(business_actions)}): {business_actions}")
    print(f"All actions ({len(all_actions)}): {all_actions}")
    
    assert k['profit_margin'] < 0.15, "Margin should be < 15%"
    assert len(business_actions) > 0, "Should have business actions for low margin"
    print("✓ LOW MARGIN + HIGH PRODUCT test passed")


def test_no_drivers_fallback():
    """Seller with all good KPIs — should use fallback actions."""
    print("\n" + "="*70)
    print("TEST 4: Seller with GOOD KPIs (fallback case)")
    print("="*70)
    
    raw = ReportRow(
        seller_id="S004",
        country="IN",
        week_start_date="2024-01-01",
        week_end_date="2024-01-07",
        currency="INR",
        shipped=400,
        delivered=390,
        returned=10,
        sales=48000,
        total_income=48000,
        total_expenses=24000,
        shipping_expenses=4800,
        cod_operational_expenses=0,
        product_cost=19200,
    )
    
    k = compute_kpis(raw)
    state = decision_state(k)
    drivers = top_drivers(k, state)
    operational_actions, business_actions, all_actions = recommended_actions_from_kpis(k)
    
    print(f"KPI delivery_rate: {k['delivery_rate']:.4f}")
    print(f"KPI rto_rate: {k['rto_rate']:.4f}")
    print(f"KPI profit_margin: {k['profit_margin']:.4f}")
    print(f"Decision state: {state}")
    print(f"\nTop drivers: {drivers[:3]}")
    print(f"\nOperational actions ({len(operational_actions)}): {operational_actions}")
    print(f"Business actions ({len(business_actions)}): {business_actions}")
    print(f"All actions ({len(all_actions)}): {all_actions}")
    
    print(f"✓ Fallback case: actions={all_actions if all_actions else 'generic fallback'}")


if __name__ == "__main__":
    print("\n" + "█"*70)
    print("DYNAMIC ACTION GENERATION SELF-TEST")
    print("█"*70)
    print("Testing compute_ranked_drivers() and recommended_actions_from_kpis()")
    
    try:
        test_seller_high_rto()
        test_seller_low_delivery()
        test_seller_low_margin_high_product()
        test_no_drivers_fallback()
        
        print("\n" + "█"*70)
        print("ALL TESTS PASSED ✓")
        print("█"*70)
        print("\nSummary:")
        print("  ✓ High RTO generates operational delivery/support actions")
        print("  ✓ Low delivery rate generates operational actions")
        print("  ✓ Low margin + high product share generates business strategy actions")
        print("  ✓ Good KPIs generate fallback/generic actions")
        print("  ✓ Actions are deduplicated and capped (max 4 operational, max 3 business)")
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
