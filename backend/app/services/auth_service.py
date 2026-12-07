from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from fastapi import HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_reset_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserSession
from app.schemas.auth import (
    ChangePasswordRequest,
    UserLogin,
    UserProfileUpdate,
    UserRegister,
)
from app.services.seed_service import ensure_default_categories, get_or_seed_demo_user


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")


def _issue_session_tokens(
    db: Session,
    user: User,
    request: Request,
    response: Response,
) -> tuple[str, UserSession]:
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user.id,
        user_agent=request.headers.get("user-agent", "Unknown")[:500],
        ip_address=request.client.host if request.client else "unknown",
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    access_token = create_access_token(subject=str(user.id), session_id=str(session.id))
    refresh_token = create_refresh_token(subject=str(user.id), session_id=str(session.id))
    _set_auth_cookies(response, access_token, refresh_token)
    return access_token, session


def register_user(
    db: Session, payload: UserRegister, request: Request, response: Response
) -> tuple[User, str]:
    ensure_default_categories(db)
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        currency=payload.currency.upper(),
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    access_token, _ = _issue_session_tokens(db, user, request, response)
    return user, access_token


def login_user(
    db: Session, payload: UserLogin, request: Request, response: Response
) -> tuple[User, str]:
    ensure_default_categories(db)
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )
    access_token, _ = _issue_session_tokens(db, user, request, response)
    return user, access_token


def login_demo_user(
    db: Session, request: Request, response: Response
) -> tuple[User, str]:
    user = get_or_seed_demo_user(db)
    access_token, _ = _issue_session_tokens(db, user, request, response)
    return user, access_token


def refresh_access_token(
    db: Session, request: Request, response: Response
) -> tuple[User, str]:
    refresh_tok = request.cookies.get("refresh_token")
    if not refresh_tok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing.")
    try:
        payload = decode_token(refresh_tok)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    sid = payload.get("sid")
    sub = payload.get("sub")
    if not sid or not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed refresh token.")

    session = db.query(UserSession).filter(
        UserSession.id == uuid.UUID(sid),
        UserSession.user_id == uuid.UUID(sub),
    ).first()
    if not session or session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked.")

    user = db.query(User).filter(User.id == uuid.UUID(sub)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable.")

    access_token = create_access_token(subject=str(user.id), session_id=str(session.id))
    _set_auth_cookies(response, access_token, refresh_tok)
    return user, access_token


def logout_user(db: Session, request: Request, response: Response) -> None:
    sid = getattr(request.state, "session_id", None)
    if sid:
        try:
            session = db.query(UserSession).filter(UserSession.id == uuid.UUID(sid)).first()
            if session and session.revoked_at is None:
                session.revoked_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
    clear_auth_cookies(response)


def update_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.currency is not None:
        user.currency = payload.currency.upper().strip()
    if payload.monthly_income_goal is not None:
        user.monthly_income_goal = payload.monthly_income_goal
    if payload.savings_goal_pct is not None:
        user.savings_goal_pct = payload.savings_goal_pct
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, payload: ChangePasswordRequest) -> None:
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    user.hashed_password = hash_password(payload.new_password)
    db.commit()


def request_password_reset(db: Session, email: str) -> Optional[str]:
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user:
        return None
    token = generate_reset_token()
    user.password_reset_token = token
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    db.commit()
    return token


def confirm_password_reset(db: Session, token: str, new_password: str) -> None:
    user = db.query(User).filter(User.password_reset_token == token).first()
    if not user or not user.password_reset_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    exp = user.password_reset_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password reset token has expired.")
    user.hashed_password = hash_password(new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    # Revoke all active sessions for security
    db.query(UserSession).filter(
        UserSession.user_id == user.id,
        UserSession.revoked_at.is_(None),
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
