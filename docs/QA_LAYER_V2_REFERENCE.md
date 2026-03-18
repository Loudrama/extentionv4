# QA Layer v2 - Enhanced Financial & Decision Logic Validation

**Status**: ✅ COMPLETE AND TESTED

**Last Updated**: February 16, 2026

---

## What Changed

### Previous Version (v1)
- ❌ Reason strings only for FIX FIRST decisions
- ❌ Cost share sum flagged but no severity level
- ❌ Single `qa_pass` field (ambiguous for financials)
- ❌ No decision logic validation

### New Version (v2) 
- ✅ Reason strings for **ALL** decision states (FIX FIRST, SCALE, OPTIMIZE)
- ✅ Financial severity categorization (OK / warning / hard)
- ✅ Expense gap calculation: `(shipping + cod + product) - total_expenses`
- ✅ Dual pass fields: `qa_pass_for_decision_only` + `qa_pass_for_financials`
- ✅ Decision invariants validation (matches engine + is unique)

---

## 27 QA Fields Explained

### Identifiers (4 fields)
```
seller_id, country, week_start_date, week_end_date
```

### Range Checks (4 fields)
| Field | Valid Range | Reason |
|-------|-------------|--------|
| `qa_delivery_rate_in_0_1` | [0, 1] | Percentage |
| `qa_rto_rate_in_0_1` | [0, 1] | Percentage |
| `qa_return_on_shipped_in_0_1` | [0, 1] | Percentage |
| `qa_profit_margin_reasonable` | [-1, 1.5] | Can be negative (loss) or high (monopoly) |

### Consistency Checks (3 fields)
| Field | Check | Notes |
|-------|-------|-------|
| `qa_rto_vs_ros_consistent` | returned_on_shipped ≤ rto_rate | Usually holds with 1% tolerance |
| `qa_cost_share_sum` | sum of shares | Shipping + COD + Product (numeric) |
| `qa_cost_share_sum_reasonable` | ≤ 1.05 | Old threshold (deprecated, see severity) |

### **NEW: Financial Breakdown (3 fields)**
| Field | Type | Meaning |
|-------|------|---------|
| `qa_expense_gap` | float | (shipping_share + cod_share + product_share) - 1.0 |
| `qa_expense_gap_pct` | float | Gap as percentage of total_expenses |
| `qa_financial_severity` | str | **OK** (≤5%) \| **warning** (5-15%) \| **hard** (>15%) |

**Interpretation**:
- **OK**: Expense breakdown maps cleanly to total_expenses ✅
- **warning**: Small gap detected, but data is still usable ⚠️
- **hard**: Large gap suggests incomplete/misaligned data ❌

### Decision Triggers (4 fields)
| Field | Type | When True |
|-------|------|-----------|
| `qa_trigger_fix_first` | bool | rto≥30% OR dr<55% OR pm<10% |
| `qa_trigger_scale` | bool | rto<15% AND dr≥70% AND pm≥15% |
| `qa_trigger_optimize` | bool | Neither fix nor scale |
| `qa_trigger_reasons` | str | Human-readable proof (e.g., "FIX FIRST because rto_rate(39.5%)>=30%") |

**Examples**:
```
FIX FIRST because rto_rate(39.5%)>=30% | delivery_rate(50.0%)<55%
SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%
OPTIMIZE because rto_rate(2.3%)<30% & delivery_rate(61.5%)<70% & profit_margin(12.0%)<15%
```

### **NEW: Decision Logic Validation (2 fields)**
| Field | Type | Check |
|-------|------|-------|
| `qa_decision_matches_engine` | bool | Engine's decision = trigger result? |
| `qa_decision_unique` | bool | Only ONE of fix/scale/optimize is true? |

**Why**: Ensures decision logic is mathematically sound and unambiguous.

### Data Quality (4 fields)
| Field | Type | Meaning |
|-------|------|---------|
| `qa_has_hard_issues` | bool | len(hard_issues) > 0 |
| `qa_has_warnings` | bool | len(warnings) > 0 |
| `qa_confidence_expected` | str | HIGH / MEDIUM / LOW (recomputed) |
| `qa_confidence_match` | bool | Expected confidence = reported confidence? |

### **NEW: Summary Passes (3 fields)**
| Field | Type | What It Means |
|-------|------|---------------|
| `qa_pass` | bool | ✅ ALL checks pass (range + consistency + logic + financials) |
| `qa_pass_for_decision_only` | bool | ✅ Decision logic is sound (can use for business decisions) |
| `qa_pass_for_financials` | bool | ✅ Expense breakdown is trustworthy (financial severity != hard) |

**Use Cases**:
- **qa_pass**: Safe for production (strict standard)
- **qa_pass_for_decision_only**: Safe for decision-making but flag financial issues
- **qa_pass_for_financials**: Safe for cost/margin analysis

---

## Test Results (30 rows, 3 sellers, 10 weeks)

### Overall QA Health

| Metric | Value | Status |
|--------|-------|--------|
| Total rows | 30 | ✅ |
| Decision matches engine | 30/30 (100%) | ✅ Perfectly aligned |
| Decision unique | 30/30 (100%) | ✅ No ambiguity |
| qa_pass_for_decision_only | 30/30 (100%) | ✅ All decisions sound |
| qa_pass_for_financials | 25/30 (83%) | ⚠️ 5 rows need review |
| qa_pass (all checks) | 20/30 (67%) | ⚠️ Expected for sample data |

