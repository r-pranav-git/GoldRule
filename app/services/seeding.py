from sqlalchemy import select, func
from app.models import User, Lender, RulePack, Loan
from app.core.security import hash_password
from app.services.audit import record_event

def seed(db):
    if not db.scalar(select(func.count()).select_from(User)):
        db.add(User(username="admin", password_hash=hash_password("ChangeMe123!"), full_name="GoldRule Administrator", role="admin"))
        db.flush()
    lenders = [("Demo NBFC", "NBFC", True), ("Demo Bank", "Bank", True), ("Demo Co-operative Bank", "Co-operative Bank", True), ("Demo Nidhi", "Nidhi", False)]
    for name, typ, scope in lenders:
        if not db.scalar(select(Lender).where(Lender.name == name)):
            db.add(Lender(name=name, lender_type=typ, regulatory_scope_confirmed=scope, notes="Synthetic demonstration institution; verify actual applicability."))
    db.flush()
    if not db.scalar(select(RulePack).where(RulePack.version == "demo-2026.1")):
        admin = db.scalar(select(User).where(User.username == "admin"))
        db.add(RulePack(name="RBI gold and silver collateral – illustrative rule pack", version="demo-2026.1", jurisdiction="India", effective_from="2026-04-01", applicable_lender_types=["NBFC", "Bank", "Co-operative Bank"], loan_category="consumption", ltv_tiers=[{"max_loan":250000,"max_ltv":85.0},{"max_loan":500000,"max_ltv":80.0},{"max_loan":None,"max_ltv":75.0}], source_reference="RBI Lending Against Gold and Silver Collateral Directions, 2025 – verify current official text", clause_reference="LTV provisions – clause mapping requires compliance review", is_active=True, created_by=admin.id))
    db.flush()
    if not db.scalar(select(func.count()).select_from(Loan)):
        lender_by_type = {x.lender_type: x for x in db.scalars(select(Lender)).all()}
        samples = [("GL-1010","NBFC","consumption",300000,400000),("GL-1009","NBFC","consumption",150000,180000),("GL-1008","Bank","consumption",900000,1250000),("GL-1007","NBFC","consumption",490000,620000),("GL-1006","Co-operative Bank","consumption",230000,300000),("GL-1005","NBFC","business",180000,240000),("GL-1004","NBFC","consumption",650000,900000),("GL-1003","Bank","consumption",420000,560000),("GL-1002","NBFC","consumption",240000,260000),("GL-1001","NBFC","consumption",200000,250000)]
        for ref, typ, cat, out, val in samples:
            db.add(Loan(customer_ref=ref, lender_id=lender_by_type[typ].id, loan_type=cat, outstanding=out, collateral_value=val, gross_weight_grams=20, purity_karat=22, stone_value=0, valuation_source="Synthetic eligible collateral value", status="Active"))
    db.commit()
