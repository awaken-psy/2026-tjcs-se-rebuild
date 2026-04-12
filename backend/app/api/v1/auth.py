"""Authentication endpoints for registration and login."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.auth import SMSCodeRequest, TokenPair, UserCreateEmail, UserCreatePhone, UserLogin
from app.schemas.user import ErrorResponse, UserResponse
from app.services.auth import (
    create_token_pair,
    decode_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.services.sms import get_sms_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register/email",
    response_model=UserResponse,
    responses={
        409: {"model": ErrorResponse, "description": "Email already registered"},
        422: {"model": ErrorResponse, "description": "Weak password"},
    },
)
async def register_email(
    body: UserCreateEmail,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Register a new user with email and password.
    Per D-01: Email/password registration with verification.
    """
    # Validate password strength per D-03
    if not validate_password_strength(body.password):
        raise HTTPException(
            status_code=422,
            detail=ErrorResponse(
                detail="Password must be at least 8 characters with both letters and digits",
                code="WEAK_PASSWORD",
            ).model_dump(),
        )

    # Check if email already exists
    result = await db.execute(select(User).where(User.email == body.email))
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail=ErrorResponse(
                detail="Email already registered",
                code="EMAIL_EXISTS",
            ).model_dump(),
        )

    # Create user
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        display_name=body.display_name,
        role=UserRole.user,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)
    return UserResponse.model_validate(user)


@router.post(
    "/register/phone",
    response_model=UserResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid SMS code"},
        409: {"model": ErrorResponse, "description": "Phone already registered"},
    },
)
async def register_phone(
    body: UserCreatePhone,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Register a new user with phone and SMS verification code.
    Per D-01: Phone/SMS registration with verification.
    """
    sms_service = get_sms_service()

    # Verify SMS code
    if not await sms_service.verify_code(body.phone, body.verification_code):
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                detail="Invalid or expired verification code",
                code="INVALID_SMS_CODE",
            ).model_dump(),
        )

    # Check if phone already exists
    result = await db.execute(select(User).where(User.phone == body.phone))
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail=ErrorResponse(
                detail="Phone already registered",
                code="PHONE_EXISTS",
            ).model_dump(),
        )

    # Create user with derived display name and placeholder email
    display_name = body.display_name or f"User****{body.phone[-4:]}"
    # Generate placeholder email using phone number (unique)
    placeholder_email = f"phone_{body.phone}@placeholder.internal"
    user = User(
        email=placeholder_email,
        phone=body.phone,
        display_name=display_name,
        role=UserRole.user,
        password_hash=None,  # Phone-only users may not have password
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)
    return UserResponse.model_validate(user)


@router.post(
    "/sms-code",
    responses={
        200: {"description": "SMS code sent"},
        409: {"model": ErrorResponse, "description": "Phone already registered"},
    },
)
async def request_sms_code(
    body: SMSCodeRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Request SMS verification code for phone registration.
    """
    # Check if phone already registered
    result = await db.execute(select(User).where(User.phone == body.phone))
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail=ErrorResponse(
                detail="Phone already registered",
                code="PHONE_EXISTS",
            ).model_dump(),
        )

    # Send SMS code
    sms_service = get_sms_service()
    await sms_service.send_verification_code(body.phone)

    return {"detail": "Verification code sent", "code": "SMS_SENT"}


@router.post(
    "/login",
    response_model=UserResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        403: {"model": ErrorResponse, "description": "Account deactivated"},
    },
)
async def login(
    body: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Login with email/password or phone/SMS code.
    Per AUTH-03: Dual login method support.
    """
    user: User | None = None

    # Determine login method
    if body.email and body.password:
        # Email/password login
        result = await db.execute(select(User).where(User.email == body.email))
        user = result.scalar_one_or_none()

        # Timing attack prevention: always hash even if user not found
        dummy_hash = hash_password("dummy_password_for_timing")
        password_hash = user.password_hash if user else dummy_hash

        if not user or not verify_password(body.password, password_hash):
            # TODO: D-08 account lockout check
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    detail="Invalid credentials",
                    code="INVALID_CREDENTIALS",
                ).model_dump(),
            )

    elif body.phone and body.verification_code:
        # Phone/SMS login
        sms_service = get_sms_service()

        if not await sms_service.verify_code(body.phone, body.verification_code):
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    detail="Invalid verification code",
                    code="INVALID_SMS_CODE",
                ).model_dump(),
            )

        result = await db.execute(select(User).where(User.phone == body.phone))
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    detail="Phone not registered",
                    code="PHONE_NOT_FOUND",
                ).model_dump(),
            )

    elif body.phone and body.password:
        # Phone/password login (alternative method)
        result = await db.execute(select(User).where(User.phone == body.phone))
        user = result.scalar_one_or_none()

        dummy_hash = hash_password("dummy_password_for_timing")
        password_hash = user.password_hash if user else dummy_hash

        if not user or not password_hash or not verify_password(body.password, password_hash):
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    detail="Invalid credentials",
                    code="INVALID_CREDENTIALS",
                ).model_dump(),
            )

    else:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                detail="Must provide email+password, phone+verification_code, or phone+password",
                code="MISSING_CREDENTIALS",
            ).model_dump(),
        )

    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Account deactivated",
                code="ACCOUNT_DEACTIVATED",
            ).model_dump(),
        )

    # Create token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)
    return UserResponse.model_validate(user)


def _set_cookies(response: Response, token_pair: TokenPair) -> None:
    """
    Set HttpOnly cookies per D-05.
    Access token: 1 hour, refresh token: 30 days.
    """
    # Set access token cookie
    response.set_cookie(
        key="access_token",
        value=token_pair.access_token,
        httponly=True,
        secure=False,  # False for dev, True for prod
        samesite="lax",
        max_age=3600,  # 1 hour per D-06
    )

    # Set refresh token cookie with restricted path
    response.set_cookie(
        key="refresh_token",
        value=token_pair.refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=30 * 24 * 3600,  # 30 days per D-06
        path="/api/v1/auth/refresh",
    )
