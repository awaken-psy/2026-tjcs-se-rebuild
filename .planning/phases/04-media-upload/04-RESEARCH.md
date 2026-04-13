# Phase 04: Media Upload - Research

**Researched:** 2026-04-14
**Phase Goal:** Users can attach images to capsules and upload avatars via presigned URL flow

## Key Technical Findings

### 1. MinIO Presigned URL Generation

**Python SDK Usage:**
```python
from minio import Minio
from minio.commonconfig import COPY

client = Minio(
    endpoint=settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=settings.MINIO_SECURE
)

# Generate presigned PUT URL for upload (valid 10 minutes)
put_url = client.presigned_put_object(
    bucket_name=settings.MINIO_BUCKET,
    object_name=f"capsules/{capsule_id}/{filename}",
    expires=timedelta(minutes=10)
)

# Generate presigned GET URL for download (valid 5 minutes)
get_url = client.presigned_get_object(
    bucket_name=settings.MINIO_BUCKET,
    object_name=object_key,
    expires=timedelta(minutes=5)
)
```

**Key Points:**
- `minio>=7.2.0` is already in pyproject.toml
- SDK is synchronous - need to run in thread pool for async FastAPI
- URL includes signature in query parameters
- Object name (key) determines storage path

### 2. Server-Side File Validation

**Using `stat_object` to verify uploads:**
```python
from minio.error import S3Error

try:
    stat = client.stat_object(bucket, object_key)
    # stat.size - file size in bytes
    # stat.content_type - MIME type
    # stat.etag - MD5 hash
    # stat.last_modified - timestamp
except S3Error as e:
    if e.code == "NoSuchKey":
        # File not uploaded
        pass
```

**Validation Rules (from CONTEXT.md D-02):**
- Max file size: 5MB (5 * 1024 * 1024 bytes)
- Allowed content types: `image/jpeg`, `image/png`
- Use `stat_object` after upload to verify file exists and meets constraints

### 3. Async Integration with FastAPI

**Challenge:** MinIO Python SDK is synchronous (blocking I/O)

**Solution:** Use `asyncio.to_thread()` or FastAPI's `run_in_threadpool`:
```python
from fastapi.concurrency import run_in_threadpool

# In async endpoint
put_url = await run_in_threadpool(
    client.presigned_put_object,
    bucket_name,
    object_name,
    expires=timedelta(minutes=10)
)

stat = await run_in_threadpool(
    client.stat_object,
    bucket_name,
    object_name
)
```

**Alternative:** Create an async wrapper service:
```python
class MinioService:
    def __init__(self, client: Minio):
        self._client = client

    async def presigned_put_url(self, object_name: str, expires: timedelta) -> str:
        return await run_in_threadpool(
            self._client.presigned_put_object,
            settings.MINIO_BUCKET,
            object_name,
            expires
        )
```

### 4. Object Key Naming Convention

**From CONTEXT.md D-14:**
- Capsule images: `capsules/{capsule_id}/{uuid}.{ext}`
- Avatar images: `avatars/{user_id}/{uuid}.{ext}`

**Benefits:**
- Path prefix for access control logic
- UUID prevents filename collisions
- Easy to list/delete all images for a capsule/user

### 5. Cascade Delete Implementation

**Current State (from MediaRef model):**
```python
capsule_id: Mapped[int] = mapped_column(
    Integer, ForeignKey("capsules.id", ondelete="CASCADE"), nullable=False
)
```

**Database cascade already configured** - when capsule is deleted, MediaRef records are automatically removed.

**MinIO file cleanup needed:**
- Listen to SQLAlchemy `after_delete` event on Capsule
- Or implement explicit cleanup in delete endpoint
- Delete all objects with prefix `capsules/{capsule_id}/`

```python
# Delete all images for a capsule from MinIO
objects = client.list_objects(bucket, prefix=f"capsules/{capsule_id}/")
for obj in objects:
    client.remove_object(bucket, obj.object_name)
```

### 6. API Endpoint Design

