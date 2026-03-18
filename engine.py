"""
Seller Decision Card Engine (Spec v0.1)
- Input: weekly_reports.csv (supports ; or , and column aliases)
- Output: decision_output.csv + decision_output.json

Designed to be easy to port to TypeScript later (pure functions).
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# -----------------------------
# Column mapping (INPUT -> EXPECTED)
# -----------------------------
COLUMN_ALIASES: Dict[str, str] = {
    # funnel
    "shipped_orders": "shipped",
    "delivered_orders": "delivered",
    "returned_orders": "returned",

    # financial totals
    "Total_incomes": "total_income",
    "Total_income": "total_income",
    "total_incomes": "total_income",

    "Total_expanses": "total_expenses",
    "Total_expenses": "total_expenses",
    "total_expanses": "total_expenses",

    # costs (if present)
    "shipping_cost": "shipping_expenses",
    "shipping_fees": "shipping_expenses",
    "cod_fees": "cod_operational_expenses",
    "cod_cost": "cod_operational_expenses",
}

# Some of your files can include these extra columns; we ignore them if not needed:
# total_orders, confirmed_orders, canceled_orders, intransit_orders, etc.


# -----------------------------
# Types
# -----------------------------
@dataclass(frozen=True)
class ReportRow:
    seller_id: str
    country: str
    week_start_date: str
    week_end_date: str
    currency: str

    shipped: float
    delivered: float
    returned: float

    sales: float
    total_income: float
    total_expenses: float

    shipping_expenses: float
    cod_operational_expenses: float
    product_cost: float


@dataclass(frozen=True)
class DecisionResult:
    seller_id: str
    country: str
    week_start_date: str
    week_end_date: str
    currency: str

    confidence: str
    decision_state: str

    # KPIs
    delivery_rate: Optional[float]
    rto_rate: Optional[float]
    return_on_shipped: Optional[float]
    aov: Optional[float]
    profit_margin: Optional[float]
    profit_per_delivered: Optional[float]
    shipping_share: Optional[float]
    cod_share: Optional[float]
    product_share: Optional[float]

    # Explainability
    hard_issues: List[str]
    warnings: List[str]
    top_drivers: List[str]
    operational_actions: List[str]  # NEW: Operational fixes (calls, validation, cost-to-serve)
    business_actions: List[str]  # NEW: Business strategy fixes (pricing, margin, COGS)
    recommended_actions: List[str]  # Backward compat: flat list (operational + business)
    reason: str = ""  # Decision proof string (e.g., "FIX FIRST because rto_rate(39.5%)>=30%")


@dataclass(frozen=True)
class QAResult:
    """QA/audit layer for each decision row."""
    seller_id: str
    country: str
    week_start_date: str
    week_end_date: str
    
    # Range checks
    qa_delivery_rate_in_0_1: bool
    qa_rto_rate_in_0_1: bool
    qa_return_on_shipped_in_0_1: bool
    qa_profit_margin_reasonable: bool  # between -1 and 1.5
    
    # Consistency checks
    qa_cost_share_sum: Optional[float]
    qa_cost_share_sum_reasonable: bool  # abs(sum - 1.0) <= 0.15
    
    # Decision proof
    qa_trigger_fix_first: bool
    qa_trigger_scale: bool
    qa_trigger_optimize: bool
    qa_decision_reason: str  # human-readable explanation of decision rationale
    
    # Data quality
    qa_has_hard_issues: bool
    qa_has_warnings: bool
    qa_confidence_expected: str  # recomputed from issues/warnings
    qa_confidence_match: bool  # whether computed confidence matches reported
    
    # Financial breakdown (expense reconciliation)
    qa_expense_gap: Optional[float]  # breakdown_sum - 1.0 (normalized share space)
    qa_expense_gap_share: Optional[float]  # absolute gap in share space (0–1), e.g., 0.07 = 7 percentage points
    qa_financial_severity: str  # "OK" | "warning" | "hard"
    
    # Decision logic validation
    qa_decision_matches_engine: bool  # engine decision matches trigger result
    qa_decision_unique: bool  # only one of fix/scale/optimize is true
    
    # Override detection
    qa_low_volume: bool  # true if SCALE was downgraded due to low volume
    
    # Summary passes
    qa_pass: bool  # all checks pass
    qa_pass_for_decision_only: bool  # decision logic is sound
    qa_pass_for_financials: bool  # financial breakdown is trustworthy


# -----------------------------
# Helpers
# -----------------------------
def _safe_float(x: Any) -> float:
    if x is None:
        raise ValueError("None")
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip()
    if s == "":
        raise ValueError("empty")
    return float(s)


def safe_div(a: float, b: float) -> Optional[float]:
    if b == 0 or (isinstance(b, float) and math.isnan(b)):
        return None
    return a / b


def normalize_row_keys(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Rename incoming column names to the expected names if aliases exist.
    Supports both exact-match and case-insensitive matching.
    Keeps original keys too, but expected names will be present when possible.
    """
    out = dict(raw)
    # Build lowercase map of existing keys for case-insensitive lookup
    lower_map = {k.lower(): k for k in out.keys()}
    
    for k_in, k_out in COLUMN_ALIASES.items():
        # Exact match: fast path
        if k_in in out and k_out not in out:
            out[k_out] = out[k_in]
            continue
        # Case-insensitive match: if exact didn't work, try lowercase
        k_in_lower = k_in.lower()
        if k_in_lower in lower_map and k_out not in out:
            actual_key = lower_map[k_in_lower]
            out[k_out] = out[actual_key]
    return out


def detect_csv_dialect(input_csv_path: str) -> str:
    """
    Tries to detect whether separator is ';' or ','.
    Defaults to ',' if unsure.
    """
    with open(input_csv_path, "r", encoding="utf-8", newline="") as f:
        sample = f.read(2048)
    # simple heuristic
    if sample.count(";") > sample.count(","):
        return ";"
    return ","


# -----------------------------
# Validation & confidence
# -----------------------------
REQUIRED_NUM_FIELDS = [
    "shipped", "delivered", "returned",
    "sales", "total_income", "total_expenses",
    "shipping_expenses", "cod_operational_expenses", "product_cost"
]


