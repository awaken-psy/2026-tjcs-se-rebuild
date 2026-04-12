"""SMS service for verification codes."""

import time
from abc import ABC, abstractmethod

from app.config import settings

# Verification code expiry in seconds (5 minutes)
VERIFICATION_CODE_EXPIRY_SECONDS: int = 300


class BaseSMSService(ABC):
    """Abstract base class for SMS services."""

    @abstractmethod
    async def send_verification_code(self, phone: str) -> str:
        """
        Send a verification code to the given phone number.
        Returns the code sent (for mock service).
        """
        pass

    @abstractmethod
    async def verify_code(self, phone: str, code: str) -> bool:
        """
        Verify a code for the given phone number.
        Returns True if valid, False otherwise.
        """
        pass


class MockSMSService(BaseSMSService):
    """
    Mock SMS service for development.
    Per D-04: Always returns "123456" as the verification code.
    """

    def __init__(self) -> None:
        # Store codes as {phone: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

    async def send_verification_code(self, phone: str) -> str:
        """
        Send a mock verification code.
        Always returns "123456" per D-04.
        """
        code = "123456"
        self._codes[phone] = (code, time.time())
        return code

    async def verify_code(self, phone: str, code: str) -> bool:
        """
        Verify a code for the given phone number.
        Checks against stored code and clears it on success.
        """
        if phone not in self._codes:
            return False

        stored_code, timestamp = self._codes[phone]

        # Check if code has expired
        if time.time() - timestamp > VERIFICATION_CODE_EXPIRY_SECONDS:
            del self._codes[phone]
            return False

        # Verify the code
        if stored_code == code:
            # Clear the code after successful verification
            del self._codes[phone]
            return True

        return False


class AlibabaCloudSMSService(BaseSMSService):
    """
    Alibaba Cloud SMS service for production.
    This is a stub that will be implemented when production credentials are available.
    """

    async def send_verification_code(self, phone: str) -> str:
        """Send verification code via Alibaba Cloud SMS."""
        raise NotImplementedError("Alibaba Cloud SMS not yet configured")

    async def verify_code(self, phone: str, code: str) -> bool:
        """Verify code via Alibaba Cloud SMS."""
        raise NotImplementedError("Alibaba Cloud SMS not yet configured")


# Singleton instances
_sms_service_instance: BaseSMSService | None = None


def get_sms_service() -> BaseSMSService:
    """
    Get the appropriate SMS service based on configuration.
    Returns singleton MockSMSService for development, AlibabaCloudSMSService for production.
    """
    global _sms_service_instance
    if _sms_service_instance is None:
        if settings.SMS_PROVIDER == "mock":
            _sms_service_instance = MockSMSService()
        else:
            _sms_service_instance = AlibabaCloudSMSService()
    return _sms_service_instance
