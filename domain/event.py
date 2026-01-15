"""Webhook event domain model."""

from dataclasses import dataclass
from typing import Any, Dict
import hashlib
import json


@dataclass(frozen=True)
class WebhookEvent:
    """
    Represents a webhook event from an external system.
    
    The external_id is provided by the webhook sender and should be
    used for idempotency checking. The payload_hash is computed from
    the raw payload to detect payload changes even if external_id
    is reused.
    """
    
    external_id: str
    event_type: str
    payload: Dict[str, Any]
    payload_hash: str
    
    @classmethod
    def from_raw(cls, external_id: str, event_type: str, payload: Dict[str, Any]) -> "WebhookEvent":
        """
        Create a WebhookEvent from raw webhook data.
        
        Computes payload hash to enable detection of payload changes
        even if external_id is reused by the sender.
        """
        payload_json = json.dumps(payload, sort_keys=True)
        payload_hash = hashlib.sha256(payload_json.encode()).hexdigest()
        
        return cls(
            external_id=external_id,
            event_type=event_type,
            payload=payload,
            payload_hash=payload_hash,
        )
    
    @property
    def idempotency_key(self) -> str:
        """
        Generate a unique key for idempotency checking.
        
        Combines external_id and payload_hash to handle cases where:
        - Same external_id is reused with different payloads
        - Different external_ids have identical payloads
        """
        return f"{self.external_id}:{self.payload_hash}"
