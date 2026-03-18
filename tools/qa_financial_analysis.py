import json
import sys
from pathlib import Path


def safe_pct(num, den):
    return 0.0 if den == 0 else (num / den) * 100.0


def summarize_bucket(name, rows):
    total = len(rows)
    decision_ok = sum(1 for row in rows if row.get('qa_pass_for_decision_only'))
    financial_ok = sum(1 for row in rows if row.get('qa_pass_for_financials'))
    print(f'{name} ({total} rows):')
    print(f'  Decision logic sound: {decision_ok}/{total} ({safe_pct(decision_ok, total):.0f}%)')
    print(f'  Trustworthy for financials: {financial_ok}/{total} ({safe_pct(financial_ok, total):.0f}%)')
    print()


def main():
    qa_path = Path('outputs/qa_report.json')
    if len(sys.argv) > 1:
        qa_path = Path(sys.argv[1])

    if not qa_path.exists():
        print(f'ERROR: file not found: {qa_path}')
        return 1

    qa = json.loads(qa_path.read_text(encoding='utf-8'))
    total = len(qa)

    print('=== DETAILED FINANCIAL BREAKDOWN ANALYSIS ===\n')
    print(f'TOTAL: {total} rows\n')

    if total == 0:
        print('No QA rows available.')
        return 0

    hard_issues = [row for row in qa if row.get('qa_financial_severity') == 'hard']
    warnings = [row for row in qa if row.get('qa_financial_severity') == 'warning']
    ok_rows = [row for row in qa if row.get('qa_financial_severity') == 'OK']

    if hard_issues:
        print(f'⚠️  HARD ISSUES ({len(hard_issues)} rows - {safe_pct(len(hard_issues), total):.0f}%):')
        for row in hard_issues:
            print(f"   - {row.get('seller_id', 'N/A')} ({row.get('week_start_date', 'N/A')}): gap={row.get('qa_expense_gap')}")
        print()

    if warnings:
        print(f'⚠️  WARNINGS ({len(warnings)} rows - {safe_pct(len(warnings), total):.0f}%):')
        for row in warnings:
            print(f"   - {row.get('seller_id', 'N/A')} ({row.get('week_start_date', 'N/A')}): gap={row.get('qa_expense_gap')}")
        print()

    print(f'✅ OK ({len(ok_rows)} rows - {safe_pct(len(ok_rows), total):.0f}%):')
    print('   (expense breakdown is consistent with total_expenses)\n')

    print('=== DECISION TRUST BY FINANCIAL SEVERITY ===\n')
    summarize_bucket('Financial OK', ok_rows)
    summarize_bucket('Financial WARNING', warnings)
    summarize_bucket('Financial HARD', hard_issues)

    total_decision_ok = sum(1 for row in qa if row.get('qa_pass_for_decision_only'))
    total_financial_ok = sum(1 for row in qa if row.get('qa_pass_for_financials'))
    print('=== RECOMMENDATION ===\n')
    print(
        f"Decision checks passing: {total_decision_ok}/{total} "
        f"({safe_pct(total_decision_ok, total):.0f}%)"
    )
    print(
        f"Financial checks passing: {total_financial_ok}/{total} "
        f"({safe_pct(total_financial_ok, total):.0f}%)"
    )
    if total_financial_ok < total:
        print('Investigate rows with warning/hard financial severity before trusting financial conclusions.')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
