"""FastAPI application for webhook endpoints."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any

from domain.event import WebhookEvent
from domain.result import ProcessingStatus
from services.processor import WebhookProcessor
from services.handlers import example_handler
from infra.storage import IdempotencyStore

# Global state - in production, this would be dependency injection
_store = IdempotencyStore()
_processor = WebhookProcessor(_store)

app = FastAPI(
    title="Webhook Reliability Patterns",
    description="Reference implementation for webhook reliability patterns",
    version="0.1.0",
)


class WebhookRequest(BaseModel):
    """Request model for webhook delivery."""
    id: str  # External ID from webhook sender
    type: str  # Event type
    data: Dict[str, Any]  # Event payload


@app.post("/webhook")
async def receive_webhook(request: WebhookRequest) -> JSONResponse:
    """
    Receive and process a webhook event.
    
    This endpoint:
    1. Creates a WebhookEvent from the request
    2. Processes it through the WebhookProcessor (which handles idempotency)
    3. Returns appropriate HTTP status based on processing result
    
    The endpoint is safe to call multiple times with the same event.
    """
    try:
        event = WebhookEvent.from_raw(
            external_id=request.id,
            event_type=request.type,
            payload=request.data,
        )
        
        result = _processor.process(event, example_handler)
        
        if result.status == ProcessingStatus.SUCCESS:
            return JSONResponse(
                status_code=200,
                content={"status": "processed", "message": "Webhook processed successfully"},
            )
        elif result.status == ProcessingStatus.DUPLICATE:
            return JSONResponse(
                status_code=200,
                content={"status": "duplicate", "message": "Webhook already processed"},
            )
        else:  # FAILURE
            return JSONResponse(
                status_code=500,
                content={"status": "error", "message": result.error_message},
            )
    
    except Exception as e:
        # In production, you would log this and handle it more gracefully
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}
