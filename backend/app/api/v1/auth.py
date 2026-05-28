"""Authentication endpoints for registration and login."""

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.rate_limit import limiter

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.auth import (
    AuthResponse,
    EmailCodeRequest,
    PasswordResetCodeRequest,
    PasswordResetRequest,
    SMSCodeRequest,
    TokenPair,
    UserCreateEmail,
    UserCreatePhone,
    UserLogin,
)
from app.schemas.user import ErrorResponse, UserResponse
from app.services.auth import (
    blacklist_token,
    check_account_locked,
    create_token_pair,
    decode_token,
    handle_failed_login,
    handle_successful_login,
    hash_password,
    is_token_blacklisted,
    validate_password_strength,
    verify_password,
)
from app.services.email import get_email_service
from app.services.sms import get_sms_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register/email",
    response_model=AuthResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid email code"},
        409: {"model": ErrorResponse, "description": "Email already registered"},
        422: {"model": ErrorResponse, "description": "Weak password"},
    },
)
@limiter.limit("5/minute")
async def register_email(
    request: Request,
    body: UserCreateEmail,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """
    Register a new user with email, verification code, and password.
    Per D-01: Email/password registration with verification.
    """
    # Verify email verification code
    email_service = get_email_service()
    if not await email_service.verify_code(body.email, body.verification_code):
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                detail="Invalid or expired verification code",
                code="INVALID_EMAIL_CODE",
            ).model_dump(),
        )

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

    return AuthResponse(
        id=user.id,
        email=user.email,
        phone=user.phone,
        display_name=user.display_name,
        role=user.role.value,
        created_at=user.created_at.isoformat(),
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
    )


@router.post(
    "/register/phone",
    response_model=AuthResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid SMS code"},
        409: {"model": ErrorResponse, "description": "Phone already registered"},
    },
)
@limiter.limit("5/minute")
async def register_phone(
    request: Request,
    body: UserCreatePhone,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """
    Register a new user with phone, SMS verification code, and password.
    Per D-01: Phone/SMS registration with verification and password.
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

    # Validate password strength per D-03
    if not validate_password_strength(body.password):
        raise HTTPException(
            status_code=422,
            detail=ErrorResponse(
                detail="Password must be at least 8 characters with both letters and digits",
                code="WEAK_PASSWORD",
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

    # Create user with derived display name and password hash
    display_name = body.display_name or f"User****{body.phone[-4:]}"
    user = User(
        email=None,  # Changed from placeholder to None
        phone=body.phone,
        display_name=display_name,
        role=UserRole.user,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)

    return AuthResponse(
        id=user.id,
        email=user.email,
        phone=user.phone,
        display_name=user.display_name,
        role=user.role.value,
        created_at=user.created_at.isoformat(),
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
    )


@router.post(
    "/sms-code",
    responses={
        200: {"description": "SMS code sent"},
    },
)
@limiter.limit("3/minute")
async def request_sms_code(
    request: Request,
    body: SMSCodeRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Request SMS verification code for phone registration or login.
    SMS codes can be requested for both new and existing phone numbers.
    """
    # Send SMS code regardless of registration status
    # (allows existing users to login via SMS)
    sms_service = get_sms_service()
    await sms_service.send_verification_code(body.phone)

    return {"detail": "Verification code sent", "code": "SMS_SENT"}


@router.post(
    "/email-code",
    responses={
        200: {"description": "Email verification code sent"},
    },
)
@limiter.limit("3/minute")
async def request_email_code(
    request: Request,
    body: EmailCodeRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Request email verification code for registration.
    Email codes can be requested for any email address.
    """
    email_service = get_email_service()
    await email_service.send_verification_code(body.email)

    return {"detail": "Verification code sent", "code": "EMAIL_CODE_SENT"}


@router.post(
    "/login",
    response_model=AuthResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        403: {"model": ErrorResponse, "description": "Account deactivated or locked"},
    },
)
@limiter.limit("10/minute")
async def login(
    request: Request,
    body: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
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
            # Handle failed login for account lockout (D-08)
            if user:
                await handle_failed_login(user, db)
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

        if (
            not user
            or not password_hash
            or not verify_password(body.password, password_hash)
        ):
            # Handle failed login for account lockout (D-08)
            if user:
                await handle_failed_login(user, db)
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

    # Check if account is locked (D-08)
    if await check_account_locked(user):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Account locked. Try again in 15 minutes",
                code="ACCOUNT_LOCKED",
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

    # Handle successful login - reset lockout counter (D-08)
    await handle_successful_login(user, db)

    # Create token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)

    return AuthResponse(
        id=user.id,
        email=user.email,
        phone=user.phone,
        display_name=user.display_name,
        role=user.role.value,
        created_at=user.created_at.isoformat(),
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
    )


@router.post(
    "/refresh",
    responses={
        200: {"description": "Tokens refreshed"},
        401: {"model": ErrorResponse, "description": "Invalid or revoked token"},
    },
)
async def refresh_tokens(
    response: Response,
    db: AsyncSession = Depends(get_db),
    refresh_token: str | None = Cookie(None),
    authorization: str | None = Header(None),
) -> dict:
    """
    Refresh access and refresh tokens.
    Per D-07: Token rotation - blacklist old refresh token on each refresh.
    """
    # Support refresh token from Authorization header (mobile clients)
    if not refresh_token and authorization and authorization.startswith("Bearer "):
        refresh_token = authorization[7:]

    if not refresh_token:
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="No refresh token",
                code="NO_REFRESH_TOKEN",
            ).model_dump(),
        )

    # Decode and validate token
    payload = decode_token(refresh_token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="Invalid refresh token",
                code="INVALID_TOKEN",
            ).model_dump(),
        )

    # Verify token type
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="Invalid token type",
                code="INVALID_TOKEN_TYPE",
            ).model_dump(),
        )

    # Check if token is blacklisted (D-09)
    jti = payload.get("jti")
    if jti and is_token_blacklisted(jti):
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="Token revoked",
                code="TOKEN_REVOKED",
            ).model_dump(),
        )

    # Blacklist old refresh token (D-07: rotation)
    if jti:
        blacklist_token(jti)

    # Get user
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="Invalid token payload",
                code="INVALID_TOKEN",
            ).model_dump(),
        )

    user = await db.get(User, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="User not found or inactive",
                code="USER_NOT_FOUND",
            ).model_dump(),
        )

    # Check if account is locked
    if await check_account_locked(user):
        raise HTTPException(
            status_code=401,
            detail=ErrorResponse(
                detail="Account locked",
                code="ACCOUNT_LOCKED",
            ).model_dump(),
        )

    # Create new token pair and set cookies
    token_pair = create_token_pair(user.id)
    _set_cookies(response, token_pair)
    return {"detail": "Tokens refreshed", "code": "TOKENS_REFRESHED"}


@router.post(
    "/logout",
    responses={
        200: {"description": "Logged out"},
    },
)
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(None),
) -> dict:
    """
    Logout user by blacklisting refresh token and clearing cookies.
    Per D-05, D-09.
    """
    # Decode and blacklist refresh token if present
    if refresh_token:
        payload = decode_token(refresh_token)
        if payload and payload.get("jti"):
            blacklist_token(payload["jti"])

    # Clear auth cookies
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")

    return {"detail": "Logged out", "code": "LOGGED_OUT"}


@router.post(
    "/password-reset-code",
    responses={
        200: {"description": "Reset code sent"},
        400: {"model": ErrorResponse, "description": "Invalid format"},
        404: {"model": ErrorResponse, "description": "Account not found"},
    },
)
@limiter.limit("3/minute")
async def password_reset_code(
    request: Request,
    body: PasswordResetCodeRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Send password reset verification code via email or SMS.
    Per requirements: Send verification code and verify user exists.
    """
    # Find user by email or phone
    user = None
    if body.email:
        result = await db.execute(select(User).where(User.email == body.email))
        user = result.scalar_one_or_none()
    elif body.phone:
        result = await db.execute(select(User).where(User.phone == body.phone))
        user = result.scalar_one_or_none()

    # Return 404 if user not found (per requirement #4)
    if not user:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Account not found",
                code="ACCOUNT_NOT_FOUND"
            ).model_dump()
        )

    # Send verification code
    if body.email:
        email_service = get_email_service()
        await email_service.send_verification_code(body.email)
    else:
        sms_service = get_sms_service()
        await sms_service.send_verification_code(body.phone)

    return {"detail": "Verification code sent", "code": "RESET_CODE_SENT"}


