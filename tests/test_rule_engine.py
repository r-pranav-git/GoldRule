from types import SimpleNamespace
from app.services.rule_engine import evaluate_loan

def make_rule():
    return SimpleNamespace(version="test-1", name="Test", effective_from="2020-01-01", applicable_lender_types=["NBFC"], loan_category="consumption", ltv_tiers=[{"max_loan":250000,"max_ltv":85},{"max_loan":500000,"max_ltv":80},{"max_loan":None,"max_ltv":75}], source_reference="test", clause_reference="test clause")

def make_loan(outstanding=200000, collateral=250000, category="consumption", lender_type="NBFC"):
    return SimpleNamespace(outstanding=outstanding, collateral_value=collateral, loan_type=category, lender=SimpleNamespace(lender_type=lender_type, regulatory_scope_confirmed=True), valuation_source="test value")

def test_ltv_pass():
    result=evaluate_loan(make_loan(),make_rule())
    assert result["ltv"]==80.0 and result["threshold"]==85.0 and result["result"]=="PASS"

def test_ltv_breach():
    result=evaluate_loan(make_loan(240000,260000),make_rule())
    assert result["result"]=="BREACH"

def test_wrong_lender_goes_to_review():
    result=evaluate_loan(make_loan(lender_type="Nidhi"),make_rule())
    assert result["result"]=="REVIEW" and result["threshold"] is None

def test_business_category_goes_to_review():
    result=evaluate_loan(make_loan(category="business"),make_rule())
    assert result["result"]=="REVIEW"

def test_unconfirmed_scope_goes_to_review():
    loan=make_loan(); loan.lender.regulatory_scope_confirmed=False
    assert evaluate_loan(loan,make_rule())["result"]=="REVIEW"

def test_missing_rule_goes_to_review():
    assert evaluate_loan(make_loan(),None)["result"]=="REVIEW"
