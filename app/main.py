from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
import os
from datetime import datetime
import hmac, hashlib, time

from app.config import WEBHOOK_SECRET
from app.storage import get_conn, init_db
from app.metrics import *
from app.logging_utils import log_request

app = FastAPI()


# ------------------------
# Pydantic Model
# ------------------------
class WebhookMessage(BaseModel):
    message_id: str = Field(..., example="m1")
    from_msisdn: str = Field(..., alias="from", example="+919876543210")
    to: str = Field(..., example="+14155550100")
    ts: datetime = Field(..., example="2025-01-15T10:00:00Z")
    text: str = Field(..., example="Hello")

    class Config:
        populate_by_name = True


# ------------------------
# Startup event
# ------------------------
@app.on_event("startup")
def startup():
    if not WEBHOOK_SECRET:
        raise RuntimeError("WEBHOOK_SECRET not set")
    init_db()


# ------------------------
# Utility function
# ------------------------
def verify_signature(secret, body, signature):
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


# ------------------------
# Webhook endpoint
# ------------------------
@app.post("/webhook")
async def webhook(msg: WebhookMessage, request: Request):
    secret = os.getenv("WEBHOOK_SECRET")
    start = time.time()
    raw = await request.body()
    sig = request.headers.get("X-Signature")

    # if not sig or not verify_signature(WEBHOOK_SECRET, raw, sig):
    #     webhook_requests_total.labels("invalid_signature").inc()
    #     http_requests_total.labels("/webhook", "401").inc()
    #     raise HTTPException(status_code=401, detail="invalid signature")

    try:
        payload = WebhookMessage.parse_raw(raw)
    except Exception:
        webhook_requests_total.labels("validation_error").inc()
        raise HTTPException(status_code=422, detail="validation error")

    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO messages VALUES (?,?,?,?,?,?)",
            (
                payload.message_id,
                payload.from_msisdn,
                payload.to,
                payload.ts.isoformat().replace("+00:00", "Z"),
                payload.text,
                datetime.utcnow().isoformat() + "Z"
            )
        )
        conn.commit()
        webhook_requests_total.labels("created").inc()
        dup = False
    except Exception:
        webhook_requests_total.labels("duplicate").inc()
        dup = True
    finally:
        conn.close()

    latency = int((time.time() - start) * 1000)
    request_latency.observe(latency)

    log_request(
        level="INFO",
        method="POST",
        path="/webhook",
        status=200,
        latency_ms=latency,
        message_id=payload.message_id,
        dup=dup,
        result="duplicate" if dup else "created"
    )

    http_requests_total.labels("/webhook", "200").inc()
    return {"status": "ok"}


# ------------------------
# Messages endpoint
# ------------------------
@app.get("/messages")
def messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_msisdn: str | None = Query(None, alias="from"),
    since: str | None = None,
    q: str | None = None
):
    conn = get_conn()
    base = "FROM messages WHERE 1=1"
    params = []

    if from_msisdn:
        base += " AND from_msisdn=?"
        params.append(from_msisdn)
    if since:
        base += " AND ts>=?"
        params.append(since)
    if q:
        base += " AND lower(text) LIKE ?"
        params.append(f"%{q.lower()}%")

    total = conn.execute(f"SELECT COUNT(*) {base}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * {base} ORDER BY ts ASC, message_id ASC LIMIT ? OFFSET ?",
        params + [limit, offset]
    ).fetchall()

    conn.close()

    return {
        "data": [dict(r) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset
    }


# ------------------------
# Stats endpoint
# ------------------------
@app.get("/stats")
def stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    senders = conn.execute(
        "SELECT from_msisdn as from_, COUNT(*) c FROM messages GROUP BY from_msisdn ORDER BY c DESC LIMIT 10"
    ).fetchall()
    first = conn.execute("SELECT MIN(ts) FROM messages").fetchone()[0]
    last = conn.execute("SELECT MAX(ts) FROM messages").fetchone()[0]
    conn.close()

    return {
        "total_messages": total,
        "senders_count": len(senders),
        "messages_per_sender": [{"from": r["from_"], "count": r["c"]} for r in senders],
        "first_message_ts": first,
        "last_message_ts": last
    }


# ------------------------
# Health endpoints
# ------------------------
@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    if not WEBHOOK_SECRET:
        raise HTTPException(status_code=503)
    return {"status": "ok"}


# ------------------------
# Metrics endpoint
# ------------------------
@app.get("/metrics")
def metrics():
    return PlainTextResponse(metrics_response())
