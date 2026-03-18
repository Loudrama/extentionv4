#!/usr/bin/env python
"""Display decision card results in human-friendly format (safe printing)."""

import csv
import sys


def _to_float(x):
    """Safely parse float from any input."""
    if x is None or x == "":
        return None
    s = str(x).strip()
    if s == "" or s.lower() in {"none", "nan"}:
        return None
    try:
        return float(s)
    except Exception:
        return None


def fmt_pct(x, digits=2):
    """Format decimal as percentage with safe parsing."""
    v = _to_float(x)
    return "—" if v is None else f"{v*100:>{6+digits}.{digits}f}%"


def fmt_num(x, digits=2, width=10):
    """Format number with safe parsing."""
    v = _to_float(x)
    return "—" if v is None else f"{v:>{width}.{digits}f}"


def fmt_money(x, digits=2):
    """Format money value."""
    v = _to_float(x)
    return "—" if v is None else f"{v:>10.{digits}f}"


def display_results(path="outputs/decision_output.csv"):
    """Display decision results from CSV with safe error handling."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            
            print("=" * 140)
            print("SELLER DECISION CARDS - DETAILED REPORT")
            print("=" * 140)
            
            for i, row in enumerate(reader, 1):
                print(f'\n{"="*140}')
                print(f"RECORD #{i}")
                print(f'{"="*140}')

                # Safely extract fields
                try:
                    seller_id = row.get("seller_id", "").strip() or "?"
                    country = row.get("country", "").strip() or "?"
                    week_start = row.get("week_start_date", "").strip() or "?"
                    week_end = row.get("week_end_date", "").strip() or "?"
                    currency = row.get("currency", "").strip() or "?"
                    decision = row.get("decision_state", "").strip() or "?"
                    confidence = row.get("confidence", "").strip() or "?"
                    reason = row.get("reason", "").strip() or ""

                    # Header info
                    print("\n[SELLER INFORMATION]:")
                    print(f"   • Seller ID: {seller_id}")
                    print(f"   • Country:   {country}")
                    print(f"   • Currency:  {currency}")
                    print(f"   • Week:      {week_start} to {week_end}")

                    # Decision and Confidence
                    print("\n[DECISION & CONFIDENCE]:")
                    print(f"   • Decision State:    {decision}")
                    print(f"   • Confidence Level:  {confidence}")
                    
                    # Decision proof (most important for AM trust)
                    if reason:
                        print(f"\n[DECISION PROOF]:")
                        print(f"   >>> {reason}")

                    # KPI Metrics (all safe-parsed)
                    print("\n[KEY PERFORMANCE INDICATORS (KPIs)]:")
                    print(f'   • Delivery Rate:      {fmt_pct(row.get("delivery_rate"))}')
                    print(f'   • RTO Rate:           {fmt_pct(row.get("rto_rate"))}')
                    print(f'   • Return on Shipped:  {fmt_pct(row.get("return_on_shipped"))}')
                    print(f'   • AOV:                {fmt_money(row.get("aov"))}')
                    print(f'   • Profit Margin:      {fmt_pct(row.get("profit_margin"))}')
                    print(f'   • Profit/Delivered:   {fmt_money(row.get("profit_per_delivered"))}')

                    # Cost Shares
                    print("\n[COST BREAKDOWN]:")
                    print(f'   • Shipping Share:     {fmt_pct(row.get("shipping_share"))}')
                    print(f'   • COD Op Share:       {fmt_pct(row.get("cod_share"))}')
                    print(f'   • Product Cost Share: {fmt_pct(row.get("product_share"))}')

                    # Issues
                    hard = (row.get("hard_issues") or "").strip()
                    warn = (row.get("warnings") or "").strip()
                    print("\n[ISSUES]:")
                    if hard:
                        print(f"   Hard Issues: {hard}")
                    if warn:
                        print(f"   Warnings:    {warn}")
                    if not hard and not warn:
                        print("   [OK] No issues detected")

                    # Top Drivers
                    drivers = (row.get("top_drivers") or "").strip()
                    print("\n[TOP DRIVERS]:")
                    print(f"   {drivers if drivers else '—'}")

                    # Recommended Actions
                    print("\n[RECOMMENDED ACTIONS]:")
                    actions_raw = (row.get("recommended_actions") or "").strip()
                    actions = [a.strip() for a in actions_raw.split(" | ") if a.strip()]
                    if actions:
                        for a in actions:
                            print(f"   • {a}")
                    else:
                        print("   —")

                except Exception as e:
                    print(f"[ERROR parsing row #{i}]: {e}")
                    print("Skipping to next row...")
                    continue

            print(f'\n{"="*140}\n')
            
    except FileNotFoundError:
        print(f"Error: Could not find {path}")
        print("Run engine.py first to generate outputs/decision_output.csv")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    display_results()
