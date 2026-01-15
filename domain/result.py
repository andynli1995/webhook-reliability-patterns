"""Processing result domain model."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ProcessingStatus(Enum):
    """
    Explicit status of webhook processing.
    
    SUCCESS: Processing completed successfully
    FAILURE: Processing failed and should be retried
    DUPLICATE: Event was already processed (idempotency check)
    """
    SUCCESS = "success"
    FAILURE = "failure"
    DUPLICATE = "duplicate"


@dataclass(frozen=True)
class ProcessingResult:
    """
    Result of processing a webhook event.
    
    Status is explicit to make failure modes clear.
    Error message is optional and only present on failure.
    """
    
    status: ProcessingStatus
    error_message: Optional[str] = None
    
    @classmethod
    def success(cls) -> "ProcessingResult":
        """Create a successful processing result."""
        return cls(status=ProcessingStatus.SUCCESS)
    
    @classmethod
    def failure(cls, error_message: str) -> "ProcessingResult":
        """Create a failed processing result."""
        return cls(status=ProcessingStatus.FAILURE, error_message=error_message)
    
    @classmethod
    def duplicate(cls) -> "ProcessingResult":
        """Create a duplicate processing result."""
        return cls(status=ProcessingStatus.DUPLICATE)