def validate_row(row: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """
    Returns:
      hard_issues: should block trust (still compute but mark LOW)
      warnings: non-blocking issues
    """
    hard: List[str] = []
    warn: List[str] = []

    for k in REQUIRED_NUM_FIELDS:
        if k not in row or row[k] in [None, ""]:
            hard.append(f"missing:{k}")
            continue
        try:
            v = _safe_float(row[k])
            if math.isnan(v):
                hard.append(f"nan:{k}")
            if v < 0:
                hard.append(f"negative:{k}")
        except Exception:
            hard.append(f"non_numeric:{k}")

    # consistency checks
    try:
        shipped = _safe_float(row.get("shipped"))
        delivered = _safe_float(row.get("delivered"))
        returned = _safe_float(row.get("returned"))

        if delivered + returned > shipped + 1e-6:
            hard.append("inconsistent:delivered+returned>shipped")

        if shipped < 100:
            warn.append("low_volume:shipped<100")
    except Exception:
        # If parse fails, validate_row already caught missing/non_numeric
        pass

    try:
        total_exp = _safe_float(row.get("total_expenses"))
        shipping = _safe_float(row.get("shipping_expenses"))
        cod = _safe_float(row.get("cod_operational_expenses"))
        product = _safe_float(row.get("product_cost"))
        breakdown_sum = shipping + cod + product
        
        # Flag mismatch in either direction: missing or overstated components
        if total_exp + 1e-6 < breakdown_sum:
            warn.append("expenses_mismatch:breakdown_sum > total_expenses (incomplete/inconsistent data)")
        elif breakdown_sum + 1e-6 < total_exp:
            warn.append("expenses_mismatch:breakdown_sum < total_expenses (other/unmapped costs ~{:.1f}%)".format(
                100.0 * (total_exp - breakdown_sum) / total_exp if total_exp > 0 else 0))
    except Exception:
        pass

    return hard, warn


def confidence_level(hard_issues: List[str], warnings: List[str]) -> str:
    if hard_issues:
        return "LOW"
    if any(w.startswith("low_volume") for w in warnings):
        return "LOW"
    if warnings:
        return "MEDIUM"
    return "HIGH"


# -----------------------------
# KPI engine
# -----------------------------
def compute_kpis(r: ReportRow) -> Dict[str, Optional[float]]:
    denom_outcomes = r.delivered + r.returned
    profit = r.total_income - r.total_expenses

    return {
        "delivery_rate": safe_div(r.delivered, r.shipped),
        "rto_rate": safe_div(r.returned, denom_outcomes),
        "return_on_shipped": safe_div(r.returned, r.shipped),
        "aov": safe_div(r.sales, r.delivered),
        # profit_margin = (income - expenses) / income
        # Denominator is total_income (payout/revenue base after all deductions)
        # If you prefer margin on gross sales instead, use safe_div(profit, r.sales)
        "profit_margin": safe_div(profit, r.total_income),
        "profit_per_delivered": safe_div(profit, r.delivered),
        "shipping_share": safe_div(r.shipping_expenses, r.total_expenses),
        "cod_share": safe_div(r.cod_operational_expenses, r.total_expenses),
        "product_share": safe_div(r.product_cost, r.total_expenses),
    }


# -----------------------------
# Decision logic (Spec v0.1)
# -----------------------------

def evaluate_triggers(k: Dict[str, Optional[float]]) -> Tuple[bool, bool, bool]:
    """Return a triplet (fix_first, scale, optimize) based on KPI thresholds.

    This central helper is used by decision_state, compute_decision_reason and the
    QA layer to ensure all trigger logic stays in one place.
    """
    rto = k.get("rto_rate")
    dr = k.get("delivery_rate")
    pm = k.get("profit_margin")

    missing = rto is None or dr is None or pm is None

    rto_fix = rto is not None and rto >= 0.30
    dr_fix = dr is not None and dr < 0.55
    pm_fix = pm is not None and pm < 0.10
    fix_first = missing or rto_fix or dr_fix or pm_fix

    rto_scale = rto is not None and rto < 0.15
    dr_scale = dr is not None and dr >= 0.70
    pm_scale = pm is not None and pm >= 0.15
    scale = (not missing) and rto_scale and dr_scale and pm_scale

    optimize = not (fix_first or scale)
    return fix_first, scale, optimize


def decision_state(k: Dict[str, Optional[float]]) -> str:
    """Choose the canonical state string based on KPI triggers."""
    fix, scale, optimize = evaluate_triggers(k)
    if fix:
        return "FIX FIRST"
    if scale:
        return "SCALE"
    return "OPTIMIZE"


def apply_low_volume_override(state: str, warnings: List[str]) -> Tuple[str, bool]:
    """
    Apply low-volume override: if SCALE is recommended but sample size is too small (shipped < 100),
    downgrade to OPTIMIZE and return (new_state, was_overridden).
    
    Pure function for easy porting to other languages.
    """
    low_volume = any(w.startswith("low_volume") for w in warnings)
    if state == "SCALE" and low_volume:
        return "OPTIMIZE", True
    return state, False


# ---- DRIVER-BASED ACTIONS SYSTEM ----

ACTIONS_BY_DRIVER = {
    "rto_high": {
        "operational": [
            "Implement stronger confirmation process for orders (call verification on high-risk segments).",
            "Review return policy terms; ensure clarity and set realistic expectations.",
            "Setup pre-call validation to filter risky addresses and eligibility before fulfillment.",
        ],
        "business": [
            "Analyze returned SKUs; consider removing or repricing losers.",
            "Introduce volume-based discounts or loyalty programs to encourage repeat orders (reduce churn-related returns).",
        ],
    },
    "delivery_low": {
        "operational": [
            "Audit courier partner performance and SLA compliance; negotiate or add backup courier.",
            "Implement address validation and standardization before shipment to reduce failed attempts.",
            "Setup SMS/app tracking and proactive customer contact to reduce delivery issues.",
        ],
        "business": [
            "Review product assortment; remove fragmented SKUs that complicate fulfillment.",
            "Introduce premium shipping option (priority delivery) to generate margin on reliable segment.",
        ],
    },
    "margin_low": {
        "operational": [
            "Review and renegotiate supplier contracts; consolidate vendors for volume discounts.",
            "Implement zero-based cost-to-serve analysis (per order, per SKU, per geography).",
        ],
        "business": [
            "Increase product pricing by 5–10% on lower-elasticity items; test and monitor conversion.",
            "Shift mix toward higher-margin SKUs; discontinue ultra-low-margin items.",
            "Introduce minimum order value thresholds or charge for small orders.",
        ],
    },
    "shipping_high": {
        "operational": [
            "Optimize packaging to reduce dimensional weight charges (use right-sized boxes).",
            "Consolidate shipments and negotiate zone-based rates with courier.",
            "Setup automated rules to suggest local pickup for nearby customers (reduce shipping cost).",
        ],
        "business": [
            "Introduce tiered shipping fees to reflect true cost (absorb only on high-order-value sales).",
            "Partner with local warehouses or 3PL to reduce last-mile distance and cost.",
        ],
    },
    "product_high": {
        "operational": [
            "Audit procurement; identify duplicate SKUs and consolidate suppliers.",
            "Implement inventory aging analysis; liquidate slow-movers at cost.",
        ],
        "business": [
            "Renegotiate product cost (COGS) with suppliers; target 10–15% reduction.",
            "Shift assortment to higher-margin private label or exclusive SKUs.",
        ],
    },
    "aov_low": {
        "operational": [
            "Analyze cart abandonment by price point; identify friction in checkout.",
            "Implement post-purchase cross-sell via email (drive repeat order value).",
        ],
        "business": [
            "Introduce bundle or combo offers to increase order value.",
            "Run seasonal promotions targeting mid-tier products (avoid race-to-bottom on price).",
        ],
    },
}


def compute_ranked_drivers(k: Dict[str, Optional[float]]) -> List[Dict[str, Any]]:
    """
    Compute ranked drivers based on KPI severity scores.
    Returns list of dicts: {key, label, score} sorted by score descending.
    
    Score semantics: 0.0 = normal, >0.5 = concerning, >1.0 = critical.
    """
    drivers: List[Dict[str, Any]] = []
    
    rto = k.get("rto_rate")
    dr = k.get("delivery_rate")
    pm = k.get("profit_margin")
    ship_share = k.get("shipping_share")
    prod_share = k.get("product_share")
    aov = k.get("aov")
    
    # RTO severity: above 0.15 is concerning
    if rto is not None and rto > 0.15:
        score = min((rto - 0.15) / 0.15, 2.0)  # cap at 2.0
        drivers.append({"key": "rto_high", "label": "High RTO (returns)", "score": score})
    
    # Delivery severity: below 0.70 is concerning
    if dr is not None and dr < 0.70:
        score = min((0.70 - dr) / 0.70, 2.0)
        drivers.append({"key": "delivery_low", "label": "Low delivery success", "score": score})
    
    # Margin severity: below 0.15 (15%) is concerning
    if pm is not None and pm < 0.15:
        score = min((0.15 - pm) / 0.15, 2.0)
        drivers.append({"key": "margin_low", "label": "Low profit margin", "score": score})
    
    # Shipping share severity: above 0.35 (35%) is concerning
    if ship_share is not None and ship_share > 0.35:
        score = min((ship_share - 0.35) / 0.35, 2.0)
        drivers.append({"key": "shipping_high", "label": "High shipping cost share", "score": score})
    
    # Product cost share: above 0.30 (30%) is concerning
    if prod_share is not None and prod_share > 0.30:
        score = min((prod_share - 0.30) / 0.30, 2.0)
        drivers.append({"key": "product_high", "label": "High product cost share", "score": score})
    
    # AOV severity: below 50 is concerning
    if aov is not None and aov < 50:
        score = min((50 - aov) / 50, 2.0)
        drivers.append({"key": "aov_low", "label": "Low average order value", "score": score})
    
    # Sort by score descending
    drivers.sort(key=lambda d: d["score"], reverse=True)
    return drivers


def build_actions_from_drivers(
    drivers_ranked: List[Dict[str, Any]],
    max_operational: int = 4,
    max_business: int = 3
) -> Tuple[List[str], List[str], List[str]]:
    """
    Build operational and business actions from ranked drivers.
    
    Returns (operational_actions, business_actions, recommended_actions).
    Ensures no duplicates across lists.
    """
    operational_set: Dict[str, None] = {}  # Use dict as ordered set for dedup
    business_set: Dict[str, None] = {}
    
    for driver in drivers_ranked:
        driver_key = driver["key"]
        if driver_key not in ACTIONS_BY_DRIVER:
            continue
        
        action_group = ACTIONS_BY_DRIVER[driver_key]
        
        # Add operational actions
        if len(operational_set) < max_operational:
            for action in action_group.get("operational", []):
                if action not in operational_set and len(operational_set) < max_operational:
                    operational_set[action] = None
        
        # Add business actions
        if len(business_set) < max_business:
            for action in action_group.get("business", []):
                if action not in business_set and len(business_set) < max_business:
                    business_set[action] = None
    
    # Convert sets to lists (preserves insertion order in Python 3.7+)
    operational_actions = list(operational_set.keys())
    business_actions = list(business_set.keys())
    
    # Fallback if no drivers detected
    if not operational_actions and not business_actions:
        operational_actions = ["Monitor weekly KPIs and investigate anomalies."]
        business_actions = ["Review assortment and pricing strategy quarterly."]
    
    # recommended_actions is the flat concatenation
    recommended_actions = operational_actions + business_actions
    
    return operational_actions, business_actions, recommended_actions


def top_drivers(k: Dict[str, Optional[float]], state: str, max_drivers: int = 3) -> List[str]:
    ranked = compute_ranked_drivers(k)
    if ranked:
        return [driver["label"] for driver in ranked[:max_drivers]]

    if state == "SCALE":
        return ["Healthy reliability and economics; focus on scaling volume while monitoring RTO weekly."]
    return ["Mixed signals; prioritize the biggest KPI leak and monitor weekly."]


def recommended_actions_from_kpis(k: Dict[str, Optional[float]]) -> Tuple[List[str], List[str], List[str]]:
    """
    Compute dynamic actions based on ranked drivers derived from KPIs.
    
    Returns (operational_actions, business_actions, recommended_actions).
    Replaces the old static recommended_actions() function.
    """
    drivers_ranked = compute_ranked_drivers(k)
    return build_actions_from_drivers(drivers_ranked)


# (Legacy: old function removed; use recommended_actions_from_kpis instead)


# -----------------------------
# QA Layer (audit & trust)
# -----------------------------
def compute_decision_reason(k: Dict[str, Optional[float]], state: str) -> str:
    """Human-readable rationale string explaining why *state* was chosen.

    The trigger logic is reused from ``evaluate_triggers`` so the reasoning stays
    aligned with the canonical state determination.  We still format the individual
    conditions for readability.
    """
    fix, scale, optimize = evaluate_triggers(k)
    rto = k.get("rto_rate")
    dr = k.get("delivery_rate")
    pm = k.get("profit_margin")

    if state == "FIX FIRST":
        triggers: List[str] = []
        if rto is None:
            triggers.append("missing:rto_rate")
        if dr is None:
            triggers.append("missing:delivery_rate")
        if pm is None:
            triggers.append("missing:profit_margin")
        if rto is not None and rto >= 0.30:
            triggers.append(f"rto_rate({rto*100:.1f}%)>=30%")
        if dr is not None and dr < 0.55:
            triggers.append(f"delivery_rate({dr*100:.1f}%)<55%")
        if pm is not None and pm < 0.10:
            triggers.append(f"profit_margin({pm*100:.1f}%)<10%")
        return f"FIX FIRST because {' | '.join(triggers) if triggers else 'issues detected'}"

    if state == "SCALE":
        conds = []
        if rto is not None:
            conds.append(f"rto_rate({rto*100:.1f}%)<15%")
        if dr is not None:
            conds.append(f"delivery_rate({dr*100:.1f}%)>=70%")
        if pm is not None:
            conds.append(f"profit_margin({pm*100:.1f}%)>=15%")
        return f"SCALE because all conditions met: {' & '.join(conds)}"

    # OPTIMIZE path
    unmet = []
    if rto is None:
        unmet.append("rto_rate(missing)")
    elif rto >= 0.15:
        unmet.append(f"rto_rate({rto*100:.1f}%)>=15%")
    if dr is None:
        unmet.append("delivery_rate(missing)")
    elif dr < 0.70:
        unmet.append(f"delivery_rate({dr*100:.1f}%)<70%")
    if pm is None:
        unmet.append("profit_margin(missing)")
    elif pm < 0.15:
        unmet.append(f"profit_margin({pm*100:.1f}%)<15%")
    if unmet:
        return f"OPTIMIZE because not all SCALE conditions met: {unmet[0]}"
    return "OPTIMIZE (mixed signals or stable performance)"


def qa_check_row(r: DecisionResult, k: Dict[str, Optional[float]], 
                 hard_issues: List[str], warnings: List[str]) -> QAResult:
    """Compute QA checks for a decision row."""
    
    # A) Range checks
    dr = k.get("delivery_rate")
    rto = k.get("rto_rate")
    ros = k.get("return_on_shipped")
    pm = k.get("profit_margin")
    
    qa_dr_ok = dr is None or (0 <= dr <= 1)
    qa_rto_ok = rto is None or (0 <= rto <= 1)
    qa_ros_ok = ros is None or (0 <= ros <= 1)
    qa_pm_ok = pm is None or (-1 <= pm <= 1.5)
    
    # B) Consistency checks
    # (Range checks already validate individual KPI bounds above)
    
    ship_share = k.get("shipping_share")
    cod_share = k.get("cod_share")
    prod_share = k.get("product_share")
    
    cost_sum = None
    if ship_share is not None and cod_share is not None and prod_share is not None:
        cost_sum = ship_share + cod_share + prod_share
    
    # Symmetric check: flag both over and under-mapped cost shares
    # (matches the symmetric philosophy of financial severity)
    qa_cost_ok = cost_sum is None or abs(cost_sum - 1.0) <= 0.15
    
    # C) Decision proof triggers (reuse centralized logic)
    qa_trigger_fix_first, qa_trigger_scale, qa_trigger_optimize = evaluate_triggers(k)
    
    # Apply same low-volume downgrade rule as engine decision:
    # Compute state from triggers, apply override, then derive final triggers from qa_state
    qa_state = "FIX FIRST" if qa_trigger_fix_first else ("SCALE" if qa_trigger_scale else "OPTIMIZE")
    qa_state, qa_low_volume = apply_low_volume_override(qa_state, warnings)
    
    # Set triggers FROM FINAL STATE (single source of truth)
    # This ensures qa_decision_matches_engine works correctly even with override applied
    qa_trigger_fix_first = qa_state == "FIX FIRST"
    qa_trigger_scale = qa_state == "SCALE"
    qa_trigger_optimize = qa_state == "OPTIMIZE"
    
    # Reason string - compute from trigger-resolved state (not reported state)
    # This ensures QA reason always explains what the triggers determined
    qa_decision_reason = compute_decision_reason(k, qa_state)
    
    # D) Financial breakdown (expense reconciliation)
    qa_expense_gap = None
    qa_expense_gap_share = None
    qa_financial_severity = "OK"
    
    # Compute expense gap if we have data
    if ship_share is not None and cod_share is not None and prod_share is not None:
        breakdown_sum = ship_share + cod_share + prod_share
        # Gap = difference from expected 1.0 (normalized shares)
        # Positive gap: components sum > 1.0 (overstated/inconsistent)
        # Negative gap: components sum < 1.0 (missing/unmapped costs)
        qa_expense_gap = breakdown_sum - 1.0
        qa_expense_gap_share = abs(qa_expense_gap)  # absolute gap in share space (percentage points)
        
        # Severity based on magnitude of gap in either direction
        if qa_expense_gap_share <= 0.05:
            qa_financial_severity = "OK"  # within tolerance
        elif qa_expense_gap_share <= 0.15:
            qa_financial_severity = "warning"  # moderate mismatch
        else:
            qa_financial_severity = "hard"  # large mismatch (>15%)
    
    # E) Decision logic validation
    # Decision should match triggers
    engine_says_fix = r.decision_state == "FIX FIRST"
    engine_says_scale = r.decision_state == "SCALE"
    engine_says_optimize = r.decision_state == "OPTIMIZE"
    
    qa_decision_matches_engine = (
        (qa_trigger_fix_first and engine_says_fix) or
        (qa_trigger_scale and engine_says_scale) or
        (qa_trigger_optimize and engine_says_optimize)
    )
    
    # Only one decision should be true
    qa_decision_unique = int(qa_trigger_fix_first) + int(qa_trigger_scale) + int(qa_trigger_optimize) == 1
    
    # F) Data quality
    qa_has_hard = len(hard_issues) > 0
    qa_has_warn = len(warnings) > 0
    qa_expected_conf = confidence_level(hard_issues, warnings)
    qa_conf_match = qa_expected_conf == r.confidence
    
    # G) Summary passes
    # qa_pass_for_decision_only: decision logic is sound (independent from financial data)
    qa_pass_for_decision_only = qa_decision_matches_engine and qa_decision_unique
    
    # qa_pass_for_financials: financial breakdown is trustworthy
    # Requires: (1) we actually have all cost shares, (2) no hard financial gap, (3) cost_ok (reconciles)
    has_all_shares = ship_share is not None and cod_share is not None and prod_share is not None
    qa_pass_for_financials = has_all_shares and (qa_financial_severity != "hard") and qa_cost_ok
    
    # qa_pass: operational pass - decision must be sound, financials must pass IF data provided
    # If financial data is not available, we don't fail the whole row since decision logic
    # may still be trustworthy. This is an operational pass, not a strict audit pass.
    qa_pass = (qa_dr_ok and qa_rto_ok and qa_ros_ok and qa_pm_ok and 
               qa_decision_matches_engine and qa_decision_unique and
               qa_pass_for_decision_only and
               (qa_pass_for_financials or not has_all_shares))
    
    return QAResult(
        seller_id=r.seller_id,
        country=r.country,
        week_start_date=r.week_start_date,
        week_end_date=r.week_end_date,
        
        qa_delivery_rate_in_0_1=qa_dr_ok,
        qa_rto_rate_in_0_1=qa_rto_ok,
        qa_return_on_shipped_in_0_1=qa_ros_ok,
        qa_profit_margin_reasonable=qa_pm_ok,
        
        qa_cost_share_sum=cost_sum,
        qa_cost_share_sum_reasonable=qa_cost_ok,
        
        qa_expense_gap=qa_expense_gap,
        qa_expense_gap_share=qa_expense_gap_share,
        qa_financial_severity=qa_financial_severity,
        
        qa_trigger_fix_first=qa_trigger_fix_first,
        qa_trigger_scale=qa_trigger_scale,
        qa_trigger_optimize=qa_trigger_optimize,
        qa_decision_reason=qa_decision_reason,
        
        qa_decision_matches_engine=qa_decision_matches_engine,
        qa_decision_unique=qa_decision_unique,
        
        qa_has_hard_issues=qa_has_hard,
        qa_has_warnings=qa_has_warn,
        qa_confidence_expected=qa_expected_conf,
        qa_confidence_match=qa_conf_match,
        
        qa_low_volume=qa_low_volume,
        
        qa_pass=qa_pass,
        qa_pass_for_decision_only=qa_pass_for_decision_only,
        qa_pass_for_financials=qa_pass_for_financials,
    )


# -----------------------------
# IO
# -----------------------------
def row_from_dict(d: Dict[str, Any]) -> ReportRow:
    return ReportRow(
        seller_id=str(d.get("seller_id", "")).strip(),
        country=str(d.get("country", "")).strip(),
        week_start_date=str(d.get("week_start_date", "")).strip(),
        week_end_date=str(d.get("week_end_date", "")).strip(),
        currency=str(d.get("currency", "")).strip() or "UNK",

        shipped=_safe_float(d["shipped"]),
        delivered=_safe_float(d["delivered"]),
        returned=_safe_float(d["returned"]),

        sales=_safe_float(d["sales"]),
        total_income=_safe_float(d["total_income"]),
        total_expenses=_safe_float(d["total_expenses"]),

        shipping_expenses=_safe_float(d["shipping_expenses"]),
        cod_operational_expenses=_safe_float(d["cod_operational_expenses"]),
        product_cost=_safe_float(d["product_cost"]),
    )


def process_csv(input_csv_path: str, sep: Optional[str] = None) -> List[DecisionResult]:
    results: List[DecisionResult] = []

    if sep is None:
        sep = detect_csv_dialect(input_csv_path)

    with open(input_csv_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter=sep)
        for raw in reader:
            # normalize column names first
            raw2 = normalize_row_keys(raw)

            hard, warn = validate_row(raw2)
            conf = confidence_level(hard, warn)


            k: Dict[str, Optional[float]]
            try:
                rr = row_from_dict(raw2)
                k = compute_kpis(rr)
                state = decision_state(k)
                drivers = top_drivers(k, state)
                operational_actions, business_actions, recommended_actions_list = recommended_actions_from_kpis(k)
            except Exception as e:
                k = {kk: None for kk in [
                    "delivery_rate", "rto_rate", "return_on_shipped", "aov", "profit_margin", "profit_per_delivered",
                    "shipping_share", "cod_share", "product_share"
                ]}
                state = "FIX FIRST"
                drivers = [f"Data parsing failed: {e}"]
                operational_actions = []
                business_actions = []
                recommended_actions_list = []

            # If any hard issues (missing/malformed fields), force FIX FIRST
            if hard:
                state = "FIX FIRST"
                if not any("missing:" in h or "non_numeric:" in h or "nan:" in h for h in hard):
                    drivers = [*drivers, "Malformed or missing KPI fields detected."]

            seller_id = str(raw2.get("seller_id", "")).strip()
            country = str(raw2.get("country", "")).strip()
            week_start = str(raw2.get("week_start_date", "")).strip()
            week_end = str(raw2.get("week_end_date", "")).strip()
            currency = str(raw2.get("currency", "")).strip() or "UNK"
            
            # Apply low-volume override: downgrade SCALE to OPTIMIZE if sample size too small
            state, overridden = apply_low_volume_override(state, warn)
            
            if overridden:
                # Recompute drivers and reason to match new state
                drivers = top_drivers(k, state)
                base_reason = compute_decision_reason(k, state)
                # Strip leading "OPTIMIZE " to avoid duplication when we prepend override note
                if base_reason.startswith("OPTIMIZE "):
                    base_reason = base_reason[9:]  # len("OPTIMIZE ") == 9
                reason = "OPTIMIZE (low volume override: shipped < 100) — " + base_reason
                # Prepend low-volume explanation to drivers for transparency
                drivers.insert(0, "Low volume (<100 shipped): scaling is deferred until we have a larger sample")
            else:
                reason = compute_decision_reason(k, state)

            results.append(DecisionResult(
                seller_id=seller_id,
                country=country,
                week_start_date=week_start,
                week_end_date=week_end,
                currency=currency,

                confidence=conf,
                decision_state=state,

                delivery_rate=k.get("delivery_rate"),
                rto_rate=k.get("rto_rate"),
                return_on_shipped=k.get("return_on_shipped"),
                aov=k.get("aov"),
                profit_margin=k.get("profit_margin"),
                profit_per_delivered=k.get("profit_per_delivered"),
                shipping_share=k.get("shipping_share"),
                cod_share=k.get("cod_share"),
                product_share=k.get("product_share"),

                hard_issues=hard,
                warnings=warn,
                top_drivers=drivers,
                operational_actions=operational_actions,
                business_actions=business_actions,
                recommended_actions=recommended_actions_list,
                reason=reason,
            ))
    return results


def write_outputs(results: List[DecisionResult], out_csv_path: str, out_json_path: str) -> None:
    Path(out_csv_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_json_path).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "seller_id", "country", "week_start_date", "week_end_date", "currency",
        "confidence", "decision_state",
        "delivery_rate", "rto_rate", "return_on_shipped", "aov", "profit_margin", "profit_per_delivered",
        "shipping_share", "cod_share", "product_share",
        "hard_issues", "warnings", "top_drivers", "operational_actions", "business_actions", "recommended_actions", "reason"
    ]

    with open(out_csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            d = asdict(r)
            d["hard_issues"] = " | ".join(r.hard_issues)
            d["warnings"] = " | ".join(r.warnings)
            d["top_drivers"] = " | ".join(r.top_drivers)
            d["operational_actions"] = " | ".join(r.operational_actions)
            d["business_actions"] = " | ".join(r.business_actions)
            d["recommended_actions"] = " | ".join(r.recommended_actions)
            w.writerow({k: d.get(k) for k in fieldnames})

    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in results], f, ensure_ascii=False, indent=2)


