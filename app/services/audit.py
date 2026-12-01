import hashlib, json
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import AuditEvent

def record_event(db: Session, actor_id: int | None, action: str, entity_type: str, entity_id: str = "", details: dict | None = None):
    previous = db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(1))
    previous_hash = previous.event_hash if previous else "GENESIS"
    payload = {"actor_id": actor_id, "action": action, "entity_type": entity_type, "entity_id": str(entity_id), "details": details or {}}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    digest = hashlib.sha256((previous_hash + canonical).encode()).hexdigest()
    db.add(AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=str(entity_id), details=details or {}, previous_hash=previous_hash, event_hash=digest))
