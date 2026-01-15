"""Tests for webhook API endpoints."""

import pytest
from fastapi.testclient import TestClient

from api.app import app, _store, _processor
from infra.storage import IdempotencyStore
from services.processor import WebhookProcessor
from services.handlers import example_handler


@pytest.fixture(autouse=True)
def reset_store():
    """Reset the idempotency store before each test."""
    _store.clear()


@pytest.fixture
def client(reset_store):
    """Create a test client for the API."""
    return TestClient(app)


def test_webhook_endpoint_processes_event(client):
    """Test that webhook endpoint processes events correctly."""
    response = client.post(
        "/webhook",
        json={
            "id": "evt_123",
            "type": "payment.completed",
            "data": {"amount": 100, "currency": "USD"},
        },
    )
    
    assert response.status_code == 200
    assert response.json()["status"] == "processed"


def test_webhook_endpoint_handles_duplicates(client):
    """Test that duplicate webhooks return appropriate response."""
    payload = {
        "id": "evt_123",
        "type": "payment.completed",
        "data": {"amount": 100},
    }
    
    # First delivery
    response1 = client.post("/webhook", json=payload)
    assert response1.status_code == 200
    assert response1.json()["status"] == "processed"
    
    # Second delivery (duplicate)
    response2 = client.post("/webhook", json=payload)
    assert response2.status_code == 200
    assert response2.json()["status"] == "duplicate"


def test_webhook_endpoint_handles_failures(client):
    """Test that webhook endpoint returns error for failed processing."""
    response = client.post(
        "/webhook",
        json={
            "id": "evt_123",
            "type": "unknown.event",
            "data": {},
        },
    )
    
    assert response.status_code == 500
    assert response.json()["status"] == "error"


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
