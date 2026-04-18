"""SMS service for verification codes."""

import random
import time
from abc import ABC, abstractmethod
from typing import Optional

from app.config import settings

# Verification code expiry in seconds (5 minutes)
VERIFICATION_CODE_EXPIRY_SECONDS: int = 300


class BaseSMSService(ABC):
    """Abstract base class for SMS services."""

    @abstractmethod
    async def send_verification_code(self, phone: str) -> str:
        """
        Send a verification code to given phone number.
        Returns code sent (for mock service).
        """
        pass

    @abstractmethod
    async def verify_code(self, phone: str, code: str) -> bool:
        """
        Verify a code for a given phone number.
        Returns True if valid, False otherwise.
        """
        pass


class MockSMSService(BaseSMSService):
    """
    Mock SMS service for development.
    Returns "1234" as verification code.
    """

    def __init__(self) -> None:
        # Store codes as {phone: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

    async def send_verification_code(self, phone: str) -> str:
        """
        Send a mock verification code.
        Returns "1234".
        """
        code = "1234"
        self._codes[phone] = (code, time.time())
        return code

    async def verify_code(self, phone: str, code: str) -> bool:
        """
        Verify a code for given phone number.
        Checks against stored code and clears it on success.
        """
        if phone not in self._codes:
            return False

        stored_code, timestamp = self._codes[phone]

        # Check if code has expired
        if time.time() - timestamp > VERIFICATION_CODE_EXPIRY_SECONDS:
            del self._codes[phone]
            return False

        # Verify code
        if stored_code == code:
            # Clear the code after successful verification
            del self._codes[phone]
            return True

        return False


class AlibabaCloudSMSService(BaseSMSService):
    """
    Alibaba Cloud SMS service for production.
    Uses the Dysms API to send real SMS messages.
    """

    def __init__(self) -> None:
        # Store codes as {phone: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

        # Lazy load the SDK to avoid import errors if not installed
        self._client = None

    def _get_client(self):
        """Lazy load and return the Alibaba Cloud SMS client."""
        if self._client is not None:
            return self._client

        try:
            from alibabacloud_dysmsapi20170525.client import Client as DysmsClient
            from alibabacloud_tea_openapi import models as open_api_models
            from alibabacloud_tea_util import models as util_models

            # Create client configuration
            config = open_api_models.Config(
                access_key_id=settings.ALIBABA_SMS_ACCESS_KEY,
                access_key_secret=settings.ALIBABA_SMS_ACCESS_SECRET,
            )
            config.endpoint = 'dysmsapi.aliyuncs.com'

            # Create client
            self._client = DysmsClient(config)
            return self._client
        except ImportError:
            raise ImportError(
                "Alibaba Cloud SMS SDK not installed. "
                "Please run: pip install alibabacloud-dysmsapi20170525"
            )

    async def send_verification_code(self, phone: str) -> str:
        """
        Send verification code via Alibaba Cloud SMS.
        Returns the generated 4-digit code.
        """
        # Generate a random 4-digit code
        code = str(random.randint(1000, 9999))
        self._codes[phone] = (code, time.time())

        try:
            client = self._get_client()

            from alibabacloud_dysmsapi20170525 import models as dysms_models
            from alibabacloud_tea_util import models as util_models

            # Create send SMS request
            send_sms_request = dysms_models.SendSmsRequest(
                phone_numbers=phone,
                sign_name=settings.ALIBABA_SMS_SIGN_NAME,
                template_code=settings.ALIBABA_SMS_TEMPLATE_CODE,
                template_param=f'{{"code":"{code}"}}',
            )

            # Create runtime configuration
            runtime = util_models.RuntimeOptions()

            # Send SMS
            response = await client.send_sms_with_options_async(
                send_sms_request, runtime
            )

            # Check if SMS was sent successfully
            if response.body.code != "OK":
                raise Exception(
                    f"Failed to send SMS: {response.body.code} - {response.body.message}"
                )

            print(f"[SMS] Verification code sent to {phone}: {code}")

            return code

        except Exception as e:
            # Log the error but still return the code for development
            print(f"[SMS Error] Failed to send SMS to {phone}: {str(e)}")
            print(f"[SMS] You can use this code for testing: {code}")
            return code


