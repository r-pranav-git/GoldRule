from __future__ import annotations
import csv, io, secrets
from datetime import datetime, timezone
import csv, io
from pathlib import Path
from fastapi import FastAPI, Request, Depends, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload
from app.core.config import settings
from app.core.security import current_user, require_user, require_role, verify_password, csrf_token, verify_csrf
from app.db.base import Base
from app.db.session import engine, get_db
from app.models import User, Lender, RulePack, Loan, Evaluation, AuditEvent
from app.services.rule_engine import evaluate_loan
from app.services.audit import record_event
from app.services.seeding import seed

BASE = Path(__file__).resolve().parent
app = FastAPI(title=settings.app_name, version="2.0.0", description="Explainable gold-loan compliance decision-support prototype")
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax", https_only=settings.session_https_only, max_age=60*60*8)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    if settings.auto_seed:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try: seed(db)
        finally: db.close()

def active_rule(db: Session):
    return db.scalar(select(RulePack).where(RulePack.is_active == True).order_by(RulePack.id.desc()).limit(1))

def template_context(request: Request, db: Session, **kwargs):
    user = current_user(request, db)
    return {"request": request, "user": user, "csrf": csrf_token(request), **kwargs}

def loan_rows(db: Session):
    loans = db.scalars(select(Loan).options(joinedload(Loan.lender)).order_by(Loan.id.desc())).unique().all()
    rule = active_rule(db)
    rows=[]
    for loan in loans:
        result=evaluate_loan(loan, rule)
        rows.append({"id":loan.id,"customer_ref":loan.customer_ref,"loan_type":loan.loan_type,"lender_type":loan.lender.lender_type,"lender_name":loan.lender.name,"outstanding":loan.outstanding,"collateral_value":loan.collateral_value,"purity":loan.purity_karat,"ltv":result["ltv"] or 0,"threshold":result["threshold"],"result":result["result"],"reason":result["reason"],"status":loan.status,"created_at":loan.created_at})
    return rows

def record_evaluation(db: Session, loan: Loan, actor: User | None):
    rule=active_rule(db); result=evaluate_loan(loan,rule)
    ev=Evaluation(loan_id=loan.id, rule_pack_id=rule.id if rule else None, rule_version=rule.version if rule else "NO_RULE", ltv=result["ltv"] or 0, threshold=result["threshold"], result=result["result"], reason=result["reason"], details=result["details"], evaluated_by=actor.id if actor else None)
    db.add(ev); record_event(db, actor.id if actor else None, "loan.evaluated", "loan", loan.id, {"result":result["result"],"rule_version":ev.rule_version,"ltv":result["ltv"]}); db.commit()
    return result

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session=Depends(get_db)):
    if current_user(request,db): return RedirectResponse("/",status_code=303)
    return templates.TemplateResponse("login.html",template_context(request,db,error=None))

@app.post("/login")
def login(request: Request, username: str=Form(...), password: str=Form(...), csrf: str=Form(...), db: Session=Depends(get_db)):
    verify_csrf(request,csrf)
    user=db.scalar(select(User).where(User.username==username.strip()))
    if not user or not user.is_active or not verify_password(password,user.password_hash):
        return templates.TemplateResponse("login.html",template_context(request,db,error="Invalid username or password"),status_code=401)
    request.session.clear(); request.session["user_id"]=user.id; request.session["csrf"]=secrets.token_urlsafe(32)
    record_event(db,user.id,"auth.login","user",user.id,{"username":user.username}); db.commit()
    return RedirectResponse("/",status_code=303)

@app.post("/logout")
def logout(request: Request, csrf: str=Form(...), db: Session=Depends(get_db)):
    verify_csrf(request,csrf); user=current_user(request,db)
    if user: record_event(db,user.id,"auth.logout","user",user.id,{})
    db.commit(); request.session.clear(); return RedirectResponse("/login",status_code=303)

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session=Depends(get_db)):
    user=require_user(request,db); rows=loan_rows(db)
    total=len(rows); passed=sum(x["result"]=="PASS" for x in rows); breached=sum(x["result"]=="BREACH" for x in rows); review=sum(x["result"]=="REVIEW" for x in rows)
    rule=active_rule(db)
    recent=db.scalars(select(Evaluation).options(joinedload(Evaluation.loan)).order_by(Evaluation.id.desc()).limit(8)).all()
    return templates.TemplateResponse("dashboard.html",template_context(request,db,active="dashboard",loans=rows,total=total,passed=passed,breached=breached,review=review,exposure=sum(x["outstanding"] for x in rows),rules=rule,recent=recent))

