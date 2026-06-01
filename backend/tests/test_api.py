"""Integration tests for the defense API endpoints."""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from backend.main import app


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_endpoint(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_readiness_probe(client):
    resp = await client.get("/ready")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_analyze_requires_auth(client):
    resp = await client.post("/api/v1/defense/analyze", json={"prompt": "test"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_openapi_schema(client):
    resp = await client.get("/api/openapi.json")
    assert resp.status_code == 200
    schema = resp.json()
    assert schema["info"]["title"] == "PersonaShield-X API"
