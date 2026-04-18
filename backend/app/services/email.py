"""Email service for verification codes."""

import smtplib
import time
from abc import ABC, abstractmethod
from email.mime.text import MIMEText
from typing import Optional

from app.config import settings

# Verification code expiry in seconds (5 minutes)
VERIFICATION_CODE_EXPIRY_SECONDS: int = 300
# Cooldown period in seconds (60 seconds)
VERIFICATION_CODE_COOLDOWN_SECONDS: int = 60


class BaseEmailService(ABC):
    """Abstract base class for email services."""

    @abstractmethod
    async def send_verification_code(self, email: str) -> str:
        """
        Send a verification code to given email address.
        Returns code sent (for mock service).
        """
        pass

    @abstractmethod
    async def verify_code(self, email: str, code: str) -> bool:
        """
        Verify a code for a given email address.
        Returns True if valid, False otherwise.
        """
        pass


class MockEmailService(BaseEmailService):
    """
    Mock email service for development.
    Returns "1234" as verification code.
    """

    def __init__(self) -> None:
        # Store codes as {email: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

    async def send_verification_code(self, email: str) -> str:
        """
        Send a mock verification code.
        Returns "1234".
        """
        code = "1234"
        self._codes[email] = (code, time.time())
        print(f"[Mock Email] Verification code for {email}: {code}")
        return code

    async def verify_code(self, email: str, code: str) -> bool:
        """
        Verify a code for given email address.
        Checks against stored code and clears it on success.
        """
        if email not in self._codes:
            return False

        stored_code, timestamp = self._codes[email]

        # Check if code has expired
        if time.time() - timestamp > VERIFICATION_CODE_EXPIRY_SECONDS:
            del self._codes[email]
            return False

        # Verify code
        if stored_code == code:
            # Clear the code after successful verification
            del self._codes[email]
            return True

        return False


class SMTPEmailService(BaseEmailService):
    """
    SMTP email service for production.
    Uses SMTP to send real email messages.
    """

    def __init__(self) -> None:
        # Store codes as {email: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

    async def send_verification_code(self, email: str) -> str:
        """
        Send verification code via SMTP.
        Returns the generated 4-digit code.
        """
        # Check cooldown
        if email in self._codes:
            _, last_timestamp = self._codes[email]
            if time.time() - last_timestamp < VERIFICATION_CODE_COOLDOWN_SECONDS:
                raise Exception(
                    f"Please wait {VERIFICATION_CODE_COOLDOWN_SECONDS} seconds before requesting another code"
                )

        # Generate a random 4-digit code
        import random
        code = f"{random.randint(1000, 9999)}"
        self._codes[email] = (code, time.time())

        try:
            # Create email message
            subject = "时光胶囊·校园 - 验证码"
            body = f"""
您好，

您的验证码是：{code}

验证码有效期为5分钟，请尽快完成验证。

如果这不是您本人的操作，请忽略此邮件。

时光胶囊·校园团队
"""
            message = MIMEText(body, "plain", "utf-8")
            message["Subject"] = subject
            message["From"] = settings.SMTP_FROM_EMAIL
            message["To"] = email

            # Send email
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(message)

            print(f"[SMTP Email] Verification code sent to {email}: {code}")

            return code

        except Exception as e:
            # Log the error but still return the code for development
            print(f"[SMTP Email Error] Failed to send email to {email}: {str(e)}")
            print(f"[SMTP Email] You can use this code for testing: {code}")
            return code

    async def verify_code(self, email: str, code: str) -> bool:
        """
        Verify a code for given email address.
        Checks against stored code and clears it on success.
        """
        if email not in self._codes:
            return False

        stored_code, timestamp = self._codes[email]

        # Check if code has expired
        if time.time() - timestamp > VERIFICATION_CODE_EXPIRY_SECONDS:
            del self._codes[email]
            return False

        # Verify code
        if stored_code == code:
            # Clear the code after successful verification
            del self._codes[email]
            return True

        return False


# Singleton instances
_email_service_instance: Optional[BaseEmailService] = None


def get_email_service() -> BaseEmailService:
    """
    Get appropriate email service based on configuration.
    Returns:
        - MockEmailService for development
        - SMTPEmailService for production
    """
    global _email_service_instance
    if _email_service_instance is None:
        if settings.EMAIL_PROVIDER == "smtp":
            _email_service_instance = SMTPEmailService()
        else:
            # Default to mock for safety
            if settings.EMAIL_PROVIDER != "mock":
                print(f"[Email] Unknown provider '{settings.EMAIL_PROVIDER}', using MockEmailService")
            _email_service_instance = MockEmailService()
    return _email_service_instance
