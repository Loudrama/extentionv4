#!/usr/bin/env python3
"""QA report formatted for account-manager review (dataset-size agnostic)."""

import json
import sys
from pathlib import Path


def get_reason(row):
    return row.get('qa_decision_reason') or row.get('qa_trigger_reasons') or 'N/A'


def fmt_decision(row):
    if row.get('qa_trigger_fix_first'):
        return 'FIX FIRST'
    if row.get('qa_trigger_scale'):
        return 'SCALE'
    return 'OPTIMIZE'


def safe_pct(num, den):
    return 0.0 if den == 0 else (num / den) * 100.0


def sample_indices(length, max_samples=3):
    if length <= 0:
        return []
    if length <= max_samples:
        return list(range(length))
    return sorted({0, length // 2, length - 1})


def main():
    qa_path = Path('outputs/qa_report.json')
    if len(sys.argv) > 1:
        qa_path = Path(sys.argv[1])

    if not qa_path.exists():
        print(f'ERROR: file not found: {qa_path}')
        return 1

    qa = json.loads(qa_path.read_text(encoding='utf-8'))
    total = len(qa)

    print('=' * 100)
    print('QA REPORT FOR ACCOUNT MANAGER VALIDATION')
    print('=' * 100)
    print(f'Rows: {total}')
    print()

    if total == 0:
        print('No rows to report.')
        return 0

    print('DETAILED ROW VIEW')
    print('-' * 100)
    print('Seller | Week | Decision | Financial | Decision OK | Financial OK | Proof')
    for row in qa:
        proof = get_reason(row)
        proof_short = proof[:60] + '...' if len(proof) > 60 else proof
        print(
            f"{row.get('seller_id', 'N/A')} | {row.get('week_start_date', 'N/A')} | {fmt_decision(row)} | "
            f"{row.get('qa_financial_severity', 'N/A')} | "
            f"{'YES' if row.get('qa_pass_for_decision_only') else 'NO'} | "
            f"{'YES' if row.get('qa_pass_for_financials') else 'NO'} | {proof_short}"
        )
    print()

    by_seller = {}

    for row in qa:
        seller = row.get('seller_id', 'UNKNOWN')
        if seller not in by_seller:
            by_seller[seller] = {
                'rows': 0,
                'decision_ok': 0,
                'financial_ok': 0,
                'decisions': set(),
                'financial_levels': set(),
            }
        bucket = by_seller[seller]
        bucket['rows'] += 1
        if row.get('qa_pass_for_decision_only'):
            bucket['decision_ok'] += 1
        if row.get('qa_pass_for_financials'):
            bucket['financial_ok'] += 1
        bucket['decisions'].add(fmt_decision(row))
        bucket['financial_levels'].add(row.get('qa_financial_severity', 'N/A'))

    print('=' * 100)
    print('SUMMARY BY SELLER')
    print('=' * 100)
    for seller in sorted(by_seller.keys()):
        s = by_seller[seller]
        print(f'{seller}:')
        print(f"  Rows: {s['rows']}")
        print(f"  Decisions: {sorted(s['decisions'])}")
        print(f"  Financial severity seen: {sorted(s['financial_levels'])}")
        print(
            f"  Decision Logic: {s['decision_ok']}/{s['rows']} "
            f"({safe_pct(s['decision_ok'], s['rows']):.0f}%)"
        )
        print(
            f"  Financial Data: {s['financial_ok']}/{s['rows']} "
            f"({safe_pct(s['financial_ok'], s['rows']):.0f}%)"
        )
        print()

    print('=' * 100)
    print('VALIDATION QUESTIONS FOR ACCOUNT MANAGERS')
    print('=' * 100)
    decision_ok_total = sum(1 for row in qa if row.get('qa_pass_for_decision_only'))
    financial_ok_total = sum(1 for row in qa if row.get('qa_pass_for_financials'))
    print('1. Does automated decision align with manual assessment?')
    print(f'   Current: {decision_ok_total}/{total} ({safe_pct(decision_ok_total, total):.0f}%) rows pass decision checks.')
    print()
    print('2. Are reason strings clear and convincing?')
    for idx in sample_indices(total):
        row = qa[idx]
        print(f"   - {row.get('seller_id', 'N/A')} ({row.get('week_start_date', 'N/A')}): {get_reason(row)}")
    print()
    print('3. Is financial breakdown quality acceptable?')
    print(f'   Current: {financial_ok_total}/{total} ({safe_pct(financial_ok_total, total):.0f}%) rows pass financial checks.')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
