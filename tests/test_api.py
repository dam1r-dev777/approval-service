import pytest
from httpx import AsyncClient


WORKSPACE_A = "workspace_a"
WORKSPACE_B = "workspace_b"
BASE = f"/api/v1/workspaces/{WORKSPACE_A}/approval-requests"

SAMPLE_BODY = {
    "source_type": "publication",
    "source_id": "src-001",
    "title": "Test Approval",
    "reviewer_user_ids": ["user-1"],
}


@pytest.mark.asyncio
async def test_create_and_get(client: AsyncClient):
    resp = await client.post(f"{BASE}/", json=SAMPLE_BODY)
    assert resp.status_code == 201
    created = resp.json()
    request_id = created["id"]

    resp = await client.get(f"{BASE}/{request_id}")
    assert resp.status_code == 200
    got = resp.json()
    assert got["id"] == request_id
    assert got["title"] == SAMPLE_BODY["title"]
    assert got["workspace_id"] == WORKSPACE_A
    assert got["status"] == "pending"


@pytest.mark.asyncio
async def test_workspace_isolation(client: AsyncClient):
    resp = await client.post(f"{BASE}/", json=SAMPLE_BODY)
    assert resp.status_code == 201
    request_id = resp.json()["id"]

    resp = await client.get(
        f"/api/v1/workspaces/{WORKSPACE_B}/approval-requests/{request_id}"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_double_approve_conflict(client: AsyncClient):
    resp = await client.post(f"{BASE}/", json=SAMPLE_BODY)
    assert resp.status_code == 201
    request_id = resp.json()["id"]

    resp = await client.post(f"{BASE}/{request_id}/approve", json={})
    assert resp.status_code == 200

    resp = await client.post(f"{BASE}/{request_id}/approve", json={})
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_reject_without_reason(client: AsyncClient):
    resp = await client.post(f"{BASE}/", json=SAMPLE_BODY)
    assert resp.status_code == 201
    request_id = resp.json()["id"]

    # RejectBody requires `reason: str` — omitting it triggers Pydantic 422
    resp = await client.post(f"{BASE}/{request_id}/reject", json={})
    assert resp.status_code in (400, 422)
