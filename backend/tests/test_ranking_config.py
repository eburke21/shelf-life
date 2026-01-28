"""Tests for ranking config API endpoints."""

import pytest

AUTH = {"Authorization": "Bearer dev-token"}


async def test_get_default_config(client):
    resp = await client.get("/api/v1/ranking/config", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["mood_match_weight"] == pytest.approx(0.30)
    assert data["recency_weight"] == pytest.approx(0.25)
    assert data["user_priority_weight"] == pytest.approx(0.20)
    assert data["tag_similarity_weight"] == pytest.approx(0.15)
    assert data["diversity_penalty_weight"] == pytest.approx(0.10)
    assert data["half_life_days"] == pytest.approx(14.0)


async def test_update_config_normalizes_weights(client):
    resp = await client.put(
        "/api/v1/ranking/config",
        headers=AUTH,
        json={"mood_match_weight": 0.5, "recency_weight": 0.3},
    )
    assert resp.status_code == 200
    data = resp.json()
    additive = (
        data["mood_match_weight"]
        + data["recency_weight"]
        + data["user_priority_weight"]
        + data["tag_similarity_weight"]
    )
    assert additive == pytest.approx(1.0, abs=0.01)


async def test_update_half_life(client):
    resp = await client.put(
        "/api/v1/ranking/config",
        headers=AUTH,
        json={"half_life_days": 21.0},
    )
    assert resp.status_code == 200
    assert resp.json()["half_life_days"] == pytest.approx(21.0)


async def test_update_persists(client):
    """Updated values are returned on subsequent GET."""
    await client.put(
        "/api/v1/ranking/config",
        headers=AUTH,
        json={"half_life_days": 30.0, "diversity_penalty_weight": 0.05},
    )
    resp = await client.get("/api/v1/ranking/config", headers=AUTH)
    data = resp.json()
    assert data["half_life_days"] == pytest.approx(30.0)
    assert data["diversity_penalty_weight"] == pytest.approx(0.05)


async def test_config_requires_auth(client):
    resp = await client.get("/api/v1/ranking/config")
    assert resp.status_code == 401

    resp = await client.put(
        "/api/v1/ranking/config", json={"half_life_days": 21.0}
    )
    assert resp.status_code == 401
