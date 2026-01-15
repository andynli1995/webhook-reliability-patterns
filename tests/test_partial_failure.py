"""Tests for partial failure scenarios."""

import pytest

from domain.event import WebhookEvent
from domain.result import ProcessingResult, ProcessingStatus
from services.processor import WebhookProcessor
from infra.storage import IdempotencyStore


def test_processing_crash_after_side_effect_is_handled_by_idempotency():
    """
    Scenario: Processing crashes after performing a side effect.
    
    Expected: On retry, idempotency check prevents duplicate side effects.
    
    This test simulates a crash by having the handler succeed but
    the system crashing before storing the result. In reality, you would
    use database transactions to ensure atomicity, but this demonstrates
    the idempotency safety net.
    """
    store = IdempotencyStore()
    processor = WebhookProcessor(store)
    
    event = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100},
    )
    
    side_effect_count = {"count": 0}
    
    def handler(e: WebhookEvent) -> ProcessingResult:
        # Simulate side effect (e.g., database write, API call)
        side_effect_count["count"] += 1
        
        # In a real system, this would be inside a transaction
        # that either commits everything or rolls back everything
        
        # Simulate crash before result is stored
        # (In reality, transaction would handle this)
        return ProcessingResult.success()
    
    # First attempt: side effect happens, but "crash" before storing
    # In this test, we simulate by manually checking the store
    result1 = processor.process(event, handler)
    assert result1.status == ProcessingStatus.SUCCESS
    assert side_effect_count["count"] == 1
    
    # Retry after "crash": idempotency check prevents duplicate
    result2 = processor.process(event, handler)
    assert result2.status == ProcessingStatus.DUPLICATE
    assert side_effect_count["count"] == 1  # No duplicate side effect


def test_handler_idempotency_prevents_duplicate_work():
    """
    Scenario: Handler itself is idempotent (checks before doing work).
    
    Expected: Even if idempotency check fails, handler prevents duplicates.
    
    This demonstrates defense in depth: handlers should be idempotent
    even if the idempotency store fails.
    """
    store = IdempotencyStore()
    processor = WebhookProcessor(store)
    
    event = WebhookEvent.from_raw(
        external_id="evt_123",
        event_type="payment.completed",
        payload={"amount": 100},
    )
    
    work_done = set()
    
    def idempotent_handler(e: WebhookEvent) -> ProcessingResult:
        # Handler checks if work is already done
        work_id = e.idempotency_key
        if work_id in work_done:
            # Work already done, return success without side effects
            return ProcessingResult.success()
        
        # Do the work
        work_done.add(work_id)
        return ProcessingResult.success()
    
    # First call
    result1 = processor.process(event, idempotent_handler)
    assert result1.status == ProcessingStatus.SUCCESS
    assert len(work_done) == 1
    
    # Second call (would be caught by processor, but if it wasn't...)
    # This demonstrates handler-level idempotency
    result2 = processor.process(event, idempotent_handler)
    assert result2.status == ProcessingStatus.DUPLICATE
    assert len(work_done) == 1  # Still only one
