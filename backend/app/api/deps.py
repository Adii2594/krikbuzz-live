import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User, UserRole

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorised = HTTPException(401, "Please log in", {"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorised
    try:
        user_id = int(decode_access_token(credentials.credentials)["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorised
    user = db.get(User, user_id)
    if user is None:
        raise unauthorised
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    # The role is read from the database, never trusted from the browser.
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Admin access only")
    return user


def require_fan(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.FAN:
        raise HTTPException(403, "Only fans can make predictions")
    return user
