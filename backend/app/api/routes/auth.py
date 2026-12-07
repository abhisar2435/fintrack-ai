from datetime import datetime, timezone
from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.rate_limit import rate_limiter
from app.database.connection import get_db
from app.models.user import User, UserSession
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    UserLogin,
    UserOut,
    UserProfileUpdate,
    UserRegister,
    UserSessionOut,
)
from app.services.auth_service import (
    change_password,
    confirm_password_reset,
    login_demo_user,
    login_user,
    logout_user,
    refresh_access_token,
    register_user,
    request_password_reset,
    update_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication & User Management"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegister,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"auth:{ip}", settings.AUTH_RATE_LIMIT_PER_MINUTE)
    user, token = register_user(db, payload, request, response)
    return AuthResponse(user=UserOut.model_validate(user), access_token=token, message="Registration successful")


@router.post("/login", response_model=AuthResponse)
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"auth:{ip}", settings.AUTH_RATE_LIMIT_PER_MINUTE)
    user, token = login_user(db, payload, request, response)
    return AuthResponse(user=UserOut.model_validate(user), access_token=token, message="Login successful")


@router.post("/demo", response_model=AuthResponse)
def demo_login(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user, token = login_demo_user(db, request, response)
    return AuthResponse(
        user=UserOut.model_validate(user),
        access_token=token,
        message="Signed in to clearly labeled Demo Mode with realistic sample data",
    )


@router.post("/refresh", response_model=AuthResponse)
def refresh_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user, token = refresh_access_token(db, request, response)
    return AuthResponse(user=UserOut.model_validate(user), access_token=token, message="Token refreshed")


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    logout_user(db, request, response)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_user_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = update_profile(db, current_user, payload)
    return UserOut.model_validate(updated)


@router.post("/change-password")
def change_user_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    change_password(db, current_user, payload)
    return {"message": "Password updated successfully."}


@router.post("/password-reset/request")
def password_reset_request(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    token = request_password_reset(db, payload.email)
    resp = {"message": "If an account with that email exists, password reset instructions have been issued."}
    if settings.ENVIRONMENT == "development" and token:
        resp["dev_reset_token"] = token
    return resp


@router.post("/password-reset/confirm")
def password_reset_confirm(
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
):
    confirm_password_reset(db, payload.token, payload.new_password)
    return {"message": "Password has been reset. Please sign in with your new password."}


@router.get("/sessions", response_model=List[UserSessionOut])
def list_active_sessions(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_sid = getattr(request.state, "session_id", None)
    now = datetime.now(timezone.utc)
    sessions = (
        db.query(UserSession)
        .filter(
            UserSession.user_id == current_user.id,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        .order_by(UserSession.created_at.desc())
        .all()
    )
    out = []
    for s in sessions:
        out.append(
            UserSessionOut(
                id=s.id,
                user_agent=s.user_agent,
                ip_address=s.ip_address,
                created_at=s.created_at,
                expires_at=s.expires_at,
                is_current=(str(s.id) == current_sid),
            )
        )
    return out


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id, UserSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Session revoked."}
