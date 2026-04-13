"""Integration tests for media API endpoints."""
import pytest
from httpx import AsyncClient


# Placeholder tests - Wave 0 requirements from VALIDATION.md

@pytest.mark.asyncio
async def test_presign_capsule_image():
    """POST /capsules/{id}/media/presign returns presigned URL."""
    pass  # TODO: 04-02-01


@pytest.mark.asyncio
async def test_confirm_upload():
    """POST /capsules/{id}/media/confirm verifies upload and creates MediaRef."""
    pass  # TODO: 04-02-01


@pytest.mark.asyncio
async def test_list_media():
    """GET /capsules/{id}/media returns list of media items."""
    pass  # TODO: implement


@pytest.mark.asyncio
async def test_delete_media():
    """DELETE /media/{id} removes media from MinIO and database."""
    pass  # TODO: 04-04-01


@pytest.mark.asyncio
async def test_avatar_upload():
    """POST /users/me/avatar/presign and confirm flow."""
    pass  # TODO: 04-03-01


@pytest.mark.asyncio
async def test_rate_limit():
    """Presign endpoint rate limited to 20/minute per user."""
    pass  # TODO: 04-04-02
