from datetime import date
from app.models import Loan, RulePack

def evaluate_loan(loan: Loan, rule: RulePack | None) -> dict:
    if loan.collateral_value <= 0:
        return {"ltv": None, "threshold": None, "result": "REVIEW", "reason": "Eligible collateral value must be greater than zero.", "details": {"checks": []}}
    ltv = round((loan.outstanding / loan.collateral_value) * 100, 2)
    if not rule:
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": "No active rule pack is configured.", "details": {"checks": ["No active rule pack"]}}
    try: effective = date.fromisoformat(rule.effective_from) <= date.today()
    except ValueError: effective = False
    checks = []
    if not effective:
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": "The active rule pack is not yet effective for today's date.", "details": {"checks": ["Rule pack not yet effective"], "rule_version": rule.version}}
    if not loan.lender.regulatory_scope_confirmed:
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": "Regulatory applicability has not been confirmed for this lender record.", "details": {"checks": ["Lender scope confirmation missing"], "rule_version": rule.version}}
    if loan.lender.lender_type not in (rule.applicable_lender_types or []):
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": f"Rule pack {rule.version} is not configured for lender type {loan.lender.lender_type}.", "details": {"checks": ["Lender applicability not established"], "rule_version": rule.version}}
    if loan.loan_type != rule.loan_category:
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": f"Rule pack applies to {rule.loan_category} loans, not {loan.loan_type} loans.", "details": {"checks": ["Loan category mismatch"], "rule_version": rule.version}}
    threshold = None
    for tier in sorted(rule.ltv_tiers, key=lambda x: float("inf") if x.get("max_loan") is None else float(x["max_loan"])):
        if tier.get("max_loan") is None or loan.outstanding <= float(tier["max_loan"]):
            threshold = float(tier["max_ltv"]); break
    if threshold is None:
        return {"ltv": ltv, "threshold": None, "result": "REVIEW", "reason": "No matching LTV tier was found in the rule pack.", "details": {"checks": ["Tier mapping incomplete"]}}
    result = "PASS" if ltv <= threshold else "BREACH"
    reason = f"LTV {ltv:.2f}% is within the configured ceiling of {threshold:.2f}%." if result == "PASS" else f"LTV {ltv:.2f}% exceeds the configured ceiling of {threshold:.2f}% by {ltv-threshold:.2f} percentage points."
    checks.append({"name": "LTV ceiling", "actual": ltv, "operator": "<=", "threshold": threshold, "passed": result == "PASS"})
    return {"ltv": ltv, "threshold": threshold, "result": result, "reason": reason, "details": {"checks": checks, "rule_version": rule.version, "rule_name": rule.name, "effective_from": rule.effective_from, "source_reference": rule.source_reference, "clause_reference": rule.clause_reference, "valuation_source": loan.valuation_source}}
