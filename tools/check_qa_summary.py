import json
import sys
from pathlib import Path


def get_qa_decision_reason(row):
    reason = row.get('qa_decision_reason') or row.get('qa_trigger_reasons')
    return reason or 'N/A'


def safe_pct(num, den):
    return 0.0 if den == 0 else (num / den * 100.0)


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
        print(f"ERROR: QA file not found: {qa_path}")
        return 1

    qa = json.loads(qa_path.read_text(encoding='utf-8'))
    total = len(qa)
    if total == 0:
        print('=== QA METRICS SUMMARY ===\n')
        print('No QA rows found.')
        return 0

    print('=== QA METRICS SUMMARY ===\n')

    severity_counts = {}
    for row in qa:
        sev = row.get('qa_financial_severity', 'unknown')
        severity_counts[sev] = severity_counts.get(sev, 0) + 1

    print('Financial Severity Distribution:')
    for sev, count in sorted(severity_counts.items()):
        print(f'  {sev}: {count} rows ({safe_pct(count, total):.0f}%)')

    decision_match = sum(1 for row in qa if row.get('qa_decision_matches_engine'))
    decision_unique = sum(1 for row in qa if row.get('qa_decision_unique'))
    print('\nDecision Logic:')
    print(f'  matches_engine: {decision_match}/{total} ({safe_pct(decision_match, total):.0f}%)')
    print(f'  unique: {decision_unique}/{total} ({safe_pct(decision_unique, total):.0f}%)')

    qa_pass = sum(1 for row in qa if row.get('qa_pass'))
    pass_decision = sum(1 for row in qa if row.get('qa_pass_for_decision_only'))
    pass_financial = sum(1 for row in qa if row.get('qa_pass_for_financials'))

    print('\nPass Rates:')
    print(f'  qa_pass (all checks): {qa_pass}/{total} ({safe_pct(qa_pass, total):.0f}%)')
    print(f'  qa_pass_for_decision_only: {pass_decision}/{total} ({safe_pct(pass_decision, total):.0f}%)')
    print(f'  qa_pass_for_financials: {pass_financial}/{total} ({safe_pct(pass_financial, total):.0f}%)')

    print('\n=== SAMPLE ROWS ===\n')
    for idx in sample_indices(total):
        row = qa[idx]
        decision = 'FIX FIRST' if row.get('qa_trigger_fix_first') else ('SCALE' if row.get('qa_trigger_scale') else 'OPTIMIZE')
        print(f'Row {idx + 1}: {row.get("seller_id", "N/A")} - {row.get("week_start_date", "N/A")}')
        print(f'  Decision: {decision}')
        print(f'  Reason: {get_qa_decision_reason(row)}')
        print(f'  Financial Severity: {row.get("qa_financial_severity", "N/A")}')
        print(
            '  Pass: {0} | For Decision: {1} | For Financials: {2}'.format(
                row.get('qa_pass'),
                row.get('qa_pass_for_decision_only'),
                row.get('qa_pass_for_financials')
            )
        )
        print()

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
