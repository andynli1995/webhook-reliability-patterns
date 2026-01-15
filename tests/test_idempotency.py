"""Tests for duplicate webhook delivery scenarios."""

import pytest

from domain.event import WebhookEvent
from domain.result import ProcessingResult, ProcessingStatus
from services.processor import WebhookProcessor
from infra.storage import IdempotencyStore


def test_duplicate_webhook_delivery_returns_same_result():
    """
    Scenario: Same webhook is delivered multiple times.
    
    Expected: Second delivery returns duplicate status without
    re-executing the handler.
    """
    store = IdempotencyStore()
    processor = WebhookProcessor(store)
    
    event = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100, "currency": "USD"},
    )
    
    call_count = {"count": 0}
    
    def handler(e: WebhookEvent) -> ProcessingResult:
        call_count["count"] += 1
        return ProcessingResult.success()
    
    # First delivery
    result1 = processor.process(event, handler)
    assert result1.status == ProcessingStatus.SUCCESS
    assert call_count["count"] == 1
    
    # Second delivery (duplicate)
    result2 = processor.process(event, handler)
    assert result2.status == ProcessingStatus.DUPLICATE
    assert call_count["count"] == 1  # Handler not called again


def test_different_payloads_with_same_external_id_are_processed_separately():
    """
    Scenario: Same external_id but different payload content.
    
    Expected: Different idempotency keys, so both are processed.
    """
    store = IdempotencyStore()
    processor = WebhookProcessor(store)
    
    event1 = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100},
    )
    
    event2 = WebhookEvent.from_raw(
        external_id="evt_123",  # Same external_id
        event_type="payment.completed",
        payload={"amount": 200},  # Different payload
    )
    
    call_count = {"count": 0}
    
    def handler(e: WebhookEvent) -> ProcessingResult:
        call_count["count"] += 1
        return ProcessingResult.success()
    
    result1 = processor.process(event1, handler)
    assert result1.status == ProcessingStatus.SUCCESS
    
    result2 = processor.process(event2, handler)
    assert result2.status == ProcessingStatus.SUCCESS
    assert call_count["count"] == 2  # Both processed


def test_failed_webhook_still_stored_to_prevent_retry_loops():
    """
    Scenario: Webhook processing fails.
    
    Expected: Failure result is stored to prevent infinite retry loops
    for events that are fundamentally unprocessable.
    """
    store = IdempotencyStore()
    processor = WebhookProcessor(store)
    
    event = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="unknown.event",
        payload={},
    )
    
    def handler(e: WebhookEvent) -> ProcessingResult:
        return ProcessingResult.failure("Unknown event type")
    
    # First attempt fails
    result1 = processor.process(event, handler)
    assert result1.status == ProcessingStatus.FAILURE
    
    # Second attempt (duplicate) returns duplicate, not failure
    # This prevents infinite retry loops
    result2 = processor.process(event, handler)
    assert result2.status == ProcessingStatus.DUPLICATE


def test_identical_events_have_same_idempotency_key():
    """
    Scenario: Two events with same external_id and payload.
    
    Expected: Same idempotency key, so second is treated as duplicate.
    """
    event1 = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100},
    )
    
    event2 = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100},
    )
    
    assert event1.idempotency_key == event2.idempotency_key
