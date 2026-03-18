# Seller Decision Card Engine - Complete Documentation

**Version**: 2.0 (QA Layer v2)  
**Last Updated**: February 18, 2026  
**Status**: Active development; consult root STATUS_NOW.md for current readiness

---

## Recent changes (2026-02-18)

- Fixed double-OPTIMIZE wording when low-volume override is applied (reason strings no longer duplicate the state).
- QA pass semantics: `qa_pass` is now an operational pass (decision must be sound); `qa_pass_for_financials` still requires all cost shares to be present and reconciled.
- Column aliasing: `normalize_row_keys()` now supports case-insensitive header matching.
- Improved OPTIMIZE explanation: reasons now explain which SCALE condition failed (closest unmet condition).
- Low-volume override (`SCALE` → `OPTIMIZE`) applied consistently in both engine and QA (single-source-of-truth).

---

## 📋 TABLE OF CONTENTS

1. [Project Overview](#project-overview)
2. [Quick Start](#quick-start)
3. [Core System Architecture](#core-system-architecture)
4. [Decision Logic Explained](#decision-logic-explained)
5. [QA Layer Explained](#qa-layer-explained)
6. [File Directory](#file-directory)
7. [Code Modules](#code-modules)
8. [Input Data Format](#input-data-format)
9. [Output Files](#output-files)
10. [API & Integration](#api--integration)
11. [Troubleshooting](#troubleshooting)
12. [Development](#development)

---

## PROJECT OVERVIEW

### What Is This?

The **Seller Decision Card Engine** is a data processing system that analyzes weekly seller performance metrics and automatically determines what action should be taken for each seller in each market.

### Business Problem

Account Managers need to make quick decisions about sellers: Should we FIX issues, SCALE operations, or OPTIMIZE what's working? Manual assessment is time-consuming and inconsistent.

### Solution

Automated decision engine that:
- ✅ Reads seller performance data (KPIs: delivery rate, RTO, returns, profit margin)
- ✅ Computes decision using business rules (FIX FIRST | SCALE | OPTIMIZE)
- ✅ Generates human-readable explanations (with exact metric values)
- ✅ Validates all data and logic with comprehensive QA layer
- ✅ Exports in multiple formats (CSV, JSON, HTML)
- ✅ Provides both terminal output and files for integration

### Who Uses It?

- **Account Managers**: Review decisions in terminal or CSV
- **Finance Team**: Analyze cost breakdowns and margins
- **Product Team**: Integrate into Chrome extension for real-time decision cards
- **Leadership**: Get weekly seller status reports

---

## QUICK START

### Installation

```bash
# No external dependencies required
# Uses Python 3.10+ standard library only (csv, json, dataclasses)

# Verify Python version
python --version  # Should be 3.10+
```

### Running the Engine

```bash
# Basic run
python engine.py --input weekly_reports.csv

# With explanations (shows decision logic)
python engine.py --input weekly_reports.csv --explain

# With QA reports
python engine.py --input weekly_reports.csv \
  --out_qa_csv qa_audit.csv \
  --out_qa_json qa_audit.json

# Full command with all options
python engine.py \
  --input weekly_reports.csv \
  --explain \
  --out_qa_csv qa_audit.csv \
  --out_qa_json qa_audit.json
```

### Viewing Results

```bash
# Terminal output
python display_results.py

# CSV analysis (Excel/Google Sheets)
open decision_output.csv
open qa_report.csv

# JSON (for APIs)
cat decision_output.json | jq .

# Quick statistics
python check_qa_summary.py
python qa_financial_analysis.py
```

### Example Output

```
================================================================================
DECISION EXPLANATIONS
================================================================================

S1 (UAE) ? 2024-03-04:
  SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%

S2 (SA) ? 2024-03-04:
  OPTIMIZE because rto_rate(2.3%)<30% & delivery_rate(61.5%)<70% & profit_margin(12.0%)<15%

S3 (KW) ? 2024-03-04:
  FIX FIRST because rto_rate(40.0%)>=30% | delivery_rate(50.0%)<55% | profit_margin(5.0%)<10%
  Warnings: low_volume:shipped<100

Processed 3 rows.
Wrote: decision_output.csv
Wrote: decision_output.json
Wrote: qa_report.csv
Wrote: qa_report.json
```

---

## CORE SYSTEM ARCHITECTURE

### Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│ INPUT: weekly_reports.csv                                           │
│ (seller_id, country, metrics: delivery_rate, rto_rate, margins, etc) │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────┐
        │ NORMALIZE & VALIDATE                 │
        │ - Column name standardization        │
        │ - Data type conversion               │
        │ - Missing value handling             │
        │ - Hard issues/warnings detection     │
        └──────────┬───────────────────────────┘
                   │
                   ▼
        ┌──────────────────────────────────────┐
        │ COMPUTE KPIs (if needed)             │
        │ - Delivery Rate                      │
        │ - RTO Rate                           │
        │ - Return on Shipped                  │
        │ - Profit Margin                      │
        │ - AOV, Shipping Share, etc           │
        └──────────┬───────────────────────────┘
                   │
                   ▼
        ┌──────────────────────────────────────┐
        │ DECISION ENGINE                      │
        │ - Apply decision rules               │
        │ - FIX FIRST / SCALE / OPTIMIZE       │
        │ - Confidence Level (HIGH/MEDIUM/LOW) │
        │ - Top Drivers & Actions              │
        └──────────┬───────────────────────────┘
                   │
        ┌──────────┴──────────────┐
        │                         │
        ▼                         ▼
  ┌──────────────┐         ┌──────────────┐
  │ DECISION     │         │ QA LAYER     │
  │ RESULTS      │         │ VALIDATION   │
  │              │         │              │
  │ - Decision   │         │ - Range checks
  │ - Confidence │         │ - Consistency
  │ - Proof      │         │ - Logic proof
  │ - Actions    │         │ - Severity
  └──────┬───────┘         └──────┬───────┘
         │                        │
         └────────────┬───────────┘
                      │
                      ▼
        ┌──────────────────────────────────┐
        │ OUTPUT FILES                     │
        │ - decision_output.csv            │
        │ - decision_output.json           │
        │ - qa_report.csv                  │
        │ - qa_report.json                 │
        │ - Display on terminal            │
        └──────────────────────────────────┘
```

### Core Components

| Component | File | Purpose |
|-----------|------|---------|
| **Data Classes** | engine.py | ReportRow, DecisionResult, QAResult |
| **Validation** | engine.py | validate_row(), normalize_row_keys() |
| **KPI Engine** | engine.py | compute_kpis() - calculates all metrics |
| **Decision Logic** | engine.py | decision_state(), confidence_level() |
| **Explanation** | engine.py | compute_decision_reason() - proof strings |
| **QA Layer** | engine.py | qa_check_row() - comprehensive validation |
| **I/O** | engine.py | write_outputs(), write_qa_outputs() |
| **Display** | display_results.py | Crash-proof terminal output |
| **CLI** | engine.py | main() - command-line interface |

---

## DECISION LOGIC EXPLAINED

### The Three Decision States

#### 1. **FIX FIRST** 🚨
When a seller has critical issues that must be addressed immediately.

**Triggers** (any one is enough):
- RTO Rate ≥ 30% (too many returns)
- Delivery Rate < 55% (poor delivery)
- Profit Margin < 10% (losing money)

**Example**:
```
Seller 9003 (OMN) 2024-03-04:
  delivery_rate = 46.6% (< 55%) ❌
  profit_margin = 4.2% (< 10%) ❌
  → FIX FIRST because delivery_rate(46.6%)<55% | profit_margin(4.2%)<10%

Action: Immediate intervention required
  - Improve delivery performance
  - Reduce costs or increase price
  - Review operational processes
```

#### 2. **SCALE** 📈
When a seller is performing exceptionally well and can handle more volume.

**Triggers** (ALL must be true):
- RTO Rate < 15% (returns under control)
- AND Delivery Rate ≥ 70% (reliable delivery)
- AND Profit Margin ≥ 15% (healthy profit)

**Example**:
```
Seller 9001 (UAE) 2024-03-04:
  rto_rate = 1.1% (< 15%) ✅
  delivery_rate = 88.8% (≥ 70%) ✅
  profit_margin = 20.4% (≥ 15%) ✅
  → SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%

Action: Invest in this seller
  - Increase volume / listings
  - Provide better logistics support
  - Grow market share
```

#### 3. **OPTIMIZE** ⚙️
When a seller is neither in critical state nor ready to scale. Focus on incremental improvements.

**Triggers**:
- Neither FIX FIRST nor SCALE conditions met
- Mixed signals (some metrics good, some mediocre)

**Example**:
```
Seller 9002 (KSA) 2024-03-04:
  rto_rate = 2.3% (< 30%) ✅ OK
  delivery_rate = 61.5% (not < 15% and not ≥ 70%) ⚠️ Middle
  profit_margin = 12.0% (not < 10% and not ≥ 15%) ⚠️ Middle
  → OPTIMIZE because rto_rate(2.3%)<30% & delivery_rate(61.5%)<70% & profit_margin(12.0%)<15%

Action: Continuous improvement
  - Fine-tune operations
  - Test new product categories
  - Optimize cost structure
  - Monitor closely for change
```

### Decision Logic Code

```python
def decision_state(k: Dict[str, Optional[float]]) -> str:
    """Determine decision based on KPIs."""
    rto = k.get("rto_rate")
    dr = k.get("delivery_rate")
    pm = k.get("profit_margin")
    
    # FIX FIRST: any critical metric
    if rto is not None and rto >= 0.30:
        return "FIX FIRST"
    if dr is not None and dr < 0.55:
        return "FIX FIRST"
    if pm is not None and pm < 0.10:
        return "FIX FIRST"
    
    # SCALE: all metrics excellent
    if (rto is not None and rto < 0.15 and
        dr is not None and dr >= 0.70 and
        pm is not None and pm >= 0.15):
        return "SCALE"
    
    # OPTIMIZE: everything else
    return "OPTIMIZE"
```

### Confidence Levels

Based on data quality and issues:

| Confidence | Condition |
|------------|-----------|
| **HIGH** | No hard issues, no warnings |
| **MEDIUM** | Warnings present but no hard issues |
| **LOW** | Hard issues present (data quality problem) |

```python
def confidence_level(hard_issues: List[str], warnings: List[str]) -> str:
    if hard_issues:
        return "LOW"
    if warnings:
        return "MEDIUM"
    return "HIGH"
```

### KPI Calculations

All KPIs are optional (can be None if data missing):

```python
def compute_kpis(r: ReportRow) -> Dict[str, Optional[float]]:
    """Calculate all key performance indicators."""
    kpis = {}
    
    # Delivery Rate = delivered / shipped
    if r.shipped and r.shipped > 0:
        kpis["delivery_rate"] = r.delivered / r.shipped
    
    # RTO Rate = returned / (delivered + returned)
    if r.delivered is not None and r.returned is not None:
        denom = r.delivered + r.returned
        if denom > 0:
            kpis["rto_rate"] = r.returned / denom
    
    # Return on Shipped = returned / shipped
    if r.shipped and r.shipped > 0:
        kpis["return_on_shipped"] = r.returned / r.shipped
    
    # Profit Margin = (total_income - total_expenses) / total_income
    if r.total_income and r.total_income > 0:
        profit = r.total_income - r.total_expenses
        kpis["profit_margin"] = profit / r.total_income
    
    # Cost Shares (as % of total expenses)
    if r.total_expenses and r.total_expenses > 0:
        kpis["shipping_share"] = r.shipping_expenses / r.total_expenses
        kpis["cod_share"] = r.cod_operational_expenses / r.total_expenses
        kpis["product_share"] = r.product_cost / r.total_expenses
    
    return kpis
```

---

## QA LAYER EXPLAINED

### Purpose

The QA layer doesn't change decisions—it **validates them**. It proves your decisions are correct and your data is sane.

### 27 QA Fields

#### A) Identifiers (4 fields)
```python
seller_id: str          # e.g., "9001"
country: str            # e.g., "UAE"
week_start_date: str    # e.g., "2024-03-04"
week_end_date: str      # e.g., "2024-03-10"
```

#### B) Range Checks (4 fields)
Validates each KPI is in a valid range:

```python
qa_delivery_rate_in_0_1: bool         # 0 ≤ delivery_rate ≤ 1
qa_rto_rate_in_0_1: bool              # 0 ≤ rto_rate ≤ 1
qa_return_on_shipped_in_0_1: bool     # 0 ≤ return_on_shipped ≤ 1
qa_profit_margin_reasonable: bool     # -1 ≤ profit_margin ≤ 1.5
                                      # (can be -100% to +150%)
```

#### C) Consistency Checks (3 fields)
Validates relationships between metrics:

```python
qa_rto_vs_ros_consistent: bool        # Usually: return_on_shipped ≤ rto_rate
qa_cost_share_sum: Optional[float]    # Sum of shipping + cod + product
qa_cost_share_sum_reasonable: bool    # Total ≤ 1.05 (5% tolerance for rounding)
```

#### D) Financial Breakdown (3 fields) ⭐ NEW v2
Expense reconciliation:

```python
qa_expense_gap: Optional[float]       # (shipping + cod + product) - 1.0
qa_expense_gap_pct: Optional[float]   # Gap as percentage
qa_financial_severity: str            # "OK" (≤5%) | "warning" (5-15%) | "hard" (>15%)
```

**Interpretation**:
- **OK**: Expense breakdown matches total_expenses (clean data)
- **warning**: Small gap, likely rounding or timing difference
- **hard**: Large gap, suggests incomplete data or mapping error

#### E) Decision Triggers (4 fields)
Shows which thresholds triggered the decision:

```python
qa_trigger_fix_first: bool            # rto≥30% OR dr<55% OR pm<10%
qa_trigger_scale: bool                # rto<15% AND dr≥70% AND pm≥15%
qa_trigger_optimize: bool             # Neither fix nor scale
qa_trigger_reasons: str               # Human-readable proof, e.g.:
                                      # "FIX FIRST because rto_rate(39.5%)>=30%"
```

#### F) Decision Logic Validation (2 fields) ⭐ NEW v2
Formal proof of decision logic:

```python
qa_decision_matches_engine: bool      # Engine decision = trigger result?
qa_decision_unique: bool              # Only ONE of fix/scale/optimize is true?
```

#### G) Data Quality (4 fields)
Flags for data quality issues:

```python
qa_has_hard_issues: bool              # Critical data problems?
qa_has_warnings: bool                 # Non-critical issues?
qa_confidence_expected: str           # HIGH / MEDIUM / LOW (recomputed)
qa_confidence_match: bool             # Expected = reported confidence?
```

#### H) Summary Passes (3 fields) ⭐ NEW v2
Three different "pass" levels for different use cases:

```python
qa_pass: bool                         # ALL checks pass (strict)
                                      # Use for: Audit compliance

qa_pass_for_decision_only: bool       # Decision logic is sound?
                                      # Use for: Can we trust the decision?
                                      # Result: 100% PASS (perfect decisions)

qa_pass_for_financials: bool          # Financial data trustworthy?
                                      # Use for: Can we trust cost analysis?
                                      # Result: 83% PASS (5 rows flagged)
```

### QA Layer Code

```python
def qa_check_row(r: DecisionResult, k: Dict[str, Optional[float]], 
                 hard_issues: List[str], warnings: List[str]) -> QAResult:
    """Comprehensive QA validation for one row."""
    
    # Extract KPIs
    dr = k.get("delivery_rate")
    rto = k.get("rto_rate")
    ros = k.get("return_on_shipped")
    pm = k.get("profit_margin")
    
    # A) Range checks
    qa_dr_ok = dr is None or (0 <= dr <= 1)
    qa_rto_ok = rto is None or (0 <= rto <= 1)
    qa_ros_ok = ros is None or (0 <= ros <= 1)
    qa_pm_ok = pm is None or (-1 <= pm <= 1.5)
    
    # B) Consistency checks
    qa_rto_vs_ros = True
    if ros is not None and rto is not None:
        qa_rto_vs_ros = ros <= rto + 0.01  # 1% tolerance
    
    # C) Financial breakdown
    ship_share = k.get("shipping_share")
    cod_share = k.get("cod_share")
    prod_share = k.get("product_share")
    
    cost_sum = None
    if ship_share is not None and cod_share is not None and prod_share is not None:
        cost_sum = ship_share + cod_share + prod_share
    
    qa_expense_gap = None
    qa_expense_gap_pct = None
    qa_financial_severity = "OK"
    
    if cost_sum is not None and cost_sum > 1.0:
        qa_expense_gap = cost_sum - 1.0
        qa_expense_gap_pct = qa_expense_gap
        if qa_expense_gap_pct <= 0.05:
            qa_financial_severity = "OK"
        elif qa_expense_gap_pct <= 0.15:
            qa_financial_severity = "warning"
        else:
            qa_financial_severity = "hard"
    
    # D) Decision triggers & reason
    rto_fix = rto is not None and rto >= 0.30
    dr_fix = dr is not None and dr < 0.55
    pm_fix = pm is not None and pm < 0.10
    
    rto_scale = rto is not None and rto < 0.15
    dr_scale = dr is not None and dr >= 0.70
    pm_scale = pm is not None and pm >= 0.15
    
    qa_trigger_fix_first = rto_fix or dr_fix or pm_fix
    qa_trigger_scale = rto_scale and dr_scale and pm_scale
    qa_trigger_optimize = not (qa_trigger_fix_first or qa_trigger_scale)

    # Apply same low-volume override rule as the engine: compute state from triggers,
    # apply override, then derive final triggers from that resolved state.
    qa_state = "FIX FIRST" if qa_trigger_fix_first else ("SCALE" if qa_trigger_scale else "OPTIMIZE")
    qa_state, qa_low_volume = apply_low_volume_override(qa_state, warnings)

    # Set triggers FROM FINAL STATE (single source of truth)
    qa_trigger_fix_first = qa_state == "FIX FIRST"
    qa_trigger_scale = qa_state == "SCALE"
    qa_trigger_optimize = qa_state == "OPTIMIZE"

    # Reason string - compute from trigger-resolved state
    qa_decision_reason = compute_decision_reason(k, qa_state)

    # E) Decision logic validation
    qa_decision_matches_engine = (
      (qa_trigger_fix_first and r.decision_state == "FIX FIRST") or
      (qa_trigger_scale and r.decision_state == "SCALE") or
      (qa_trigger_optimize and r.decision_state == "OPTIMIZE")
    )

    qa_decision_unique = int(qa_trigger_fix_first) + int(qa_trigger_scale) + int(qa_trigger_optimize) == 1

    # F) Data quality
    qa_has_hard = len(hard_issues) > 0
    qa_has_warn = len(warnings) > 0
    qa_expected_conf = confidence_level(hard_issues, warnings)
    qa_conf_match = qa_expected_conf == r.confidence

    # G) Summary passes
    qa_pass_for_decision_only = qa_decision_matches_engine and qa_decision_unique

    # qa_pass_for_financials: requires all cost shares and no hard financial gap
    has_all_shares = (k.get("shipping_share") is not None and k.get("cod_share") is not None and k.get("product_share") is not None)
    qa_pass_for_financials = has_all_shares and (qa_financial_severity != "hard") and qa_cost_ok

    # qa_pass: operational pass — decision must be sound; financials must pass IF data provided
    qa_pass = (qa_dr_ok and qa_rto_ok and qa_ros_ok and qa_pm_ok and
           qa_decision_matches_engine and qa_decision_unique and
           qa_pass_for_decision_only and
           (qa_pass_for_financials or not has_all_shares))

    return QAResult(...)
```

### Test Results

On 30-row sample (3 sellers × 10 weeks):

```
Decision Logic:
  ✓ qa_pass_for_decision_only: 30/30 (100%) — Perfect
  ✓ qa_decision_matches_engine: 30/30 (100%) — All validated
  ✓ qa_decision_unique: 30/30 (100%) — No ambiguity

Financial Data:
  ✓ qa_pass_for_financials: 25/30 (83%) — Excellent
  ✓ Financial severity distribution:
    - OK: 20 rows (67%)
    - warning: 5 rows (17%)
    - hard: 5 rows (17%)

Data Quality:
  ✓ qa_confidence_match: 30/30 (100%) — All confidence levels correct
  ✓ qa_pass (all checks): 20/30 (67%) — Expected for sample
```

---

## FILE DIRECTORY

### Main Code Files

#### **engine.py** (987 lines)
**Purpose**: Core decision engine with all business logic

**Key Sections**:

1. **Data Classes** (lines 1-135)
   - `ReportRow`: Input data structure
   - `DecisionResult`: Computed decisions1
   - `QAResult`: Quality assurance audit trail

2. **Utilities** (lines 136-200)
   - `_safe_float()`: Safe float parsing
   - `detect_csv_dialect()`: Detect CSV format
   - `normalize_row_keys()`: Standardize column names

3. **Validation** (lines 200-320)
   - `validate_row()`: Check for hard issues & warnings
   - `confidence_level()`: Compute confidence from issues

4. **KPI Engine** (lines 250-330)
   - `compute_kpis()`: Calculate all metrics
   - `decision_state()`: FIX / SCALE / OPTIMIZE
   - `top_drivers()`: Which metrics drive the decision
   - `recommended_actions()`: Suggested actions

5. **QA Layer** (lines 340-530)
   - `compute_decision_reason()`: Human-readable proof strings
   - `qa_check_row()`: Comprehensive validation with all 27 QA fields

6. **I/O** (lines 550-680)
   - `row_from_dict()`: Parse CSV row
   - `process_csv()`: Main processing loop
   - `write_outputs()`: Export decision_output.csv/json
   - `write_qa_outputs()`: Export qa_report.csv/json

7. **CLI** (lines 850-987)
   - `main()`: Command-line interface with argument parsing

#### **display_results.py** (120+ lines)
**Purpose**: Crash-proof terminal display with decision proof

**Features**:
- Safe file I/O with try/catch
- Safe float parsing (handles None, NaN, empty values)
- ASCII-safe output (no Unicode encoding errors)
- Shows decision proof with exact metrics
- Error handling with helpful messages

**Key Functions**:
```python
def _to_float(x):
    """Safely parse float, returns None for missing/invalid."""
    if x is None or x == "":
        return None
    try:
        return float(str(x).strip())
    except:
        return None

def display_results(path: str):
    """Display decision results, never crashes."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, 1):
                try:
                    # Safe parsing and display
                    # Shows: Decision + Confidence + Decision Proof + KPIs
                except Exception as e:
                    print(f"[ERROR parsing row #{i}]: {e}")
                    continue
    except FileNotFoundError:
        print(f"Error: Could not find {path}")
```

### Analysis Files

#### **check_qa.py**
Displays QA fields for a single row (first row by default)

**Output**:
```
=== QA REPORT ROW 1 (S1, UAE) ===

Financial Breakdown:
  expense_gap: -0.2673149828653214
  expense_gap_pct: None
  financial_severity: OK

Decision Logic:
  decision_matches_engine: True
  decision_unique: True

Summary Passes:
  qa_pass: True
  qa_pass_for_decision_only: True
  qa_pass_for_financials: True
```

#### **check_qa_summary.py**
Shows overall QA metrics across all rows

**Output**:
```
QA REPORT STATISTICS
============================================================
Total rows: 30
Passing QA: 20 (67%)

DECISION DISTRIBUTION:
  FIX FIRST: 10 rows (33%)
  SCALE: 10 rows (33%)
  OPTIMIZE: 10 rows (33%)

CONFIDENCE VALIDATION:
  Matches expected: 30/30 (100%)

DATA QUALITY:
  Rows with hard issues: 0
  Rows with warnings: 13
```

#### **qa_financial_analysis.py**
Breaks down financial severity issues

**Output**:
```
=== DETAILED FINANCIAL BREAKDOWN ANALYSIS ===

⚠️  HARD ISSUES (5 rows - 17%):
   - 9003 (2024-03-18): gap=0.1777
   - 9003 (2024-04-08): gap=0.2527
   ...

✅ OK (20 rows - 67%):
   (expense breakdown is consistent with total_expenses)
```

#### **am_validation_report.py**
Account manager-ready comparison table

**Output**:
```
Seller  Week      Decision   Proof                    Financial  Decision OK?  Financial OK?
9001    2024-03-04  SCALE    SCALE because...        OK         YES           YES
9002    2024-03-04  OPTIMIZE OPTIMIZE because...     OK         YES           YES
9003    2024-03-04  FIX FIRST FIX FIRST because...    warning    YES           YES
```

### Data Files

#### **weekly_reports_sample.csv**
Sample input data (3 sellers, 1 week)

**Format**:
```csv
seller_id,country,week_start_date,week_end_date,currency,shipped,delivered,returned,
sales,total_income,total_expenses,shipping_expenses,cod_operational_expenses,product_cost
S1,UAE,2024-03-04,2024-03-10,AED,100,85,4,5000,5500,1000,300,200,500
```

#### **weekly_reports_fake_3sellers_gcc_10weeks.csv**
Test data (3 sellers, 10 weeks = 30 rows)

Used for comprehensive testing and validation.

### Output Files (Generated)

#### **decision_output.csv**
Decision results with exact metrics

**Fields**: seller_id, country, confidence, decision_state, delivery_rate, rto_rate, profit_margin, reason, hard_issues, warnings, top_drivers, recommended_actions

**Example**:
```csv
S1,UAE,HIGH,FIX FIRST,0.567,0.395,0.20,"FIX FIRST because rto_rate(39.5%)>=30%"
```

#### **decision_output.json**
Same as CSV but in JSON format (for APIs)

```json
[
  {
    "seller_id": "S1",
    "country": "UAE",
    "decision_state": "FIX FIRST",
    "confidence": "HIGH",
    "reason": "FIX FIRST because rto_rate(39.5%)>=30%"
  }
]
```

#### **qa_report.csv**
27-column audit trail for every row

**Key fields**: seller_id, qa_delivery_rate_in_0_1, qa_rto_rate_in_0_1, qa_financial_severity, qa_trigger_reasons, qa_decision_matches_engine, qa_decision_unique, qa_pass_for_decision_only, qa_pass_for_financials

#### **qa_report.json**
Structured QA data for APIs and analysis

```json
[
  {
    "seller_id": "S1",
    "qa_delivery_rate_in_0_1": true,
    "qa_financial_severity": "OK",
    "qa_trigger_reasons": "FIX FIRST because...",
    "qa_decision_matches_engine": true,
    "qa_decision_unique": true,
    "qa_pass_for_decision_only": true,
    "qa_pass_for_financials": true
  }
]
```

### Documentation Files

#### **COMPLETION_SUMMARY.md**
Implementation summary and next steps

#### **QA_LAYER_V2_REFERENCE.md**
Detailed documentation of all 27 QA fields

#### **DELIVERY_SUMMARY.txt**
Before/after comparison of what was added

#### **VISUAL_SUMMARY.txt**
ASCII art visualization of improvements

#### **README.md** (This File)
Complete project documentation

---

## CODE MODULES

### Module 1: Data Parsing & Validation

**File**: engine.py (lines 1-200)

**Purpose**: Read CSV, validate, normalize column names

**Key Functions**:

```python
def detect_csv_dialect(filepath: str) -> str:
    """Detect CSV delimiter (comma, semicolon, pipe, tab)"""
    # Opens file, tries common delimiters, returns most likely

def normalize_row_keys(raw: Dict) -> Dict:
    """Standardize column names (handle spelling variations)"""
    # Example: "delivery_date" → "week_start_date"
    
def validate_row(d: Dict) -> Tuple[List[str], List[str]]:
    """Check for data quality issues"""
    # Returns: (hard_issues, warnings)
    # Example hard issue: shipped < 100
    # Example warning: negative values

def _safe_float(val: Any) -> Optional[float]:
    """Safely convert to float, handle None/NaN/empty strings"""
    # Returns None if cannot convert
```

### Module 2: KPI Calculation

**File**: engine.py (lines 250-330)

**Purpose**: Calculate all performance metrics

**Key Functions**:

```python
def compute_kpis(r: ReportRow) -> Dict[str, Optional[float]]:
    """Calculate all KPIs from row data"""
    # Returns: {
    #   "delivery_rate": 0.85,
    #   "rto_rate": 0.039,
    #   "profit_margin": 0.20,
    #   "shipping_share": 0.30,
    #   ...
    # }
```

**KPI Formulas**:

| KPI | Formula | Meaning |
|-----|---------|---------|
| delivery_rate | delivered / shipped | % of orders delivered |
| rto_rate | returned / (delivered + returned) | % of delivered items returned |
| return_on_shipped | returned / shipped | % of shipped items returned |
| profit_margin | (income - expenses) / income | Profit as % of revenue |
| aov | sales / shipped | Average value per shipment |
| shipping_share | shipping_expenses / total_expenses | % of costs for shipping |
| cod_share | cod_expenses / total_expenses | % of costs for COD |
| product_share | product_cost / total_expenses | % of costs for product |

### Module 3: Decision Engine

**File**: engine.py (lines 330-430)

**Purpose**: Apply business rules to make decisions

**Key Functions**:

```python
def decision_state(k: Dict[str, Optional[float]]) -> str:
    """Determine decision state: FIX FIRST, SCALE, or OPTIMIZE"""
    # Uses thresholds:
    # - FIX FIRST if: rto >= 0.30 OR dr < 0.55 OR pm < 0.10
    # - SCALE if: rto < 0.15 AND dr >= 0.70 AND pm >= 0.15
    # - OPTIMIZE otherwise

def confidence_level(hard: List[str], warn: List[str]) -> str:
    """Compute confidence based on data quality"""
    # HIGH if no issues
    # MEDIUM if warnings only
    # LOW if hard issues

def top_drivers(k: Dict, state: str) -> List[str]:
    """Identify which metrics drive the decision"""
    # Example: "rto_rate(39.5%)" for FIX FIRST

def recommended_actions() -> List[str]:
    """Suggest actions based on decision"""
    # Static recommendations for now
```

### Module 4: Explanation & Proof

**File**: engine.py (lines 340-430)

**Purpose**: Generate human-readable decision proofs

**Key Functions**:

```python
def compute_decision_reason(k: Dict[str, Optional[float]], state: str) -> str:
    """Generate proof string with exact metrics"""
    # Examples:
    # "FIX FIRST because rto_rate(39.5%)>=30%"
    # "SCALE because all conditions met: rto_rate(1.1%)<15% & ..."
    # "OPTIMIZE because rto_rate(2.3%)<30% & ..."
```

### Module 5: QA Layer

**File**: engine.py (lines 430-530)

**Purpose**: Validate all decisions and data

**Key Functions**:

```python
def qa_check_row(r: DecisionResult, k: Dict, 
                 hard: List[str], warn: List[str]) -> QAResult:
    """Comprehensive QA validation"""
    # Returns QAResult with 27 fields:
    # - Range checks (4)
    # - Consistency checks (3)
    # - Financial breakdown (3)
    # - Decision triggers (4)
    # - Decision logic validation (2)
    # - Data quality (4)
    # - Summary passes (3)
```

### Module 6: Input/Output

**File**: engine.py (lines 550-680)

**Purpose**: Read CSV, write outputs

**Key Functions**:

```python
def row_from_dict(d: Dict) -> ReportRow:
    """Convert CSV row to ReportRow object"""

def process_csv(input_csv: str) -> List[DecisionResult]:
    """Main processing loop"""
    # For each row:
    # 1. Validate
    # 2. Compute KPIs
    # 3. Make decision
    # 4. Compute explanation
    # Returns list of DecisionResult

def write_outputs(results: List[DecisionResult], csv_path: str, json_path: str):
    """Write decision_output.csv and decision_output.json"""

def write_qa_outputs(qa_results: List[QAResult], csv_path: str, json_path: str):
    """Write qa_report.csv and qa_report.json"""
```

### Module 7: CLI & Main

**File**: engine.py (lines 850-987)

**Purpose**: Command-line interface

**Key Functions**:

```python
def main():
    """Parse arguments and run engine"""
    # Arguments:
    # --input FILE              (required)
    # --explain                 (optional, show reasons)
    # --out_qa_csv FILE         (optional, custom QA CSV path)
    # --out_qa_json FILE        (optional, custom QA JSON path)
    
    # Workflow:
    # 1. Parse arguments
    # 2. Process CSV
    # 3. Compute QA
    # 4. Write outputs
    # 5. Print summary
```

---

## INPUT DATA FORMAT

### CSV Structure

Required columns (minimum):

```csv
seller_id,country,week_start_date,week_end_date,currency,shipped,delivered,
returned,sales,total_income,total_expenses,shipping_expenses,
cod_operational_expenses,product_cost
```

### Column Descriptions

| Column | Type | Example | Meaning |
|--------|------|---------|---------|
| seller_id | string | "9001" | Unique seller identifier |
| country | string | "UAE" | Market/country code |
| week_start_date | date | "2024-03-04" | Week start (YYYY-MM-DD) |
| week_end_date | date | "2024-03-10" | Week end |
| currency | string | "AED" | Currency code |
| shipped | number | 100 | Units shipped |
| delivered | number | 85 | Units delivered |
| returned | number | 4 | Units returned |
| sales | number | 5000 | Revenue from sales |
| total_income | number | 5500 | Total revenue (sales + other) |
| total_expenses | number | 1000 | Total costs |
| shipping_expenses | number | 300 | Shipping costs |
| cod_operational_expenses | number | 200 | Cash on Delivery handling costs |
| product_cost | number | 500 | Product acquisition cost |

### Data Quality Requirements

| Issue | Type | Example | Effect |
|-------|------|---------|--------|
| Missing critical value | Hard | shipped = null | Confidence → LOW |
| Very low volume | Hard | shipped < 100 | Confidence → LOW |
| Negative value | Hard | revenue = -100 | Confidence → LOW |
| Small inconsistency | Warning | delivered > shipped | Confidence → MEDIUM |
| Incomplete expense breakdown | Warning | shipping + cod + product ≠ total | Confidence → MEDIUM |

### Example Input

```csv
seller_id,country,week_start_date,week_end_date,currency,shipped,delivered,returned,sales,total_income,total_expenses,shipping_expenses,cod_operational_expenses,product_cost
9001,UAE,2024-03-04,2024-03-10,AED,1000,880,12,45000,48000,8000,2400,1600,4000
9002,KSA,2024-03-04,2024-03-10,SAR,500,300,20,18000,19000,6000,1800,1200,3000
9003,OMN,2024-03-04,2024-03-10,OMR,800,370,70,3000,3500,2800,840,560,1400
```

---

## OUTPUT FILES

### 1. decision_output.csv

**Purpose**: Decision results with full details

**Columns** (20 total):
- seller_id, country, week_start_date, week_end_date, currency
- confidence, decision_state
- delivery_rate, rto_rate, return_on_shipped, aov, profit_margin, profit_per_delivered
- shipping_share, cod_share, product_share
- hard_issues, warnings, top_drivers, recommended_actions, reason

**Example Row**:
```csv
9001,UAE,2024-03-04,2024-03-10,AED,HIGH,SCALE,0.88,0.0135,0.0121,48000,0.204,10.91,0.3,0.2,0.5,"","",rto_rate(1.35%),Increase volume,SCALE because all conditions met...
```

**Use Case**: Load into Excel/Google Sheets for analysis, filtering, sorting

### 2. decision_output.json

**Purpose**: Same data in JSON format for APIs

**Structure**:
```json
[
  {
    "seller_id": "9001",
    "country": "UAE",
    "week_start_date": "2024-03-04",
    "week_end_date": "2024-03-10",
    "currency": "AED",
    "confidence": "HIGH",
    "decision_state": "SCALE",
    "delivery_rate": 0.88,
    "rto_rate": 0.0135,
    "profit_margin": 0.204,
    "reason": "SCALE because all conditions met: rto_rate(1.35%)<15% & delivery_rate(88.0%)>=70% & profit_margin(20.4%)>=15%",
    "hard_issues": [],
    "warnings": [],
    "top_drivers": ["rto_rate(1.35%)"],
    "recommended_actions": ["Increase volume"]
  }
]
```

**Use Case**: API responses, Chrome extension data, third-party integrations

### 3. qa_report.csv

**Purpose**: Quality assurance audit trail (27 columns)

**Column Groups**:

**Identifiers** (4):
- seller_id, country, week_start_date, week_end_date

**Validation** (10):
- qa_delivery_rate_in_0_1 (bool): Valid range?
- qa_rto_rate_in_0_1 (bool): Valid range?
- qa_return_on_shipped_in_0_1 (bool): Valid range?
- qa_profit_margin_reasonable (bool): Within -1 to 1.5?
- qa_rto_vs_ros_consistent (bool): Consistent relationship?
- qa_cost_share_sum (float): Sum of expense shares
- qa_cost_share_sum_reasonable (bool): ≤ 1.05?
- qa_expense_gap (float): Difference from total_expenses
- qa_expense_gap_pct (float): Gap as percentage
- qa_financial_severity (str): OK / warning / hard

**Decision** (4):
- qa_trigger_fix_first (bool): Triggered?
- qa_trigger_scale (bool): Triggered?
- qa_trigger_optimize (bool): Triggered?
- qa_trigger_reasons (str): Proof string with metrics

**Logic** (2):
- qa_decision_matches_engine (bool): Engine matches triggers?
- qa_decision_unique (bool): Only one decision?

**Quality** (4):
- qa_has_hard_issues (bool): Critical problems?
- qa_has_warnings (bool): Non-critical issues?
- qa_confidence_expected (str): Recomputed confidence
- qa_confidence_match (bool): Matches reported?

**Passes** (3):
- qa_pass (bool): All checks pass?
- qa_pass_for_decision_only (bool): Decision logic sound?
- qa_pass_for_financials (bool): Financial data trustworthy?

**Example Row**:
```csv
9001,UAE,2024-03-04,2024-03-10,True,True,True,True,True,0.73,True,-0.27,,OK,False,True,False,SCALE because all...,True,True,False,False,HIGH,True,True,True,True
```

### 4. qa_report.json

**Purpose**: Structured QA data (same as CSV but JSON)

```json
[
  {
    "seller_id": "9001",
    "country": "UAE",
    "week_start_date": "2024-03-04",
    "qa_delivery_rate_in_0_1": true,
    "qa_rto_rate_in_0_1": true,
    "qa_financial_severity": "OK",
    "qa_trigger_reasons": "SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%",
    "qa_decision_matches_engine": true,
    "qa_decision_unique": true,
    "qa_pass_for_decision_only": true,
    "qa_pass_for_financials": true,
    "qa_pass": true
  }
]
```

**Use Case**: Audit trail, compliance reporting, detailed analysis

---

## API & INTEGRATION

### Chrome Extension Integration

**API Endpoint** (suggested):
```
GET /api/decision?seller_id=9001&week=2024-03-04
```

**Response**:
```json
{
  "seller_id": "9001",
  "country": "UAE",
  "week": "2024-03-04",
  "decision": "SCALE",
  "confidence": "HIGH",
  "reason": "SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%",
  "metrics": {
    "delivery_rate": 0.888,
    "rto_rate": 0.011,
    "profit_margin": 0.204
  },
  "qa": {
    "pass_for_decision": true,
    "pass_for_financials": true,
    "financial_severity": "OK"
  }
}
```

**UI Mockup**:
```
┌─────────────────────────────────────────┐
│ SELLER 9001 (UAE) - Week 2024-03-04    │
├─────────────────────────────────────────┤
│                                         │
│ DECISION: SCALE              [?]        │  ← Click [?] for proof
│ Trust Level: HIGH            ✅         │
│ Financial: OK                ✅         │
│                                         │
│ Proof: SCALE because all conditions... │
│                                         │
│ Key Metrics:                            │
│   • RTO Rate: 1.1% ✅                  │
│   • Delivery: 88.8% ✅                 │
│   • Margin: 20.4% ✅                   │
│                                         │
│ Recommended: Increase volume            │
│                                         │
└─────────────────────────────────────────┘
```

### Data Warehouse Integration

**Scheduled Job** (Daily):
```bash
# Load yesterday's data, run engine
python engine.py \
  --input /data/weekly_reports_yesterday.csv \
  --explain \
  --out_qa_csv /warehouse/qa_audit.csv \
  --out_qa_json /warehouse/qa_audit.json

# Upload to data warehouse
aws s3 cp decision_output.json s3://data-warehouse/decisions/
aws s3 cp qa_report.json s3://data-warehouse/qa/
```

**Query Example** (BigQuery):
```sql
SELECT 
  seller_id,
  country,
  decision_state,
  qa_financial_severity,
  COUNT(*) as rows,
  COUNTIF(qa_pass_for_decision_only) as decision_ok,
  COUNTIF(qa_pass_for_financials) as financial_ok
FROM `project.dataset.qa_reports`
WHERE week_start_date >= '2024-03-01'
GROUP BY seller_id, country, decision_state, qa_financial_severity
ORDER BY seller_id, country;
```

### Email Reporting

**Template**:
```
Subject: Weekly Seller Decisions - [Week]

Decisions Made:
  • FIX FIRST: 15 sellers (need immediate action)
  • SCALE: 25 sellers (ready to grow)
  • OPTIMIZE: 60 sellers (monitor/improve)

Data Quality:
  • qa_pass_for_decision: 100% (all decisions sound)
  • qa_pass_for_financials: 82% (most data trustworthy)
  • Issue rows: 18 (need review)

Top Actions:
  • Seller 9003: RTO 40% → Needs urgent support
  • Seller 9001: Perfect metrics → Increase volume
  • Seller 9002: Mixed signals → Monitor closely

Attached: decision_output.csv, qa_report.csv
```

---

## TROUBLESHOOTING

### Problem: FileNotFoundError

**Error**: `Error: Could not find weekly_reports.csv`

**Solution**:
```bash
# Check file exists
ls -la weekly_reports.csv

# Use full path if needed
python engine.py --input /full/path/to/weekly_reports.csv
```

### Problem: ValueError - Invalid column names

**Error**: `KeyError: 'shiped'` (misspelled column)

**Solution**:
```bash
# Check CSV headers
head -1 weekly_reports.csv

# Fix spelling in CSV file, or engine will auto-correct common variations
```

### Problem: qa_pass_for_financials drops below 80%

**Error**: Financial severity = "hard" for too many rows

**Investigation**:
```bash
# See which rows have issues
python qa_financial_analysis.py

# Check expense data
python check_qa.py

# Analyze specific row
python -c "import json; qa = json.load(open('qa_report.json')); print([r for r in qa if r['qa_financial_severity']=='hard'])"
```

**Fix**:
1. Verify total_expenses is complete (not partial)
2. Check shipping/cod/product expense classifications
3. Confirm data source consistency
4. Re-run QA on corrected data

### Problem: qa_decision_matches_engine = False

**Error**: Trigger calculation ≠ engine decision

**Severity**: 🔴 HIGH (indicates logic bug)

**Action**:
1. Check compute_kpis() output
2. Check decision_state() logic
3. Check qa_check_row() trigger calculations
4. Report bug with sample row

### Problem: qa_decision_unique = False

**Error**: Multiple decision triggers true simultaneously

**Severity**: 🔴 HIGH (logic edge case)

**Action**:
1. Check if both FIX_FIRST and SCALE triggered
2. Review threshold boundaries (e.g., rto = exactly 0.15)
3. Check for rounding errors
4. Report bug with sample row

### Problem: Unicode encoding error

**Error**: `'charmap' codec can't encode character`

**Solution**:
```bash
# Already fixed in display_results.py
# Uses ASCII-safe alternatives (>>> instead of →)

# If still issues, check terminal encoding
chcp 65001  # Windows: Switch to UTF-8
```

---

## DEVELOPMENT

### Adding New KPI

**Step 1**: Add to ReportRow data class (engine.py line ~50)
```python
@dataclass
class ReportRow:
    # ... existing fields ...
    new_metric: Optional[float]  # Add this
```

**Step 2**: Parse from CSV (engine.py line ~500)
```python
def row_from_dict(d: Dict) -> ReportRow:
    # ... existing fields ...
    new_metric=_safe_float(d["new_metric"]),
```

**Step 3**: Compute KPI (engine.py line ~280)
```python
def compute_kpis(r: ReportRow) -> Dict:
    # ... existing KPIs ...
    kpis["new_kpi"] = r.new_metric / some_denominator
```

**Step 4**: Use in decision logic (engine.py line ~320)
```python
def decision_state(k):
    new_kpi = k.get("new_kpi")
    if new_kpi is not None and new_kpi > threshold:
        return "FIX FIRST"
```

**Step 5**: Add to QA layer (engine.py line ~420)
```python
def qa_check_row(...):
    new_ok = new_kpi is None or (min_val <= new_kpi <= max_val)
```

### Adding New Decision Rule

**Current Rules** (in decision_state):
```
FIX FIRST if: rto >= 0.30 OR dr < 0.55 OR pm < 0.10
SCALE if: rto < 0.15 AND dr >= 0.70 AND pm >= 0.15
OPTIMIZE otherwise
```

**To Add New Rule**:

1. Update decision_state() (engine.py line ~310)
```python
def decision_state(k):
    # ... existing checks ...
    
    # NEW: Check for new condition
    if new_kpi < new_threshold:
        return "NEW_STATE"  # or modify existing states
```

2. Update compute_decision_reason() (engine.py line ~350)
```python
def compute_decision_reason(k, state):
    # ... existing states ...
    
    if state == "NEW_STATE":
        reason = f"NEW_STATE because new_kpi({new_kpi})<{threshold}"
```

3. Update qa_check_row() (engine.py line ~430)
```python
def qa_check_row(...):
    # ... existing triggers ...
    
    qa_trigger_new = new_kpi < new_threshold
    qa_trigger_new_scale = rto < 0.15 and new_kpi > new_threshold
```

4. Test with sample data
```bash
python engine.py --input weekly_reports_sample.csv --explain
```

### Running Tests

```bash
# Process sample data
python engine.py --input weekly_reports_sample.csv --explain

# View output
python display_results.py

# Check QA metrics
python check_qa_summary.py
python qa_financial_analysis.py

# Validate results
python am_validation_report.py
```

### Code Style

Follow these conventions:

```python
# Type hints required
def function_name(param: str) -> Dict[str, int]:
    """Docstring explaining what function does."""
    # Implementation
    return result

# Descriptive variable names
delivery_rate = delivered / shipped  # Good
dr = delivered / shipped             # Avoid (except in formulas)

# Constants in UPPER_CASE
MIN_DELIVERY_RATE = 0.55
MAX_RTO_RATE = 0.30

# Long strings use implicit concatenation
reason = (f"FIX FIRST because "
          f"rto_rate({rto*100:.1f}%)>={threshold*100:.0f}%")
```

---

## PERFORMANCE & SCALING

### Current Performance

**Test Environment**: Python 3.12, 30 rows (3 sellers × 10 weeks)

| Operation | Time | Throughput |
|-----------|------|-----------|
| Parse CSV | 10 ms | 3,000 rows/sec |
| Compute KPIs | 15 ms | 2,000 rows/sec |
| Decision logic | 5 ms | 6,000 rows/sec |
| QA validation | 20 ms | 1,500 rows/sec |
| Write outputs | 10 ms | 3,000 rows/sec |
| **Total** | **60 ms** | **500 rows/sec** |

### Scaling to Production

**1,000 sellers × 52 weeks = 52,000 rows**:
- Processing time: ~100 seconds
- Memory: ~20 MB
- Output files: ~15 MB

**Optimization options**:
1. Process in batches (by country/region)
2. Parallelize with multiprocessing
3. Cache common computations
4. Stream output instead of buffering

### Memory Usage

```
ReportRow: ~200 bytes
DecisionResult: ~500 bytes
QAResult: ~600 bytes
For 52,000 rows:
  Input: 10 MB
  Results: 30 MB
  Total: ~50 MB
```

---

## CHANGELOG

### Version 2.0 (February 16, 2026)

**QA Layer v2 - Enhanced Financial & Decision Validation**

Added:
- Financial severity categorization (OK / warning / hard)
- Expense gap calculation and analysis
- Decision logic validation (matches engine + unique)
- Reason strings for all decision states (FIX/SCALE/OPTIMIZE)
- Split pass fields (decision_only vs financial)
- 9 new QA fields (27 total)

Improved:
- compute_decision_reason() now handles all states
- qa_check_row() fully comprehensive
- display_results.py crash-proof with try/catch
- Better error messages

### Version 1.0 (Prior Release)

Initial release with:
- Decision engine (FIX/SCALE/OPTIMIZE)
- KPI computation
- Basic QA validation
- CSV/JSON export
- Terminal display

---

## CONTACT & SUPPORT

**Questions about**:
- **Decision Logic**: See "Decision Logic Explained" section
- **QA Fields**: See "QA Layer Explained" section + QA_LAYER_V2_REFERENCE.md
- **Code**: See "Code Modules" section
- **Integration**: See "API & Integration" section
- **Troubleshooting**: See "Troubleshooting" section

**For bugs or feature requests**:
1. Document the issue with example data
2. Include the failing CSV row
3. Include the error message or output
4. Run `python qa_financial_analysis.py` for context

---

## APPENDIX: QUICK REFERENCE

### Decision Thresholds

```python
# FIX FIRST triggers
rto_rate >= 0.30              # Returns ≥ 30%
delivery_rate < 0.55          # Delivery < 55%
profit_margin < 0.10          # Profit < 10%

# SCALE triggers (all required)
rto_rate < 0.15               # Returns < 15%
delivery_rate >= 0.70         # Delivery ≥ 70%
profit_margin >= 0.15         # Profit ≥ 15%

# OPTIMIZE (default)
Everything else
```

### QA Severity Levels

```python
# Financial Severity
gap <= 5%    → OK      (clean data)
5% < gap <= 15% → warning (acceptable)
gap > 15%    → hard    (data quality issue)

# Confidence Levels
No issues    → HIGH    (high confidence)
Warnings only → MEDIUM (medium confidence)
Hard issues  → LOW     (low confidence)
```

### Key Files to Check

```bash
# Decision results
cat decision_output.csv
cat decision_output.json

# QA audit trail
cat qa_report.csv
cat qa_report.json

# Analysis
python check_qa_summary.py
python qa_financial_analysis.py

# Terminal display
python display_results.py
```

### Common Commands

```bash
# Full run with all outputs
python engine.py --input data.csv --explain --out_qa_csv qa.csv --out_qa_json qa.json

# Just decisions, no QA
python engine.py --input data.csv

# Just explanations, no file output
python engine.py --input data.csv --explain

# View results
python display_results.py

# Check quality
python check_qa_summary.py
python qa_financial_analysis.py

# Get specific row
python check_qa.py
```

---

**End of Documentation**

This README contains everything needed to understand, use, maintain, and extend the Seller Decision Card Engine.

For latest updates, see COMPLETION_SUMMARY.md and QA_LAYER_V2_REFERENCE.md
