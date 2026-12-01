import hashlib, hmac, secrets
from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from app.models import User

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 310000).hex()
    return f"pbkdf2_sha256$310000${salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        _, rounds, salt, expected = stored.split("$")
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds)).hex()
        return hmac.compare_digest(actual, expected)
    except Exception: return False

def current_user(request: Request, db: Session) -> User | None:
    uid = request.session.get("user_id")
    if not uid: return None
    user = db.get(User, int(uid))
    return user if user and user.is_active else None

def require_user(request: Request, db: Session) -> User:
    user = current_user(request, db)
    if not user: raise HTTPException(status_code=401, detail="Please sign in")
    return user

def require_role(user: User, *roles: str):
    if user.role not in roles: raise HTTPException(status_code=403, detail="You do not have permission for this action")

def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32); request.session["csrf"] = token
    return token

def verify_csrf(request: Request, token: str | None):
    expected = request.session.get("csrf", "")
    if not token or not hmac.compare_digest(expected, token):
        raise HTTPException(status_code=403, detail="Invalid form token. Refresh and try again.")