def write_qa_outputs(qa_results: List[QAResult], out_qa_csv_path: str, out_qa_json_path: str) -> None:
    """Write QA audit reports."""
    Path(out_qa_csv_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_qa_json_path).parent.mkdir(parents=True, exist_ok=True)
    qa_fieldnames = [
        "seller_id", "country", "week_start_date", "week_end_date",
        "qa_delivery_rate_in_0_1", "qa_rto_rate_in_0_1", "qa_return_on_shipped_in_0_1",
        "qa_profit_margin_reasonable",
        "qa_cost_share_sum", "qa_cost_share_sum_reasonable",
        "qa_expense_gap", "qa_expense_gap_share", "qa_financial_severity",
        "qa_trigger_fix_first", "qa_trigger_scale", "qa_trigger_optimize", "qa_decision_reason",
        "qa_decision_matches_engine", "qa_decision_unique",
        "qa_has_hard_issues", "qa_has_warnings", "qa_confidence_expected", "qa_confidence_match",
        "qa_low_volume",
        "qa_pass", "qa_pass_for_decision_only", "qa_pass_for_financials"
    ]
    
    with open(out_qa_csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=qa_fieldnames)
        w.writeheader()
        for qa in qa_results:
            w.writerow(asdict(qa))
    
    with open(out_qa_json_path, "w", encoding="utf-8") as f:
        json.dump([asdict(qa) for qa in qa_results], f, ensure_ascii=False, indent=2)