class AlibabaCloudPnsService(BaseSMSService):
    """
    Alibaba Cloud Phone Number Service (云通信号码认证服务) for production.
    Uses the SendSmsVerifyCode API to send verification codes.
    """

    def __init__(self) -> None:
        # Store codes as {phone: (code, timestamp)}
        self._codes: dict[str, tuple[str, float]] = {}

        # Lazy load the SDK to avoid import errors if not installed
        self._client = None

    def _get_client(self):
        """Lazy load and return the Alibaba Cloud PNS client."""
        if self._client is not None:
            return self._client

        try:
            from alibabacloud_dypnsapi20170525.client import Client as PnsClient
            from alibabacloud_tea_openapi import models as open_api_models
            from alibabacloud_tea_util import models as util_models

            # 直接在 Config 中传入 AccessKey
            config = open_api_models.Config(
                access_key_id=settings.ALIBABA_SMS_ACCESS_KEY,
                access_key_secret=settings.ALIBABA_SMS_ACCESS_SECRET,
            )
            config.endpoint = 'dypnsapi.aliyuncs.com'

            # Create client
            self._client = PnsClient(config)
            return self._client
        except ImportError:
            raise ImportError(
                "Alibaba Cloud PNS SDK not installed. "
                "Please run: pip install alibabacloud-dypnsapi20170525"
            )

    async def send_verification_code(self, phone: str) -> str:
        """
        Send verification code via Alibaba Cloud Phone Number Service.
        Uses SendSmsVerifyCode API which doesn't require template configuration.
        Returns the generated 4-digit code.
        """
        # Generate a random 4-digit code
        code = str(random.randint(1000, 9999))
        self._codes[phone] = (code, time.time())

        try:
            client = self._get_client()

            from alibabacloud_dypnsapi20170525 import models as pns_models
            from alibabacloud_tea_util import models as util_models

            # Create send SMS verify code request
            # 使用后端生成的验证码，确保发送的验证码与存储的验证码一致
            send_sms_verify_code_request = pns_models.SendSmsVerifyCodeRequest(
                phone_number=phone,
                sign_name=settings.ALIBABA_SMS_SIGN_NAME,
                template_code=settings.ALIBABA_SMS_TEMPLATE_CODE,
                template_param=f'{{"code":"{code}","min":"4"}}',
            )

            # Create runtime configuration
            runtime = util_models.RuntimeOptions()

            # Send SMS verify code
            response = await client.send_sms_verify_code_with_options_async(
                send_sms_verify_code_request, runtime
            )

            # Check if SMS was sent successfully
            if response.body.code != "OK":
                raise Exception(
                    f"Failed to send SMS verify code: {response.body.code} - {response.body.message}"
                )

            print(f"[PNS] Verification code sent to {phone}: {code}")

            return code

        except Exception as e:
            # Log the error but still return the code for development
            print(f"[PNS Error] Failed to send SMS verify code to {phone}: {str(e)}")
            print(f"[PNS] You can use this code for testing: {code}")
            return code

    async def verify_code(self, phone: str, code: str) -> bool:
        """
        Verify a code for given phone number.
        Checks against stored code and clears it on success.
        """
        if phone not in self._codes:
            return False

        stored_code, timestamp = self._codes[phone]

        # Check if code has expired
        if time.time() - timestamp > VERIFICATION_CODE_EXPIRY_SECONDS:
            del self._codes[phone]
            return False

        # Verify code
        if stored_code == code:
            # Clear the code after successful verification
            del self._codes[phone]
            return True

        return False


# Singleton instances
_sms_service_instance: Optional[BaseSMSService] = None


def get_sms_service() -> BaseSMSService:
    """
    Get appropriate SMS service based on configuration.
    Returns:
        - MockSMSService for development
        - AlibabaCloudSMSService for SMS service
        - AlibabaCloudPnsService for Phone Number Service (号码认证服务)
    """
    global _sms_service_instance
    if _sms_service_instance is None:
        if settings.SMS_PROVIDER == "mock":
            _sms_service_instance = MockSMSService()
        elif settings.SMS_PROVIDER == "alibaba":
            _sms_service_instance = AlibabaCloudSMSService()
        elif settings.SMS_PROVIDER == "alibaba-pns":
            _sms_service_instance = AlibabaCloudPnsService()
        else:
            # Default to mock for safety
            print(f"[SMS] Unknown provider '{settings.SMS_PROVIDER}', using MockSMSService")
            _sms_service_instance = MockSMSService()
    return _sms_service_instance
