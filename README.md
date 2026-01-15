# webhook-reliability-patterns

A reference implementation demonstrating how to safely handle webhook delivery in unreliable environments.

## Purpose

This repository exists to document hard-earned reliability lessons through code. It demonstrates:

- Correct handling of duplicate webhook deliveries
- Idempotent processing of webhook events
- Safe retry behavior when processing fails partially
- Explicit handling of common failure modes

This is **not** a framework, tutorial, or production-ready system. It is a focused reference implementation written by an engineer who has been burned by webhooks in production.

## Core Principles

- **Correctness over features**: Every behavior is intentional and tested
- **Explicit failure handling**: Failure modes are documented and handled explicitly
- **Idempotent processing**: Handlers are safe to run multiple times
- **Clear tradeoffs**: Limitations and non-goals are stated upfront

## Non-Goals

This repository intentionally does **not** implement:

- External webhook SDKs or frameworks
- Message brokers or queues
- Background workers or async processing
- Complex retry frameworks
- Speculative abstractions

## Structure

- `/domain`: Core domain models (WebhookEvent, ProcessingResult, etc.)
- `/services`: Business logic for processing webhooks
- `/infra`: Infrastructure abstractions (persistence, etc.)
- `/api`: Thin HTTP layer using FastAPI

## Failure Modes Addressed

1. **Duplicate delivery**: Same webhook delivered multiple times
2. **Partial failure**: Processing crashes after side effects
3. **Retry safety**: Safe to retry failed webhooks
4. **Idempotency**: Processing same event multiple times produces same result

## Tradeoffs

- Uses in-memory storage for simplicity (not production-ready)
- Synchronous processing only (no background workers)
- Minimal error handling (focuses on correctness patterns, not production error handling)
- No authentication or authorization (focuses on reliability patterns only)

## Documentation

- [FAILURE_MODES.md](FAILURE_MODES.md): Detailed documentation of common webhook failure modes and how this implementation handles them

## Running

```bash
# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run the API server
uvicorn api.app:app --reload
```

## Usage

Send a webhook to the `/webhook` endpoint:

```bash
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "id": "evt_123",
    "type": "payment.completed",
    "data": {"amount": 100, "currency": "USD"}
  }'
```

Sending the same webhook multiple times will return a duplicate status without re-processing.
