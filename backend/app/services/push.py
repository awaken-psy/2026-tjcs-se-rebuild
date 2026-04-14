"""Push notification service for time capsule unlock notifications.

Per D-01: Mock service for development, JPush for production.
Per D-03: PushService abstract interface + MockPushService + JPushService.
Per D-20: Push failures are logged only, never block business logic.
"""

import base64
import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx
from sqlalchemy import select

from app.config import settings
from app.models.device_token import DeviceToken

logger = logging.getLogger(__name__)


class BasePushService(ABC):
    """Abstract base class for push notification services."""

    @abstractmethod
    async def send_notification(
        self,
        db: Any,
        user_ids: list[int],
        title: str,
        content: str,
        extra: dict | None = None,
    ) -> dict[str, Any]:
        """
        Send a push notification to the given users.

        Args:
            db: AsyncSession for querying device tokens.
            user_ids: List of user IDs to notify.
            title: Notification title.
            content: Notification body text.
            extra: Optional extra data payload.

        Returns:
            Dict with success status, provider name, and sent count.
        """
        pass


class MockPushService(BasePushService):
    """Mock push service for development environment.

    Per D-01: Logs notifications instead of sending them.
    """

    async def send_notification(
        self,
        db: Any,
        user_ids: list[int],
        title: str,
        content: str,
        extra: dict | None = None,
    ) -> dict[str, Any]:
        # Per D-20: empty user_ids is a no-op success
        if not user_ids:
            logger.debug("MockPush: no user_ids provided, skipping")
            return {"success": True, "provider": "mock", "sent_count": 0}

        # Query device tokens for the target users
        stmt = select(DeviceToken.token).where(DeviceToken.user_id.in_(user_ids))
        result = await db.execute(stmt)
        tokens = list(result.scalars().all())

        if not tokens:
            logger.debug(
                "MockPush: no device tokens found for user_ids=%s", user_ids
            )
            return {"success": True, "provider": "mock", "sent_count": 0}

        # Log the mock notification per D-01
        logger.info(
            "MockPush: sending notification to %d device(s) for %d user(s)",
            len(tokens),
            len(user_ids),
        )
        logger.info(
            "MockPush: title='%s', content='%s', extra=%s",
            title,
            content,
            extra,
        )

        return {"success": True, "provider": "mock", "sent_count": len(tokens)}


class JPushService(BasePushService):
    """JPush push service for production environment.

    Per D-20: Push failures are logged only, never raise exceptions.
    Per D-19: Notification content is title + hint text, never full capsule content.
    """

    JPUSH_API_URL = "https://api.jpush.cn/v3/push"

    def __init__(self) -> None:
        self._app_key = settings.JPUSH_APP_KEY
        self._master_secret = settings.JPUSH_MASTER_SECRET

    async def send_notification(
        self,
        db: Any,
        user_ids: list[int],
        title: str,
        content: str,
        extra: dict | None = None,
    ) -> dict[str, Any]:
        # Per D-20: empty user_ids is a no-op success
        if not user_ids:
            return {"success": True, "provider": "jpush", "sent_count": 0}

        # Query device tokens for the target users
        stmt = select(DeviceToken.token).where(DeviceToken.user_id.in_(user_ids))
        result = await db.execute(stmt)
        tokens = list(result.scalars().all())

        if not tokens:
            logger.debug(
                "JPush: no device tokens found for user_ids=%s", user_ids
            )
            return {"success": True, "provider": "jpush", "sent_count": 0}

        # Build JPush API payload
        payload: dict[str, Any] = {
            "platform": "all",
            "audience": {"registration_id": tokens},
            "notification": {
                "alert": content,
                "title": title,
            },
            "options": {"time_to_live": 86400},
        }

        # Add extra data if provided
        if extra:
            payload["message"] = {"msg_content": extra}

        # Build Basic Auth header (app_key:master_secret)
        credentials = base64.b64encode(
            f"{self._app_key}:{self._master_secret}".encode()
        ).decode()

        headers = {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
        }

        # Per D-20: push failure only logs, never raises
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self.JPUSH_API_URL,
                    json=payload,
                    headers=headers,
                )

                if response.status_code == 200:
                    logger.info(
                        "JPush: sent to %d device(s), response=%s",
                        len(tokens),
                        response.text,
                    )
                    return {
                        "success": True,
                        "provider": "jpush",
                        "sent_count": len(tokens),
                    }
                else:
                    logger.warning(
                        "JPush: push failed, status=%d, body=%s",
                        response.status_code,
                        response.text,
                    )
                    return {
                        "success": False,
                        "provider": "jpush",
                        "sent_count": 0,
                        "error": f"HTTP {response.status_code}: {response.text}",
                    }

        except Exception as exc:
            logger.error("JPush: push error: %s", exc, exc_info=True)
            return {
                "success": False,
                "provider": "jpush",
                "sent_count": 0,
                "error": str(exc),
            }


# Singleton instance
_push_service_instance: BasePushService | None = None


def get_push_service() -> BasePushService:
    """
    Get the appropriate push service based on configuration.

    Per D-01/D-03: Returns MockPushService for development,
    JPushService for production. Singleton pattern.
    """
    global _push_service_instance
    if _push_service_instance is None:
        if settings.PUSH_PROVIDER == "jpush":
            _push_service_instance = JPushService()
        else:
            _push_service_instance = MockPushService()
    return _push_service_instance
