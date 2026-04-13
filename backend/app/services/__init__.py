"""Services package."""

from app.services.auth import (
    create_access_token,
    create_refresh_token,
    create_token_pair,
    decode_token,
    hash_password,
    pwd_context,
    validate_password_strength,
    verify_password,
)
from app.services.sms import (
    AlibabaCloudSMSService,
    BaseSMSService,
    MockSMSService,
    get_sms_service,
)
from app.services.stats import (
    decrement_likes,
    get_capsule_stats,
    increment_likes,
    increment_unlocks,
    record_view,
)

__all__ = [
    # Auth service
    "pwd_context",
    "hash_password",
    "verify_password",
    "validate_password_strength",
    "create_access_token",
    "create_refresh_token",
    "create_token_pair",
    "decode_token",
    # SMS service
    "BaseSMSService",
    "MockSMSService",
    "AlibabaCloudSMSService",
    "get_sms_service",
    # Stats service
    "record_view",
    "get_capsule_stats",
    "increment_likes",
    "decrement_likes",
    "increment_unlocks",
]
