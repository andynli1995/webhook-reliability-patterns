# Webhook Failure Modes

This document describes common webhook failure modes and how this reference implementation handles them.

## 1. Duplicate Delivery

**Problem**: The same webhook event is delivered multiple times by the sender.

**Why it happens**:
- Network retries after timeouts
- Sender's retry logic after receiving error responses
- Race conditions in sender's delivery system
- Manual retries by operators

**How we handle it**:
- Generate idempotency keys from `external_id` and `payload_hash`
- Store processing results keyed by idempotency key
- Return duplicate status without re-executing handler on subsequent deliveries

**Tradeoff**: We store results even for failures to prevent infinite retry loops. This means a permanently unprocessable event will always return duplicate status on retry, not failure. In production, you might want to distinguish between transient and permanent failures.

## 2. Partial Failure / Crash After Side Effect

**Problem**: Processing crashes or fails after performing a side effect (e.g., database write, API call).

**Why it happens**:
- Application crashes mid-processing
- Network failures after side effect
- Database connection loss after write
- Timeout after partial work

**How we handle it**:
- Store processing result atomically (in production, use database transactions)
- Handlers should be idempotent: check if work is already done before doing it
- Defense in depth: both processor-level and handler-level idempotency

**Tradeoff**: This implementation uses in-memory storage, so crashes lose idempotency state. In production, use persistent storage with transactions. Handlers must still be idempotent as a safety net.

## 3. Payload Changes with Same External ID

**Problem**: Sender reuses `external_id` but changes payload content.

**Why it happens**:
- Sender's system reuses IDs across retries
- Payload corrections or updates
- Bug in sender's system

**How we handle it**:
- Include `payload_hash` in idempotency key
- Same external_id with different payload = different idempotency key
- Both events are processed separately

**Tradeoff**: This means we might process what the sender considers a "retry" as a new event. This is safer than missing legitimate updates, but could lead to duplicate processing if the sender's intent was a retry.

## 4. Retry Loops

**Problem**: Failed webhooks are retried indefinitely, causing load and noise.

**Why it happens**:
- Sender retries on any non-2xx response
- Transient failures that become permanent
- No distinction between retryable and non-retryable failures

**How we handle it**:
- Store failure results to prevent reprocessing
- Return duplicate status on retry of failed events
- Explicit failure status in ProcessingResult

**Tradeoff**: We prevent retry loops but also prevent legitimate retries of transient failures. In production, you might want TTLs on failure results or distinguish failure types.

## 5. Concurrent Processing

**Problem**: Same webhook delivered concurrently from multiple sources or retries.

**Why it happens**:
- Race conditions in sender's system
- Multiple retry mechanisms firing simultaneously
- Load balancer routing same request to multiple instances

**How we handle it**:
- Thread-safe idempotency store with locks
- Check-then-store pattern (with race condition window)

**Tradeoff**: There's a race condition window between checking and storing. In production, use database-level unique constraints or distributed locks. The handler-level idempotency provides additional safety.

## 6. Lost Idempotency State

**Problem**: Idempotency store loses state (crash, restart, memory loss).

**Why it happens**:
- Application restart
- Memory-based storage (this implementation)
- Database failures
- Cache eviction

**How we handle it**:
- Handlers should be idempotent even without idempotency store
- Check if work is already done before doing it
- Defense in depth

**Tradeoff**: This implementation uses in-memory storage for simplicity. In production, use persistent storage. Handlers must be idempotent regardless.

## Production Considerations

This reference implementation focuses on correctness patterns, not production readiness. For production use:

1. **Persistent Storage**: Use a database with transactions for idempotency tracking
2. **TTLs**: Add time-to-live for idempotency records to prevent unbounded growth
3. **Monitoring**: Track duplicate rates, failure rates, and processing times
4. **Alerting**: Alert on high duplicate rates (might indicate sender issues)
5. **Distributed Systems**: Use distributed locks or database constraints for concurrent processing
6. **Failure Classification**: Distinguish transient vs permanent failures for retry decisions
7. **Dead Letter Queue**: Store permanently unprocessable events for manual review
