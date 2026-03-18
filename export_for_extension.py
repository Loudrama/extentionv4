#!/usr/bin/env python3
"""
Export engine output to extension-ready JSON format.
Groups sellers with their weekly history for Chrome extension consumption.

Usage:
  python export_for_extension.py outputs/decision_output.json
  python export_for_extension.py outputs/decision_output.json --out web/cards.json
  
Output:
  web/cards.json  - Extension-ready format (sellers grouped with history)
  web/cards.html  - Standalone HTML cards (can be served/loaded in iframe)
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import asdict, dataclass
from datetime import date, datetime


@dataclass
class SellerCard:
    """Single seller's aggregated data."""
    seller_id: str
    country: str
    currency: str
    latest_decision: str
    latest_confidence: str
    weeks: List[Dict[str, Any]]  # Weekly history
    latest_week_start: str = ""
    latest_week_end: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "seller_id": self.seller_id,
            "country": self.country,
            "currency": self.currency,
            "latest_decision": self.latest_decision,
            "latest_confidence": self.latest_confidence,
            "latest_week_start": self.latest_week_start,
            "latest_week_end": self.latest_week_end,
            "weeks": self.weeks,
        }


def parse_date_safe(s: str) -> Optional[date]:
    """Return a date parsed from YYYY-MM-DD or None if invalid."""
    if not s or not isinstance(s, str):
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def sort_weeks(weeks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return a new list where entries with valid week_start are sorted chronologically.
    Invalid or missing dates are left at the end in their original relative order.
    """
    # stable sort using key that groups valid vs invalid
    def key(w: Dict[str, Any]):
        d = parse_date_safe(w.get("week_start") or "")
        return (0, d) if d else (1, None)
    return sorted(weeks, key=key)


def export_to_extension_format(json_path: str, qa_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Convert decision_output.json to extension-ready format.
    
    Groups by (seller_id, country) with weekly history.
    Returns dict ready for JSON serialization.
    """
    if not Path(json_path).exists():
        print(f"Error: {json_path} not found")
        return {}
    
    with open(json_path, "r", encoding="utf-8") as f:
        decisions = json.load(f)

    # Load QA report if available (either provided or in same folder as decisions)
    qa_map: Dict[tuple, Dict[str, Any]] = {}
    if not qa_path:
        # try outputs/qa_report.json next to input
        qa_candidate = Path(json_path).parent / "qa_report.json"
        if qa_candidate.exists():
            qa_path = str(qa_candidate)

    if qa_path and Path(qa_path).exists():
        try:
            with open(qa_path, "r", encoding="utf-8") as qf:
                qa_rows = json.load(qf)
            for q in qa_rows:
                key = (
                    q.get("seller_id"),
                    q.get("country"),
                    q.get("week_start_date"),
                    q.get("week_end_date"),
                )
                qa_map[key] = q
        except Exception:
            qa_map = {}
    
    # Group by seller
    sellers: Dict[tuple, SellerCard] = {}
    
    for d in decisions:
        key = (d.get("seller_id"), d.get("country"))
        
        week_data = {
            "week_start": d.get("week_start_date"),
            "week_end": d.get("week_end_date"),
            "decision": d.get("decision_state"),
            "confidence": d.get("confidence"),
            "reason": d.get("reason", ""),
            "kpis": {
                "delivery_rate": d.get("delivery_rate"),
                "rto_rate": d.get("rto_rate"),
                "profit_margin": d.get("profit_margin"),
                "aov": d.get("aov"),
            },
            "drivers": d.get("top_drivers", []),
            "actions": d.get("recommended_actions", []),
        }
        # Attach QA object to week if available
        qa_key = (d.get("seller_id"), d.get("country"), d.get("week_start_date"), d.get("week_end_date"))
        qa_row = qa_map.get(qa_key)
        if qa_row:
            week_data["qa"] = {
                "qa_pass": qa_row.get("qa_pass"),
                "qa_pass_for_decision_only": qa_row.get("qa_pass_for_decision_only"),
                "qa_pass_for_financials": qa_row.get("qa_pass_for_financials"),
                "qa_financial_severity": qa_row.get("qa_financial_severity"),
                "qa_decision_matches_engine": qa_row.get("qa_decision_matches_engine"),
                "qa_decision_unique": qa_row.get("qa_decision_unique"),
                "qa_decision_reason": qa_row.get("qa_decision_reason"),
            }
        
        if key not in sellers:
            sellers[key] = SellerCard(
                seller_id=d.get("seller_id"),
                country=d.get("country"),
                currency=d.get("currency", "UNK"),
                latest_decision=d.get("decision_state"),
                latest_confidence=d.get("confidence"),
                weeks=[week_data],
            )
        else:
            # Update latest decision and add week
            sellers[key].latest_decision = d.get("decision_state")
            sellers[key].latest_confidence = d.get("confidence")
            sellers[key].weeks.append(week_data)
    
    # Sort weeks by date (valid dates first) and update latest fields
    for seller_card in sellers.values():
        seller_card.weeks = sort_weeks(seller_card.weeks)
        if seller_card.weeks:
            last_week = seller_card.weeks[-1]
            seller_card.latest_decision = last_week.get("decision") or ""
            seller_card.latest_confidence = last_week.get("confidence") or ""
            seller_card.latest_week_start = last_week.get("week_start") or ""
            seller_card.latest_week_end = last_week.get("week_end") or ""
    
    # Convert to list sorted by seller_id
    cards = [card.to_dict() for card in sorted(
        sellers.values(),
        key=lambda c: (c.seller_id, c.country)
    )]
    
    # QA summary counts by financial severity
    severity_counts: Dict[str, int] = {}
    for card in cards:
        for w in card.get("weeks", []):
            qa = w.get("qa")
            if qa:
                sev = qa.get("qa_financial_severity") or "none"
                severity_counts[sev] = severity_counts.get(sev, 0) + 1

    return {
        "version": "1.0",
        "generated": True,
        "sellers": cards,
        "summary": {
            "total_sellers": len(cards),
            "total_weeks": sum(len(c["weeks"]) for c in cards),
        },
        "qa_summary": {
            "severity_counts": severity_counts,
        }
    }


def main():
    if not sys.argv[1:]:
        print("Usage: python export_for_extension.py <input.json> [--out <output.json>]")
        print("Example: python export_for_extension.py outputs/decision_output.json --out web/cards.json")
        return 1
    
    input_file = sys.argv[1]
    output_file = "web/cards.json"  # default
    
    # Parse --out flag if provided
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        if idx + 1 < len(sys.argv):
            output_file = sys.argv[idx + 1]
    
    # optional --qa <path>
    qa_file = None
    if "--qa" in sys.argv:
        qi = sys.argv.index("--qa")
        if qi + 1 < len(sys.argv):
            qa_file = sys.argv[qi + 1]

    print(f"Exporting from {input_file}...")
    extension_format = export_to_extension_format(input_file, qa_path=qa_file or None)
    
    if not extension_format:
        return 1
    
    # Ensure output directory exists
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write JSON
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(extension_format, f, indent=2, ensure_ascii=False)
    print(f"✓ Wrote {output_path}")
    
    # Print summary
    summary = extension_format.get("summary", {})
    print(f"\n📊 Summary:")
    print(f"   {summary.get('total_sellers')} sellers")
    print(f"   {summary.get('total_weeks')} total weeks")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
