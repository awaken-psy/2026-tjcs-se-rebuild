import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Base


EXPECTED_TABLES = [
    "users",
    "capsules",
    "media_refs",
    "comments",
    "likes",
    "reports",
    "device_tokens",
]


@pytest.mark.asyncio
async def test_all_models_registered():
    """Verify all 7 models are registered with Base.metadata."""
    table_names = set(Base.metadata.tables.keys())
    for table in EXPECTED_TABLES:
        assert table in table_names, f"Table '{table}' not found in Base.metadata"


@pytest.mark.asyncio
async def test_spatial_index_defined():
    """Verify GiST spatial index is defined on capsules.location."""
    capsule_table = Base.metadata.tables["capsules"]
    index_names = [idx.name for idx in capsule_table.indexes]
    assert "idx_capsules_location" in index_names, (
        f"Spatial index 'idx_capsules_location' not found. Got: {index_names}"
    )


@pytest.mark.asyncio
async def test_like_unique_constraint():
    """Verify unique constraint on likes (capsule_id, user_id)."""
    like_table = Base.metadata.tables["likes"]
    constraint_names = [
        c.name for c in like_table.constraints
        if hasattr(c, "name") and type(c).__name__ == "UniqueConstraint"
    ]
    assert "uq_likes_capsule_user" in constraint_names


@pytest.mark.asyncio
async def test_device_token_unique_constraint():
    """Verify unique constraint on device_tokens.token."""
    dt_table = Base.metadata.tables["device_tokens"]
    constraint_names = [
        c.name for c in dt_table.constraints
        if hasattr(c, "name") and type(c).__name__ == "UniqueConstraint"
    ]
    assert "uq_device_tokens_token" in constraint_names