@router.post(
    "/password-reset",
    responses={
        200: {"description": "Password reset successfully"},
        400: {"model": ErrorResponse, "description": "Invalid code"},
        404: {"model": ErrorResponse, "description": "Account not found"},
        422: {"model": ErrorResponse, "description": "Weak password"},
    },
)
@limiter.limit("5/minute")
async def password_reset(
    request: Request,
    body: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Reset password with verification code.
    Per requirements: Verify code and update password.
    """
    # Find user by email or phone
    user = None
    if body.email:
        result = await db.execute(select(User).where(User.email == body.email))
        user = result.scalar_one_or_none()

        # Verify email code
        if not await get_email_service().verify_code(body.email, body.code):
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    detail="Invalid or expired verification code",
                    code="INVALID_CODE"
                ).model_dump()
            )
    elif body.phone:
        result = await db.execute(select(User).where(User.phone == body.phone))
        user = result.scalar_one_or_none()

        # Verify SMS code
        if not await get_sms_service().verify_code(body.phone, body.code):
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    detail="Invalid or expired verification code",
                    code="INVALID_CODE"
                ).model_dump()
            )

    if not user:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Account not found",
                code="ACCOUNT_NOT_FOUND"
            ).model_dump(),
        )

    # Validate password strength
    if not validate_password_strength(body.new_password):
        raise HTTPException(
            status_code=422,
            detail=ErrorResponse(
                detail="Password must be at least 8 characters with both letters and digits",
                code="WEAK_PASSWORD"
            ).model_dump(),
        )

    # Update password
    user.password_hash = hash_password(body.new_password)
    await db.commit()

    return {"detail": "Password reset successfully", "code": "PASSWORD_RESET"}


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

    # Set refresh token cookie with path restricted to auth endpoints
    # Path allows both /refresh and /logout to access the token
    response.set_cookie(
        key="refresh_token",
        value=token_pair.refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=30 * 24 * 3600,  # 30 days per D-06
        path="/api/v1/auth",
    )