@app.get("/loans",response_class=HTMLResponse)
def loans_page(request:Request,q:str="",db:Session=Depends(get_db)):
    require_user(request,db); rows=loan_rows(db)
    if q: rows=[x for x in rows if q.lower() in x["customer_ref"].lower() or q.lower() in x["lender_type"].lower()]
    return templates.TemplateResponse("loans.html",template_context(request,db,active="loans",loans=rows,q=q,lenders=db.scalars(select(Lender)).all()))

@app.get("/loans/new",response_class=HTMLResponse)
def new_loan(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); return templates.TemplateResponse("loan_form.html",template_context(request,db,active="loans",loan=None,lenders=db.scalars(select(Lender)).all()))

@app.post("/loans/new")
def create_loan(request:Request,csrf:str=Form(...),customer_ref:str=Form(...),loan_type:str=Form(...),lender_id:int=Form(...),outstanding:float=Form(...),collateral_value:float=Form(...),purity:float=Form(22),gross_weight:float=Form(0),stone_value:float=Form(0),valuation_source:str=Form("Manually supplied eligible value"),db:Session=Depends(get_db)):
    user=require_user(request,db); require_role(user,"admin","compliance_officer","analyst"); verify_csrf(request,csrf)
    lender=db.get(Lender,lender_id)
    if not lender: raise HTTPException(400,"Select a valid lender")
    if not customer_ref.strip() or outstanding<0 or collateral_value<=0 or not 0<purity<=24 or gross_weight<0 or stone_value<0: raise HTTPException(400,"Please enter valid loan and collateral details")
    loan=Loan(customer_ref=customer_ref.strip(),loan_type=loan_type,lender_id=lender_id,outstanding=outstanding,collateral_value=collateral_value,purity_karat=purity,gross_weight_grams=gross_weight,stone_value=stone_value,valuation_source=valuation_source,status="Active")
    db.add(loan); db.flush(); record_event(db,user.id,"loan.created","loan",loan.id,{"customer_ref":loan.customer_ref}); db.commit(); record_evaluation(db,loan,user)
    return RedirectResponse(f"/loans/{loan.id}",status_code=303)

@app.get("/loans/{loan_id}",response_class=HTMLResponse)
def loan_detail(request:Request,loan_id:int,db:Session=Depends(get_db)):
    require_user(request,db); loan=db.scalar(select(Loan).options(joinedload(Loan.lender)).where(Loan.id==loan_id))
    if not loan: raise HTTPException(404,"Loan not found")
    result=evaluate_loan(loan,active_rule(db)); history=db.scalars(select(Evaluation).where(Evaluation.loan_id==loan_id).order_by(Evaluation.id.desc()).limit(20)).all()
    return templates.TemplateResponse("loan_detail.html",template_context(request,db,active="loans",loan=loan,result=result,history=history))

@app.post("/loans/{loan_id}/evaluate")
def evaluate_one(request:Request,loan_id:int,csrf:str=Form(...),db:Session=Depends(get_db)):
    user=require_user(request,db); require_role(user,"admin","compliance_officer","analyst"); verify_csrf(request,csrf); loan=db.get(Loan,loan_id)
    if not loan: raise HTTPException(404,"Loan not found")
    record_evaluation(db,loan,user); return RedirectResponse(f"/loans/{loan_id}",status_code=303)

@app.post("/loans/{loan_id}/delete")
def delete_loan(request:Request,loan_id:int,csrf:str=Form(...),db:Session=Depends(get_db)):
    user=require_user(request,db); require_role(user,"admin","compliance_officer"); verify_csrf(request,csrf)
    loan=db.get(Loan,loan_id)
    if not loan: raise HTTPException(404,"Loan not found")
    record_event(db,user.id,"loan.deleted","loan",loan.id,{"customer_ref":loan.customer_ref}); db.delete(loan); db.commit(); return RedirectResponse("/loans",status_code=303)

@app.get("/simulator",response_class=HTMLResponse)
def simulator(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); return templates.TemplateResponse("simulator.html",template_context(request,db,active="simulator"))

