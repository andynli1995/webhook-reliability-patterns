"""Simple in-memory storage for idempotency tracking."""

from typing import Dict, Optional
from threading import Lock

from domain.result import ProcessingResult


class IdempotencyStore:
    """
    Thread-safe in-memory store for tracking processed webhook events.
    
    This is intentionally simple and not production-ready. In production,
    you would use a database with proper transaction handling and TTLs.
    """
    
    def __init__(self):
        self._store: Dict[str, ProcessingResult] = {}
        self._lock = Lock()
    
    def get_result(self, idempotency_key: str) -> Optional[ProcessingResult]:
        """
        Retrieve the processing result for a given idempotency key.
        
        Returns None if the event has not been processed yet.
        """
        with self._lock:
            return self._store.get(idempotency_key)
    
    def store_result(self, idempotency_key: str, result: ProcessingResult) -> None:
        """
        Store the processing result for an idempotency key.
        
        This is idempotent: storing the same result multiple times is safe.
        """
        with self._lock:
            self._store[idempotency_key] = result
    
    def clear(self) -> None:
        """Clear all stored results. Used for testing."""
        with self._lock:
            self._store.clear()
