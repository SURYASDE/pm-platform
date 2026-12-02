import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import RevokedToken, User
from app.schemas.auth import LoginIn, RegisterIn

logger = logging.getLogger("app.auth")


def register(db, data: RegisterIn) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise ConflictError("Email is already registered")
    user = User(
        email=email,
        full_name=data.full_name.strip(),
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two requests registered the same email at once
        db.rollback()
        raise ConflictError("Email is already registered")
    db.refresh(user)
    logger.info("User registered: id=%s", user.id)
    return user


def login(db, data: LoginIn) -> tuple[User, str, int]:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Same message for "no such user" and "wrong password" so emails can't be probed
    if user is None or not verify_password(data.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    token, expires_in = create_access_token(user.id)
    logger.info("User logged in: id=%s", user.id)
    return user, token, expires_in


def logout(db, payload: dict) -> None:
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()
    logger.info("User logged out: id=%s", payload["sub"])