@app.post("/api/simulate")
def simulate(request:Request,payload:dict,db:Session=Depends(get_db)):
    require_user(request,db); shock=float(payload.get("shock_percent",0))
    if shock < -90 or shock > 100: raise HTTPException(400,"Shock must be between -90% and +100%")
    rows=loan_rows(db); rule=active_rule(db); items=[]
    loans=db.scalars(select(Loan).options(joinedload(Loan.lender))).unique().all()
    for loan in loans:
        original=loan.collateral_value; loan.collateral_value=max(0.01,original*(1+shock/100)); result=evaluate_loan(loan,rule); loan.collateral_value=original
        items.append({"customer_ref":loan.customer_ref,"loan_id":loan.id,"before_ltv":round(loan.outstanding/original*100,2),"after_ltv":result["ltv"],"threshold":result["threshold"],"result":result["result"],"reason":result["reason"]})
    return {"shock_percent":shock,"total":len(items),"passed":sum(x["result"]=="PASS" for x in items),"breached":sum(x["result"]=="BREACH" for x in items),"review":sum(x["result"]=="REVIEW" for x in items),"items":items,"note":"Illustrative simulation on synthetic records. Does not change loan records or represent a market valuation."}

@app.get("/rules",response_class=HTMLResponse)
def rules_page(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); rules=active_rule(db); versions=db.scalars(select(RulePack).order_by(RulePack.id.desc())).all()
    return templates.TemplateResponse("rules.html",template_context(request,db,active="rules",rules=rules,versions=versions))

@app.post("/rules")
def save_rules(request:Request,csrf:str=Form(...),name:str=Form(...),version:str=Form(...),effective_from:str=Form(...),t1:float=Form(...),v1:float=Form(...),t2:float=Form(...),v2:float=Form(...),v3:float=Form(...),db:Session=Depends(get_db)):
    user=require_user(request,db); require_role(user,"admin","compliance_officer"); verify_csrf(request,csrf)
    if t1<=0 or t2<=t1 or not all(0<x<=100 for x in (v1,v2,v3)): raise HTTPException(400,"Check the tier values")
    if db.scalar(select(RulePack).where(RulePack.version==version)): raise HTTPException(409,"Rule version already exists. Use a new version identifier.")
    old=active_rule(db)
    if old: old.is_active=False
    rule=RulePack(name=name,version=version,effective_from=effective_from, jurisdiction="India", applicable_lender_types=["NBFC","Bank","Co-operative Bank"],loan_category="consumption",ltv_tiers=[{"max_loan":t1,"max_ltv":v1},{"max_loan":t2,"max_ltv":v2},{"max_loan":None,"max_ltv":v3}],source_reference="Manually configured; verify official legal source",clause_reference="Requires compliance mapping",is_active=True,created_by=user.id)
    db.add(rule); db.flush(); record_event(db,user.id,"rule_pack.activated","rule_pack",rule.id,{"version":version,"previous_version":old.version if old else None}); db.commit()
    return RedirectResponse("/rules?saved=1",status_code=303)