def _fmt_pct(x: Optional[float]) -> str:
    """Format decimal as percentage. Example: 0.8878 → 88.8%"""
    return "—" if x is None else f"{x*100:.1f}%"



def _fmt_money(x: Optional[float], currency: str) -> str:
    """Format monetary value. Example: 90.10 → 90.10 (no currency prefix for cleaner display)"""
    return "—" if x is None else f"{x:.2f}"


def _decision_color(state: str) -> str:
    if state == "SCALE":
        return "#2e7d32"
    if state == "FIX FIRST":
        return "#c62828"
    return "#ef6c00"  # OPTIMIZE


def _conf_color(conf: str) -> str:
    if conf == "HIGH":
        return "#1b5e20"
    if conf == "MEDIUM":
        return "#e65100"
    return "#424242"  # LOW


def write_cards_html_detailed(results: List[DecisionResult], out_html_path: str) -> None:
    """
    Detailed HTML decision cards:
    - One section per seller (aggregated summary + weekly breakdown)
    - Built to be readable for AM/Leader and reusable for Chrome extension UI.
    """
    # group by seller_id + country + currency
    groups: Dict[Tuple[str, str, str], List[DecisionResult]] = {}
    for r in results:
        key = (r.seller_id, r.country, r.currency)
        groups.setdefault(key, []).append(r)

    def avg(vals: List[Optional[float]]) -> Optional[float]:
        xs = [v for v in vals if v is not None and not math.isnan(v)]
        return None if not xs else sum(xs) / len(xs)

    def majority(states: List[str]) -> str:
        counts: Dict[str, int] = {}
        for s in states:
            counts[s] = counts.get(s, 0) + 1
        return sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[0][0]

    def worst_conf(confs: List[str]) -> str:
        order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        return sorted(confs, key=lambda c: order.get(c, 2), reverse=True)[0]

    sorted_keys = sorted(groups.keys(), key=lambda k: (k[0], k[1], k[2]))

    css = """
    <style>
      body { font-family: Inter, Arial, sans-serif; background:#f6f7fb; margin:0; padding:20px; color:#111; }
      .container { max-width: 1200px; margin:0 auto; }
      .title { font-size: 24px; font-weight: 900; margin-bottom: 6px; }
      .subtitle { color:#555; margin-bottom: 18px; }
      .card { background:#fff; border-radius: 16px; padding: 18px; box-shadow: 0 6px 22px rgba(0,0,0,0.06); border: 1px solid #eee; margin-bottom: 16px; }
      .header { display:flex; justify-content:space-between; gap: 12px; align-items:flex-start; margin-bottom: 10px; }
      .h1 { margin:0; font-size: 18px; font-weight: 900; }
      .meta { margin-top:4px; color:#666; font-size: 12.5px; }
      .badges { display:flex; flex-direction:column; gap:8px; align-items:flex-end; }
      .badge { padding: 8px 12px; border-radius: 999px; color:#fff; font-weight: 900; font-size: 12px; }
      .pill { padding: 7px 10px; border-radius: 999px; font-weight: 800; font-size: 12px; background:#f2f2f2; }
      .grid2 { display:grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 12px; }
      .box { background:#fafafa; border:1px solid #eee; border-radius: 14px; padding: 12px; }
      .box h3 { margin:0 0 8px 0; font-size: 13.5px; }
      table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
      th, td { border: 1px solid #eee; padding: 8px; vertical-align: top; }
      th { background:#f7f7f7; text-align:left; font-weight: 900; }
      .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }
      .small { font-size: 12px; color:#666; }
      ul { margin: 0; padding-left: 18px; }
      li { margin: 4px 0; }
      details summary { cursor:pointer; font-weight: 800; }
      .kpiRow { display:flex; flex-wrap:wrap; gap: 8px; margin-top: 8px; }
      .kpi { background:#fff; border:1px solid #eee; border-radius: 12px; padding: 10px; min-width: 150px; }
      .kpi .label { color:#666; font-size: 11.5px; font-weight: 800; }
      .kpi .val { font-size: 14px; font-weight: 900; margin-top: 3px; }
      .note { margin-top: 10px; font-size: 12px; color:#666; }
      .hr { height: 1px; background:#eee; margin: 14px 0; }
      @media (max-width: 900px) { .grid2 { grid-template-columns: 1fr; } .badges { align-items:flex-start; } }
    </style>
    """

    html: List[str] = []
    html.append("<!doctype html><html><head><meta charset='utf-8'>")
    html.append("<meta name='viewport' content='width=device-width, initial-scale=1'>")
    html.append("<title>Seller Decision Cards (Detailed)</title>")
    html.append(css)
    html.append("</head><body><div class='container'>")
    html.append("<div class='title'>Seller Decision Cards — Detailed</div>")
    html.append("<div class='subtitle'>Readable output (for AM/Leader). Includes seller summary + weekly breakdown + scenarios.</div>")

    for (seller_id, country, currency) in sorted_keys:
        rs = sorted(groups[(seller_id, country, currency)], key=lambda r: r.week_end_date)
        period_start = rs[0].week_start_date
        period_end = rs[-1].week_end_date

        seller_state = majority([r.decision_state for r in rs])
        seller_conf = worst_conf([r.confidence for r in rs])

        # seller-level averages
        avg_delivery = avg([r.delivery_rate for r in rs])
        avg_rto = avg([r.rto_rate for r in rs])
        avg_margin = avg([r.profit_margin for r in rs])
        avg_aov = avg([r.aov for r in rs])
        avg_ppd = avg([r.profit_per_delivered for r in rs])
        avg_ship_share = avg([r.shipping_share for r in rs])
        avg_cod_share = avg([r.cod_share for r in rs])
        avg_prod_share = avg([r.product_share for r in rs])

        last = rs[-1]
        badge_color = _decision_color(seller_state)
        conf_color = _conf_color(seller_conf)

        # Aggregate quality issues
        hard_all = [h for r in rs for h in (r.hard_issues or [])]
        warn_all = [w for r in rs for w in (r.warnings or [])]
        hard_unique = sorted(set(hard_all))
        warn_unique = sorted(set(warn_all))

        html.append("<div class='card'>")

        # Header
        html.append("<div class='header'>")
        html.append("<div>")
        html.append(f"<p class='h1'>Seller <span class='mono'>{seller_id}</span> — {country}</p>")
        html.append(f"<div class='meta'>Period: {period_start} → {period_end} | Currency: <b>{currency}</b></div>")
        html.append("</div>")
        html.append("<div class='badges'>")
        html.append(f"<div class='badge' style='background:{badge_color};'>DECISION: {seller_state}</div>")
        html.append(f"<div class='badge' style='background:{conf_color};'>CONFIDENCE: {seller_conf}</div>")
        html.append("</div>")
        html.append("</div>")

        # KPI tiles (avg + last)
        html.append("<div class='kpiRow'>")
        html.append(f"<div class='kpi'><div class='label'>Avg Delivery Rate</div><div class='val'>{_fmt_pct(avg_delivery)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Avg RTO Rate</div><div class='val'>{_fmt_pct(avg_rto)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Avg Profit Margin</div><div class='val'>{_fmt_pct(avg_margin)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Avg AOV</div><div class='val'>{_fmt_money(avg_aov, currency)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Last Week Delivery</div><div class='val'>{_fmt_pct(last.delivery_rate)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Last Week RTO</div><div class='val'>{_fmt_pct(last.rto_rate)}</div></div>")
        html.append(f"<div class='kpi'><div class='label'>Last Week Margin</div><div class='val'>{_fmt_pct(last.profit_margin)}</div></div>")
        html.append("</div>")

        html.append("<div class='grid2'>")

        # Box: Drivers + Actions (from last week)
        html.append("<div class='box'>")
        html.append("<h3>Top drivers (last week)</h3>")
        if last.top_drivers:
            html.append("<ul>")
            for x in last.top_drivers[:3]:
                html.append(f"<li>{x}</li>")
            html.append("</ul>")
        else:
            html.append("<div class='small'>—</div>")

        html.append("<div class='hr'></div>")
        html.append("<h3>Recommended actions</h3>")
        if last.recommended_actions:
            html.append("<ul>")
            for x in last.recommended_actions[:2]:
                html.append(f"<li>{x}</li>")
            html.append("</ul>")
        else:
            html.append("<div class='small'>—</div>")
        html.append("</div>")  # end box

        # Box: Economics & cost mix (avg + last)
        html.append("<div class='box'>")
        html.append("<h3>Economics & cost mix</h3>")
        html.append("<table>")
        html.append("<tr><th>Metric</th><th>Avg</th><th>Last week</th></tr>")
        html.append(f"<tr><td>Profit / Delivered</td><td>{_fmt_money(avg_ppd, currency)}</td><td>{_fmt_money(last.profit_per_delivered, currency)}</td></tr>")
        html.append(f"<tr><td>Shipping share</td><td>{_fmt_pct(avg_ship_share)}</td><td>{_fmt_pct(last.shipping_share)}</td></tr>")
        html.append(f"<tr><td>COD share</td><td>{_fmt_pct(avg_cod_share)}</td><td>{_fmt_pct(last.cod_share)}</td></tr>")
        html.append(f"<tr><td>Product share</td><td>{_fmt_pct(avg_prod_share)}</td><td>{_fmt_pct(last.product_share)}</td></tr>")
        html.append("</table>")
        html.append("<div class='note'>Shares are computed as cost / total_expenses. Warnings appear if totals don't reconcile.</div>")
        html.append("</div>")  # end box

        html.append("</div>")  # end grid2

        # Weekly breakdown table
        html.append("<div class='section' style='margin-top:14px;'>")
        html.append("<h3 style='margin:0 0 8px 0;'>Weekly breakdown</h3>")
        html.append("<table>")
        html.append("<tr>"
                    "<th>Week</th><th>Decision</th><th>Conf</th>"
                    "<th>Delivery</th><th>RTO</th><th>Margin</th><th>AOV</th>"
                    "<th>Drivers</th>"
                    "</tr>")
        for w in rs:
            wcolor = _decision_color(w.decision_state)
            drivers_text = "<br/>".join((w.top_drivers or [])[:2]) or "—"
            html.append(
                "<tr>"
                f"<td class='mono'>{w.week_start_date} → {w.week_end_date}</td>"
                f"<td><span class='badge' style='background:{wcolor}; padding:6px 10px; font-size:11px;'>{w.decision_state}</span></td>"
                f"<td><span class='pill'>{w.confidence}</span></td>"
                f"<td>{_fmt_pct(w.delivery_rate)}</td>"
                f"<td>{_fmt_pct(w.rto_rate)}</td>"
                f"<td>{_fmt_pct(w.profit_margin)}</td>"
                f"<td>{_fmt_money(w.aov, currency)}</td>"
                f"<td>{drivers_text}</td>"
                "</tr>")
        html.append("</table>")
        html.append("</div>")  # end section

        # Data quality section
        html.append("<div class='section' style='margin-top:14px;'>")
        html.append("<h3 style='margin:0 0 8px 0;'>Data quality</h3>")
        if not hard_unique and not warn_unique:
            html.append("<div class='small'>No issues detected.</div>")
        else:
            if hard_unique:
                html.append("<div class='small'><b>Hard issues:</b> " + ", ".join(hard_unique) + "</div>")
            if warn_unique:
                html.append("<div class='small'><b>Warnings:</b> " + ", ".join(warn_unique) + "</div>")
        html.append("</div>")

        html.append("</div>")  # end card

    html.append("</div></body></html>")
    Path(out_html_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_html_path, "w", encoding="utf-8") as f:
        f.write("\n".join(html))


