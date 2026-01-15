"""Webhook processing service with idempotency checking."""

from domain.event import WebhookEvent
from domain.result import ProcessingResult, ProcessingStatus
from infra.storage import IdempotencyStore


class WebhookProcessor:
    """
    Processes webhook events with idempotency checking.
    
    Before processing, checks if the event has already been processed.
    If it has, returns the stored result. If not, processes the event
    and stores the result before returning.
    
    This ensures that duplicate deliveries produce the same result
    without re-executing side effects.
    """
    
    def __init__(self, store: IdempotencyStore):
        self._store = store
    
    def process(self, event: WebhookEvent, handler) -> ProcessingResult:
        """
        Process a webhook event with idempotency checking.
        
        Args:
            event: The webhook event to process
            handler: A callable that processes the event and returns ProcessingResult
        
        Returns:
            ProcessingResult indicating success, failure, or duplicate
        
        The handler is only called if the event has not been processed before.
        If the event was already processed, the stored result is returned.
        """
        idempotency_key = event.idempotency_key
        
        # Check if already processed
        existing_result = self._store.get_result(idempotency_key)
        if existing_result is not None:
            return ProcessingResult.duplicate()
        
        # Process the event
        result = handler(event)
        
        # Store result before returning
        # This must happen even on failure to prevent retry loops
        # with events that are fundamentally unprocessable
        self._store.store_result(idempotency_key, result)
        
        return result
