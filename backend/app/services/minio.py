"""MinIO service layer with async wrappers for presigned URL generation.

Provides MinioService class for generating presigned PUT/GET URLs,
file verification, and object management. All MinIO SDK calls are
wrapped in run_in_threadpool for async compatibility.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from minio import Minio
from minio.error import S3Error
from fastapi.concurrency import run_in_threadpool

from app.config import settings


def generate_object_key(prefix: str, extension: str) -> str:
    """Generate safe object key with UUID.

    Per T-04-01 security threat mitigation: uses uuid4() for all object keys
    to prevent path traversal attacks and filename collisions.
    Also sanitizes prefix to strip ../ components.
    """
    # Sanitize prefix: remove leading/trailing slashes, collapse dots
    import re
    # Remove any .. path traversal components
    safe_prefix = re.sub(r'/+', '/', prefix).strip('/')
    safe_prefix = re.sub(r'\.\.[^/]*/?', '', safe_prefix)
    return f"{safe_prefix}/{uuid4()}.{extension}"


class MinioService:
    """Async-compatible MinIO service for presigned URL generation.

    All MinIO SDK calls are wrapped in run_in_threadpool() to avoid
    blocking the FastAPI event loop (per RESEARCH.md pitfall 1).
    """

    def __init__(self) -> None:
        self._client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self._bucket = settings.MINIO_BUCKET

    async def presigned_put_url(
        self, object_name: str, expires: timedelta = timedelta(minutes=10)
    ) -> str:
        """Generate presigned PUT URL for client-side upload.

        Per D-01, D-03: Generate presigned PUT URL for client upload.
        10-minute expiry gives sufficient upload time (per RESEARCH.md pitfall 2).

        Args:
            object_name: The object key to upload to.
            expires: URL expiration time, default 10 minutes.

        Returns:
            Presigned PUT URL string.
        """
        return await run_in_threadpool(
            self._client.presigned_put_object,
            self._bucket,
            object_name,
            expires,
        )

    async def presigned_get_url(
        self, object_name: str, expires: timedelta = timedelta(minutes=5)
    ) -> str:
        """Generate presigned GET URL for image access.

        Per D-08, D-09: Generate presigned GET URL for image access.
        5-minute expiry per CONTEXT.md.

        Args:
            object_name: The object key to access.
            expires: URL expiration time, default 5 minutes.

        Returns:
            Presigned GET URL string.
        """
        return await run_in_threadpool(
            self._client.presigned_get_object,
            self._bucket,
            object_name,
            expires,
        )

    async def stat_object(self, object_name: str):
        """Verify file exists and get metadata.

        Per D-02: Use stat_object to verify file exists, get size and content_type.

        Args:
            object_name: The object key to check.

        Returns:
            ObjectStat if found, None if not found.
        """
        try:
            return await run_in_threadpool(
                self._client.stat_object,
                self._bucket,
                object_name,
            )
        except S3Error as e:
            if e.code == "NoSuchKey":
                return None
            raise

    async def remove_object(self, object_name: str) -> bool:
        """Delete single object from MinIO.

        Args:
            object_name: The object key to delete.

        Returns:
            True on success, False on failure.
        """
        try:
            await run_in_threadpool(
                self._client.remove_object,
                self._bucket,
                object_name,
            )
            return True
        except S3Error:
            return False

    async def remove_objects_by_prefix(self, prefix: str) -> int:
        """Delete all objects with given prefix.

        Per D-06: Used for cascade delete when capsule is deleted.
        Uses list_objects then remove_object for each match.

        Args:
            prefix: The prefix to match objects.

        Returns:
            Count of deleted objects.
        """
        objects = await run_in_threadpool(
            self._client.list_objects,
            self._bucket,
            prefix=prefix,
            recursive=True,
        )
        count = 0
        for obj in objects:
            success = await self.remove_object(obj.object_name)
            if success:
                count += 1
        return count

    def ensure_bucket_exists(self) -> None:
        """Create bucket if missing.

        Per RESEARCH.md pitfall 4: First deployment fails if bucket doesn't exist.
        Should be called on app startup.
        """
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)


# Singleton instance
_minio_service_instance: MinioService | None = None


def get_minio_service() -> MinioService:
    """Singleton getter for dependency injection.

    Returns:
        MinioService instance.
    """
    global _minio_service_instance
    if _minio_service_instance is None:
        _minio_service_instance = MinioService()
    return _minio_service_instance
