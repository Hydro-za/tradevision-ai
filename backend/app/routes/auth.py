"""
Auth endpoints, backed by real Postgres persistence.

Password reset emails send via Resend (app/services/email_service.py) when
RESEND_API_KEY is configured. If it isn't, and ENVIRONMENT=development, the
token is echoed in the response instead so the flow stays testable locally
without an email account. In production with no Resend key configured, the
email silently fails to send — that's logged loudly but the API still
returns 202, since revealing send failures here would leak which emails
are registered.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user_id
from app.config import settings
from app.database.session import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
)
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.services.email_service import send_password_reset_email
from app.services.user_service import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_valid_reset_token,
    set_reset_token,
    update_password,
)

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    existing = await get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists"
        )

    user = await create_user(
        db, email=payload.email, hashed_password=hash_password(payload.password), full_name=payload.full_name
    )
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = await get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password"
        )

    access_expiry = 60 * 24 * 30 if payload.remember_me else None  # 30 days vs default
    return TokenResponse(
        access_token=create_access_token(str(user.id), expires_minutes=access_expiry),
        refresh_token=create_refresh_token(str(user.id)),
    )


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)) -> dict:
    user = await get_user_by_email(db, payload.email)
    response = {"message": "If that email exists, a reset link has been sent."}

    if user is None:
        return response  # don't reveal whether the email exists

    token = await set_reset_token(db, user)
    email_sent = send_password_reset_email(user.email, token)

    if not email_sent and settings.ENVIRONMENT == "development":
        # Resend isn't configured (or the send failed) — surface the token
        # directly so the flow is still testable locally. Never do this
        # in production; email_sent being False there is a silent failure
        # by design (see module docstring), logged but not exposed here.
        response["dev_reset_token"] = token

    return response


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)) -> dict:
    user = await get_user_by_valid_reset_token(db, payload.token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token"
        )

    await update_password(db, user, hash_password(payload.new_password))
    return {"message": "Password updated successfully"}


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshTokenRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    decoded = decode_token(payload.refresh_token)
    if decoded is None or decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token"
        )

    user = await get_user_by_id(db, decoded["sub"])
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),  # rotate on use
    )


@router.get("/me", response_model=UserOut)
async def get_me(
    user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)
) -> UserOut:
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserOut(id=str(user.id), email=user.email, full_name=user.full_name, created_at=user.created_at)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout() -> dict:
    # Stateless JWT — logout is a client-side token discard. If a refresh
    # token blocklist is added later, revocation happens here.
    return {"message": "Logged out"}