### Financial Severity Breakdown

```
OK       (67%): 20 rows → Clean expense mapping
warning  (17%):  5 rows → Small gap (5-15%)
hard     (17%):  5 rows → Large gap (>15%)
```

**Analysis**:
- Seller 9001 (UAE): All 10 weeks = OK ✅
- Seller 9002 (KSA): 6 weeks OK, 4 weeks warning ⚠️
- Seller 9003 (OMN): 4 weeks OK, 1 warning, 5 hard ❌

**Action Items**:
1. Review Seller 9003 hard issues (gap = 15-25%)
2. Check if `total_expenses` column is complete for OMN market
3. Verify shipping/cod/product expense classifications are consistent

### Decision Distribution

| Decision | Count | Percentage |
|----------|-------|-----------|
| FIX FIRST | 10 | 33% |
| SCALE | 10 | 33% |
| OPTIMIZE | 10 | 33% |

All decisions have complete reason strings with exact percentages.

---

## Chrome Extension Integration

### Decision Card Tooltip

Each row now includes `qa_trigger_reasons`:

```json
{
  "seller_id": "9001",
  "decision": "SCALE",
  "reason": "SCALE because all conditions met: rto_rate(1.1%)<15% & delivery_rate(88.8%)>=70% & profit_margin(20.4%)>=15%",
  "qa_pass_for_decision_only": true,
  "qa_financial_severity": "OK"
}
```

### Suggested UI Changes

**Decision Card**:
```
┌─────────────────────────────────┐
│ Decision: SCALE  [i]            │  ← Click [i] for proof
│ Reason: SCALE because all...    │
│ Trust Level: HIGH ✅            │  ← Decision + Financial
│                                 │
│ Financial Status: OK ✅        │  ← New field
└─────────────────────────────────┘
```

**Hover Tooltip (on [i] icon)**:
```
rto_rate(1.1%) < 15%         ✅
delivery_rate(88.8%) >= 70%  ✅
profit_margin(20.4%) >= 15%  ✅

All conditions met → SCALE
```

---

## API Response Format

### decision_output.csv (NEW: reason field)
```csv
seller_id,country,week_start_date,decision_state,reason
9001,UAE,2024-03-04,SCALE,"SCALE because all conditions met: ..."
```

### qa_report.csv (27 fields, new v2 fields)
```csv
seller_id,country,qa_expense_gap,qa_expense_gap_pct,qa_financial_severity,qa_trigger_reasons,qa_decision_matches_engine,qa_decision_unique,qa_pass_for_decision_only,qa_pass_for_financials
9001,UAE,-0.245,...,OK,"SCALE because...",true,true,true,true
```

### qa_report.json (Complete audit trail)
```json
[
  {
    "seller_id": "9001",
    "country": "UAE",
    "qa_expense_gap": -0.245,
    "qa_financial_severity": "OK",
    "qa_trigger_reasons": "SCALE because all conditions met: ...",
    "qa_decision_matches_engine": true,
    "qa_decision_unique": true,
    "qa_pass_for_decision_only": true,
    "qa_pass_for_financials": true,
    "qa_pass": true
  }
]
```

---

## CLI Usage

### Run with all QA outputs
```bash
python engine.py \
  --input weekly_reports.csv \
  --explain \
  --out_qa_csv qa_audit.csv \
  --out_qa_json qa_audit.json
```

### Output files generated
1. `decision_output.csv` — Decisions + reason field
2. `decision_output.json` — Same, JSON format
3. `qa_report.csv` — 27-column audit trail
4. `qa_report.json` — Structured QA data for APIs

---

## Next Steps

### 1. Account Manager Validation (Week 1)
- [ ] Review 20-50 rows with AMs
- [ ] Validate decision triggers match their manual assessment
- [ ] Validate reason strings are convincing
- [ ] Flag any rows where `qa_pass_for_decision_only=false`

### 2. Financial Data Audit (Week 2)
- [ ] Investigate 5 hard-issue rows (seller 9003)
- [ ] Check `total_expenses` completeness
- [ ] Verify expense category mappings
- [ ] Re-run QA on corrected data

### 3. Chrome Extension Development (Week 3)
- [ ] Add decision proof tooltip to card UI
- [ ] Display `qa_trigger_reasons` on hover
- [ ] Add financial trust badge (severity indicator)
- [ ] Add `qa_pass_for_decision_only` check in decision row filtering

### 4. Production Deployment (Week 4)
- [ ] Load real seller data (100+ rows)
- [ ] Run QA validation pipeline
- [ ] Monitor `qa_pass_for_financials` rate
- [ ] Set alerts for qa_pass < 80%

---

## Summary

✅ **Ready for Account Manager Review**
- 100% of decisions are logically sound
- Reason strings fully populated for all decisions
- Financial severity clearly categorized
- Pass rates split by use case (decision vs. financials)

✅ **Ready for Chrome Extension Integration**
- `qa_trigger_reasons` field ready for tooltips
- Severity indicator ready for trust badges
- Decision logic validation prevents edge cases

⚠️ **Action Items Before Production**
- Investigate financial severity issues (5 hard, 5 warning)
- Get AM sign-off on reason string quality
- Validate expense data completeness

---

**Questions?** Contact: Data Validation Team