@app.post("/upload-csv")
async def upload_csv(request: Request, file: UploadFile = File(...), csrf: str = Form(...), db: Session = Depends(get_db)):
    user = require_user(request, db); require_role(user, "admin", "compliance_officer", "analyst"); verify_csrf(request, csrf)
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Upload a CSV file")
    raw = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    required = {"customer_ref", "outstanding", "collateral_value"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(400, "CSV must include customer_ref, outstanding and collateral_value")
    lenders = {x.lender_type: x for x in db.scalars(select(Lender)).all()}
    inserted = 0
    for row in reader:
        try:
            out = float(row["outstanding"]); value = float(row["collateral_value"]); purity = float(row.get("purity") or 22)
            if not row["customer_ref"].strip() or out < 0 or value <= 0 or not 0 < purity <= 24: continue
            lender_type = row.get("lender_type") or "NBFC"
            lender = lenders.get(lender_type) or lenders.get("NBFC")
            loan = Loan(customer_ref=row["customer_ref"].strip(), lender_id=lender.id, loan_type=row.get("loan_type") or "consumption", outstanding=out, collateral_value=value, purity_karat=purity, valuation_source="CSV imported eligible value", status="Active")
            db.add(loan); db.flush(); record_event(db, user.id, "loan.imported", "loan", loan.id, {"source_file": file.filename}); inserted += 1
        except (ValueError, KeyError, TypeError):
            continue
    db.commit()
    return RedirectResponse(f"/loans?imported={inserted}", status_code=303)

@app.get("/reports")
def reports(request:Request,format:str="csv",db:Session=Depends(get_db)):
    require_user(request,db); rows=loan_rows(db)
    fields=["customer_ref","lender_type","loan_type","outstanding","collateral_value","ltv","threshold","result","reason"]
    if format=="xlsx":
        from openpyxl import Workbook
        wb=Workbook(); ws=wb.active; ws.title="GoldRule Evaluations"; ws.append([x.replace("_"," ").title() for x in fields])
        for row in rows: ws.append([row.get(x) for x in fields])
        stream=io.BytesIO(); wb.save(stream); stream.seek(0)
        return StreamingResponse(stream,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=goldrule_compliance_report.xlsx"})
    stream=io.StringIO(); writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows([{k:r.get(k) for k in fields} for r in rows]); stream.seek(0)
    return StreamingResponse(iter([stream.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=goldrule_compliance_report.csv"})

@app.get("/api/summary")
def api_summary(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); rows=loan_rows(db)
    return {"total":len(rows),"passed":sum(r["result"]=="PASS" for r in rows),"breached":sum(r["result"]=="BREACH" for r in rows),"review":sum(r["result"]=="REVIEW" for r in rows),"outstanding_exposure":sum(r["outstanding"] for r in rows)}

@app.get("/api/loans")
def api_loans(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); return loan_rows(db)

@app.get("/audit",response_class=HTMLResponse)
def audit_page(request:Request,db:Session=Depends(get_db)):
    user=require_user(request,db); require_role(user,"admin","compliance_officer")
    events=db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(200)).all()
    return templates.TemplateResponse("audit.html",template_context(request,db,active="audit",events=events))

@app.get("/health")
def health(db:Session=Depends(get_db)):
    try: db.execute(select(func.now())); return {"status":"ok","database":"connected","version":app.version}
    except Exception: raise HTTPException(503,"Database unavailable")

@app.get("/lenders", response_class=HTMLResponse)
def lenders_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db); require_role(user, "admin", "compliance_officer")
    lenders = db.scalars(select(Lender).order_by(Lender.name)).all()
    return templates.TemplateResponse("lenders.html", template_context(request, db, active="lenders", lenders=lenders))

@app.post("/lenders")
def create_lender(request: Request, csrf: str = Form(...), name: str = Form(...), lender_type: str = Form(...), jurisdiction: str = Form("India"), notes: str = Form(""), regulatory_scope_confirmed: str | None = Form(None), db: Session = Depends(get_db)):
    user = require_user(request, db); require_role(user, "admin", "compliance_officer"); verify_csrf(request, csrf)
    if db.scalar(select(Lender).where(Lender.name == name.strip())): raise HTTPException(409, "Lender already exists")
    lender = Lender(name=name.strip(), lender_type=lender_type, jurisdiction=jurisdiction, regulatory_scope_confirmed=(regulatory_scope_confirmed == "yes"), notes=notes)
    db.add(lender); db.flush(); record_event(db, user.id, "lender.created", "lender", lender.id, {"name": lender.name, "lender_type": lender.lender_type}); db.commit()
    return RedirectResponse("/lenders", status_code=303)

@app.get("/users", response_class=HTMLResponse)
def users_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db); require_role(user, "admin")
    users = db.scalars(select(User).order_by(User.id)).all()
    return templates.TemplateResponse("users.html", template_context(request, db, active="users", users=users))

@app.post("/users")
def create_user(request: Request, csrf: str = Form(...), username: str = Form(...), full_name: str = Form(...), password: str = Form(...), role: str = Form("analyst"), db: Session = Depends(get_db)):
    from app.core.security import hash_password
    user = require_user(request, db); require_role(user, "admin"); verify_csrf(request, csrf)
    if role not in {"admin", "compliance_officer", "analyst", "viewer"}: raise HTTPException(400, "Invalid role")
    if len(password) < 10: raise HTTPException(400, "Password must contain at least 10 characters")
    if db.scalar(select(User).where(User.username == username.strip())): raise HTTPException(409, "Username already exists")
    created = User(username=username.strip(), full_name=full_name.strip(), password_hash=hash_password(password), role=role)
    db.add(created); db.flush(); record_event(db, user.id, "user.created", "user", created.id, {"username": created.username, "role": role}); db.commit()
    return RedirectResponse("/users", status_code=303)

@app.get("/api/audit/verify")
def verify_audit_chain(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db); require_role(user, "admin", "compliance_officer")
    import hashlib, json
    events = db.scalars(select(AuditEvent).order_by(AuditEvent.id)).all()
    previous = "GENESIS"
    for event in events:
        payload = {"actor_id": event.actor_id, "action": event.action, "entity_type": event.entity_type, "entity_id": str(event.entity_id), "details": event.details or {}}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        expected = hashlib.sha256((previous + canonical).encode()).hexdigest()
        if event.previous_hash != previous or event.event_hash != expected:
            return {"valid": False, "failed_event_id": event.id, "checked_events": len(events)}
        previous = event.event_hash
    return {"valid": True, "checked_events": len(events), "head_hash": previous}
