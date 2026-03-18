import json

qa = json.load(open('outputs/qa_report.json'))
r = qa[0]


def get_qa_decision_reason(row):
	reason = row.get('qa_decision_reason') or row.get('qa_trigger_reasons')
	if not reason:
		raise KeyError("Missing QA reason field: expected 'qa_decision_reason' (or legacy 'qa_trigger_reasons').")
	return reason

print('=== QA REPORT ROW 1 (S1, UAE) ===\n')
print('Financial Breakdown:')
print(f'  expense_gap: {r.get("qa_expense_gap")}')
print(f'  expense_gap_pct: {r.get("qa_expense_gap_pct")}')
print(f'  financial_severity: {r.get("qa_financial_severity")}')
print()
print('Decision Logic:')
print(f'  decision_matches_engine: {r.get("qa_decision_matches_engine")}')
print(f'  decision_unique: {r.get("qa_decision_unique")}')
print()
print('Decision Reasons:')
print(f'  trigger_fix_first: {r.get("qa_trigger_fix_first")}')
print(f'  trigger_scale: {r.get("qa_trigger_scale")}')
print(f'  trigger_optimize: {r.get("qa_trigger_optimize")}')
print(f'  qa_decision_reason: {get_qa_decision_reason(r)}')
print()
print('Summary Passes:')
print(f'  qa_pass: {r.get("qa_pass")}')
print(f'  qa_pass_for_decision_only: {r.get("qa_pass_for_decision_only")}')
print(f'  qa_pass_for_financials: {r.get("qa_pass_for_financials")}')
