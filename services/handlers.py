"""Example webhook handlers demonstrating retry-safe patterns."""

from domain.event import WebhookEvent
from domain.result import ProcessingResult


def example_handler(event: WebhookEvent) -> ProcessingResult:
    """
    Example handler that demonstrates retry-safe processing.
    
    This handler is idempotent: calling it multiple times with the same
    event produces the same result without duplicate side effects.
    
    In a real system, this would:
    1. Check if the work has already been done (idempotency check)
    2. Perform side effects only if needed
    3. Return explicit success/failure status
    
    This example simulates processing by checking the event type.
    """
    # In a real handler, you would:
    # 1. Check if the work is already done (e.g., database record exists)
    # 2. Only perform side effects if the work hasn't been done
    # 3. Handle errors explicitly
    
    if event.event_type == "payment.completed":
        # Simulate processing a payment
        # In reality, this would check if payment was already processed
        # before creating records or sending notifications
        return ProcessingResult.success()
    
    elif event.event_type == "payment.failed":
        # Simulate handling a failed payment
        return ProcessingResult.success()
    
    else:
        # Unknown event type - this is a failure that should be retried
        # if it's a transient issue, or not retried if it's permanent
        return ProcessingResult.failure(f"Unknown event type: {event.event_type}")


def failing_handler(event: WebhookEvent) -> ProcessingResult:
    """
    Example handler that always fails.
    
    Used for testing retry behavior and failure handling.
    """
    return ProcessingResult.failure("Handler intentionally fails for testing")
