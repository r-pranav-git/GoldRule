from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime, Boolean, ForeignKey, Integer, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

def utcnow(): return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(30), default="analyst")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Lender(Base):
    __tablename__ = "lenders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    lender_type: Mapped[str] = mapped_column(String(60), index=True)
    jurisdiction: Mapped[str] = mapped_column(String(60), default="India")
    regulatory_scope_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    loans: Mapped[list["Loan"]] = relationship(back_populates="lender")

class RulePack(Base):
    __tablename__ = "rule_packs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180))
    version: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(60), default="India")
    effective_from: Mapped[str] = mapped_column(String(10))
    applicable_lender_types: Mapped[list] = mapped_column(JSON)
    loan_category: Mapped[str] = mapped_column(String(40), default="consumption")
    ltv_tiers: Mapped[list] = mapped_column(JSON)
    source_reference: Mapped[str] = mapped_column(String(500), default="")
    clause_reference: Mapped[str] = mapped_column(String(180), default="Not mapped")
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = (Index("ix_loans_ref_lender", "customer_ref", "lender_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_ref: Mapped[str] = mapped_column(String(100), index=True)
    lender_id: Mapped[int] = mapped_column(ForeignKey("lenders.id"), index=True)
    loan_type: Mapped[str] = mapped_column(String(40), default="consumption")
    outstanding: Mapped[float] = mapped_column(Float)
    collateral_value: Mapped[float] = mapped_column(Float)
    gross_weight_grams: Mapped[float] = mapped_column(Float, default=0)
    purity_karat: Mapped[float] = mapped_column(Float, default=22)
    stone_value: Mapped[float] = mapped_column(Float, default=0)
    valuation_source: Mapped[str] = mapped_column(String(180), default="Manually supplied eligible value")
    status: Mapped[str] = mapped_column(String(30), default="Active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    lender: Mapped[Lender] = relationship(back_populates="loans")
    evaluations: Mapped[list["Evaluation"]] = relationship(back_populates="loan", cascade="all, delete-orphan")

class Evaluation(Base):
    __tablename__ = "evaluations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="CASCADE"), index=True)
    rule_pack_id: Mapped[int | None] = mapped_column(ForeignKey("rule_packs.id"), nullable=True)
    rule_version: Mapped[str] = mapped_column(String(60))
    ltv: Mapped[float] = mapped_column(Float)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    result: Mapped[str] = mapped_column(String(20), index=True)
    reason: Mapped[str] = mapped_column(Text)
    details: Mapped[dict] = mapped_column(JSON)
    evaluated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    loan: Mapped[Loan] = relationship(back_populates="evaluations")

class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str] = mapped_column(String(80), default="")
    details: Mapped[dict] = mapped_column(JSON)
    previous_hash: Mapped[str] = mapped_column(String(64), default="GENESIS")
    event_hash: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