def main() -> None:
    import argparse
    p = argparse.ArgumentParser(description="Seller Decision Card Engine (Spec v0.1)")
    p.add_argument("--input", required=True, help="Path to input weekly_reports.csv")
    p.add_argument("--sep", default=None, help="CSV separator (optional). If not set, auto-detects ; or ,")
    p.add_argument("--out_csv", default="outputs/decision_output.csv", help="Output CSV path")
    p.add_argument("--out_json", default="outputs/decision_output.json", help="Output JSON path")
    p.add_argument("--out_html", default=None, help="Output detailed HTML decision cards path")
    p.add_argument("--out_qa_csv", default="outputs/qa_report.csv", help="Output QA report CSV path")
    p.add_argument("--out_qa_json", default="outputs/qa_report.json", help="Output QA report JSON path")
    p.add_argument("--explain", action="store_true", help="Print decision explanations to console")
    args = p.parse_args()

    sep = args.sep if args.sep else None
    results = process_csv(args.input, sep=sep)
    write_outputs(results, args.out_csv, args.out_json)
    
    # Compute QA results from decision results
    qa_results = []
    for r in results:
        # We need to reconstruct the KPIs dict and issues lists
        k = {
            "delivery_rate": r.delivery_rate,
            "rto_rate": r.rto_rate,
            "return_on_shipped": r.return_on_shipped,
            "aov": r.aov,
            "profit_margin": r.profit_margin,
            "profit_per_delivered": r.profit_per_delivered,
            "shipping_share": r.shipping_share,
            "cod_share": r.cod_share,
            "product_share": r.product_share,
        }
        qa = qa_check_row(r, k, r.hard_issues, r.warnings)
        qa_results.append(qa)
    
    write_qa_outputs(qa_results, args.out_qa_csv, args.out_qa_json)
    
    if args.out_html:
        write_cards_html_detailed(results, args.out_html)
        print(f"Wrote: {args.out_html}")

    if args.explain:
        print("\n" + "="*100)
        print("DECISION EXPLANATIONS")
        print("="*100)
        for r in results:
            print(f"\n{r.seller_id} ({r.country}) — {r.week_start_date}:")
            print(f"  {r.reason}")
            if r.hard_issues:
                print(f"  Hard issues: {', '.join(r.hard_issues)}")
            if r.warnings:
                print(f"  Warnings: {', '.join(r.warnings)}")

    print(f"\nProcessed {len(results)} rows.")
    print(f"Wrote: {args.out_csv}")
    print(f"Wrote: {args.out_json}")
    print(f"Wrote: {args.out_qa_csv}")
    print(f"Wrote: {args.out_qa_json}")


if __name__ == "__main__":
    main()
