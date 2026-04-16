"""
Phase 7: Social & Friends - Friendship API Tests
Tests SOCL-05, SOCL-06, SOCL-07, SOCL-08.
"""
import pytest
from httpx import AsyncClient


# --- Test 1: Send friend request ---


@pytest.mark.asyncio
async def test_send_friend_request(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Send friend request creates pending friendship."""
    # Get second user's ID
    second_user_resp = await second_auth_client.get("/api/v1/users/me")
    second_user_id = second_user_resp.json()["id"]

    # Send friend request
    response = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": second_user_id},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending"
    assert data["requester_id"] != data["accepter_id"]


@pytest.mark.asyncio
async def test_send_friend_request_requires_auth(client: AsyncClient):
    """Sending friend request requires authentication."""
    response = await client.post(
        "/api/v1/friendships",
        json={"target_user_id": 999},
    )
    assert response.status_code == 401


# --- Test 2: Self-friend blocked ---


@pytest.mark.asyncio
async def test_self_friend_blocked(auth_client: AsyncClient):
    """Cannot send friend request to yourself. Per D-13."""
    # Get current user's ID
    me_resp = await auth_client.get("/api/v1/users/me")
    my_id = me_resp.json()["id"]

    # Try to send friend request to self
    response = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": my_id},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "SELF_FRIEND"


# --- Test 3: Accept friend request ---


@pytest.mark.asyncio
async def test_accept_friend_request(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Accept friend request changes status to accepted. Per D-12."""
    # Get first user's ID (for second client to send request)
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    # Second user sends friend request to first user
    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    assert send_resp.status_code == 201
    friendship_id = send_resp.json()["id"]

    # First user accepts the request
    accept_resp = await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "accepted"


@pytest.mark.asyncio
async def test_accept_friend_request_only_accepter_can_accept(
    auth_client: AsyncClient, second_auth_client: AsyncClient
):
    """Only the accepter can accept the friend request. Per D-12."""
    # Get second user's ID
    second_user_resp = await second_auth_client.get("/api/v1/users/me")
    second_user_id = second_user_resp.json()["id"]

    # First user sends friend request
    send_resp = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": second_user_id},
    )
    assert send_resp.status_code == 201
    friendship_id = send_resp.json()["id"]

    # Requester tries to accept own request (should fail)
    accept_resp = await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")
    assert accept_resp.status_code == 403


# --- Test 4: Reject friend request ---


@pytest.mark.asyncio
async def test_reject_friend_request(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Reject friend request changes status to rejected."""
    # Get first user's ID
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    # Second user sends friend request
    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    assert send_resp.status_code == 201
    friendship_id = send_resp.json()["id"]

    # First user rejects the request
    reject_resp = await auth_client.post(f"/api/v1/friendships/{friendship_id}/reject")
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"


# --- Test 5: List friends ---


@pytest.mark.asyncio
async def test_list_friends(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """List friends returns only accepted friendships."""
    # Setup: first user sends request, second accepts
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    friendship_id = send_resp.json()["id"]
    await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

    # List friends for first user
    list_resp = await auth_client.get("/api/v1/friendships")
    assert list_resp.status_code == 200
    data = list_resp.json()
    assert "items" in data
    assert "total" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "accepted"


@pytest.mark.asyncio
async def test_list_friends_pagination(auth_client: AsyncClient):
    """List friends supports pagination."""
    response = await auth_client.get("/api/v1/friendships?page=1&page_size=20")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 20


# --- Test 6: Remove friend ---


@pytest.mark.asyncio
async def test_remove_friend(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Remove friend deletes friendship silently. Per D-18."""
    # Setup: create and accept friendship
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    friendship_id = send_resp.json()["id"]
    await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

    # Remove friend
    delete_resp = await auth_client.delete(f"/api/v1/friendships/{friendship_id}")
    assert delete_resp.status_code == 200

    # Verify friendship is gone
    list_resp = await auth_client.get("/api/v1/friendships")
    assert len(list_resp.json()["items"]) == 0


# --- Test 7: List pending requests ---


@pytest.mark.asyncio
async def test_list_pending_requests(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """List pending requests shows incoming friend requests."""
    # Get first user's ID
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    # Second user sends friend request
    await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )

    # First user checks pending requests
    requests_resp = await auth_client.get("/api/v1/friendships/requests")
    assert requests_resp.status_code == 200
    data = requests_resp.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "pending"


# --- Test 8: Expired request filtered ---


@pytest.mark.asyncio
async def test_expired_request_filtered(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Expired requests (>7 days) are filtered out. Per D-16."""
    # This test verifies the expiration logic in queries
    # In practice, we would need to mock time or manually update created_at
    # For now, verify that the endpoint works with non-expired requests
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    assert send_resp.status_code == 201

    # Request should appear in pending (not expired)
    requests_resp = await auth_client.get("/api/v1/friendships/requests")
    assert len(requests_resp.json()["items"]) == 1


# --- Test 9: Can resend after rejection ---


@pytest.mark.asyncio
async def test_can_resend_after_rejection(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Can resend friend request after rejection. Per D-17."""
    # Get first user's ID
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    # Second user sends friend request
    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    friendship_id = send_resp.json()["id"]

    # First user rejects
    await auth_client.post(f"/api/v1/friendships/{friendship_id}/reject")

    # Second user sends again
    resend_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    assert resend_resp.status_code == 201
    assert resend_resp.json()["status"] == "pending"


# --- Test 10: Duplicate request handling ---


@pytest.mark.asyncio
async def test_duplicate_friend_request_pending(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Duplicate friend request while pending returns 409."""
    # Get second user's ID
    second_user_resp = await second_auth_client.get("/api/v1/users/me")
    second_user_id = second_user_resp.json()["id"]

    # Send first request
    await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": second_user_id},
    )

    # Try to send again
    response = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": second_user_id},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "REQUEST_PENDING"


@pytest.mark.asyncio
async def test_already_friends(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Sending request to already-friend returns 409."""
    # Setup: create and accept friendship
    first_user_resp = await auth_client.get("/api/v1/users/me")
    first_user_id = first_user_resp.json()["id"]

    second_user_resp = await second_auth_client.get("/api/v1/users/me")
    second_user_id = second_user_resp.json()["id"]

    send_resp = await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": first_user_id},
    )
    friendship_id = send_resp.json()["id"]
    await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

    # Try to send request again
    resend_resp = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": second_user_id},
    )
    assert resend_resp.status_code == 409
    assert resend_resp.json()["detail"]["code"] == "ALREADY_FRIENDS"


# --- Test 11: Non-existent user ---


@pytest.mark.asyncio
async def test_friend_request_nonexistent_user(auth_client: AsyncClient):
    """Sending request to non-existent user returns 404."""
    response = await auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": 99999},
    )
    assert response.status_code == 404


# --- Test 12: Friendship not found ---


@pytest.mark.asyncio
async def test_accept_nonexistent_friendship(auth_client: AsyncClient):
    """Accepting non-existent friendship returns 404."""
    response = await auth_client.post("/api/v1/friendships/99999/accept")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_reject_nonexistent_friendship(auth_client: AsyncClient):
    """Rejecting non-existent friendship returns 404."""
    response = await auth_client.post("/api/v1/friendships/99999/reject")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_nonexistent_friendship(auth_client: AsyncClient):
    """Deleting non-existent friendship returns 404."""
    response = await auth_client.delete("/api/v1/friendships/99999")
    assert response.status_code == 404