**Recommended Structure:**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/capsules/{id}/media/presign` | POST | Get presigned PUT URL for capsule image |
| `/capsules/{id}/media/confirm` | POST | Verify upload and create MediaRef |
| `/capsules/{id}/media` | GET | List all media for capsule |
| `/media/{media_id}` | DELETE | Delete a media item |
| `/media/{media_id}/url` | GET | Get presigned GET URL for viewing |
| `/media/reorder` | POST | Batch reorder media (D-20) |
| `/users/me/avatar/presign` | POST | Get presigned URL for avatar |
| `/users/me/avatar/confirm` | POST | Confirm avatar upload |

**Presign Request/Response Schema:**
```python
class PresignRequest(BaseModel):
    filename: str
    content_type: Literal["image/jpeg", "image/png"]

class PresignResponse(BaseModel):
    upload_url: str
    object_key: str
    expires_at: datetime
```

**Confirm Request Schema:**
```python
class ConfirmUploadRequest(BaseModel):
    object_key: str
```

### 7. Rate Limiting (D-26)

**Requirement:** 20 presigned URLs per minute per user

**Implementation Options:**
1. **FastAPI-Limiter** (Redis-based)
2. **Slowapi** (memory-based, simpler)
3. **Custom middleware** with in-memory token bucket

**Recommendation:** Start with Slowapi for simplicity, upgrade to Redis-based if needed.

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/presign")
@limiter.limit("20/minute")
async def get_presign_url(...):
    ...
```

### 8. Orphan Image Cleanup (D-27, D-28)

**Strategy:**
- APScheduler job runs daily
- Find draft capsules created >30 days ago
- Delete MinIO objects and MediaRef records

**Implementation:**
```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

async def cleanup_orphan_images():
    # Find old drafts
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    old_drafts = await db.execute(
        select(Capsule).where(
            Capsule.status == CapsuleStatus.draft,
            Capsule.created_at < cutoff
        )
    )
    for capsule in old_drafts.scalars():
        # Delete MinIO objects
        # Delete capsule (cascades to MediaRef)
        pass
```

## Pitfalls & Recommendations

### Pitfall 1: MinIO SDK Blocking I/O
**Issue:** MinIO SDK is synchronous, will block event loop
**Solution:** Always use `run_in_threadpool()` or `asyncio.to_thread()`

### Pitfall 2: Presigned URL Expiration
**Issue:** Upload might fail if user takes too long
**Solution:** 10-minute expiry gives sufficient time; client should retry with new URL

### Pitfall 3: Content-Type Spoofing
**Issue:** Client could claim JPEG but upload different file
**Solution:** Server validates via `stat_object.content_type` during confirmation

### Pitfall 4: Missing Bucket
**Issue:** First deployment fails if bucket doesn't exist
**Solution:** Add startup check to create bucket if missing:
```python
@app.on_event("startup")
async def ensure_bucket():
    if not client.bucket_exists(settings.MINIO_BUCKET):
        client.make_bucket(settings.MINIO_BUCKET)
```

### Pitfall 5: Large File Upload
**Issue:** 5MB limit enforced at confirmation, but upload already happened
**Solution:** Client validates size before upload; server validates at confirmation as backup

## Validation Architecture

### Nyquist Dimensions for Phase 04

| Dimension | Validation Requirement |
|-----------|----------------------|
| D1: Goal-Backward | Presigned URLs work end-to-end for images |
| D2: Requirements | CAPS-02 (image portion) covered |
| D3: Edge Cases | Missing file, oversized file, wrong type, expired URL |
| D4: Error Handling | MinIO errors, validation failures, rate limiting |
| D5: Integration | Capsule-MediaRef cascade, User.avatar_url update |
| D6: Security | Auth required, ownership verified, path traversal prevented |
| D7: Performance | Async non-blocking, pagination for media list |
| D8: Testability | Mock MinIO for unit tests, real MinIO for integration |

### Test Categories

**Unit Tests (mock MinIO):**
- Presign URL generation logic
- Object key generation
- Validation logic
- Rate limiting logic

**Integration Tests (real MinIO):**
- End-to-end upload flow
- File verification
- Cascade delete
- Avatar update

## RESEARCH COMPLETE
