Perfect, here’s the **corrected README.md in pure Markdown** with **Makefile completely removed** and **only Docker Compose used**, exactly matching your constraint.

You can **copy-paste this as `README.md`**.

---

`markdown
# Lyftr Backend

A production-ready FastAPI webhook service for ingesting SMS messages with secure HMAC verification, SQLite persistence, and built-in observability.

---

## Overview

Lyftr Backend is a lightweight, self-contained backend service designed to receive SMS webhooks, validate their authenticity, store messages reliably using SQLite, and expose operational statistics and metrics.  
The service strictly follows environment-based configuration and does not depend on any external services.

---

## How to Run

### Prerequisites

- Docker
- Docker Compose

---

### Run Using Docker Compose

# Clone the repository
git clone <repository-url>
cd lyftr_backend

# Set required environment variable
export WEBHOOK_SECRET=your_secret_key_here

# Start the service
docker compose up --build


The service will be available at:

* API Base URL: `http://localhost:8000`
* Metrics Endpoint: `http://localhost:8000/metrics`

# To stop the service:
docker compose down


---

## Environment Configuration

All configuration is provided using environment variables.


WEBHOOK_SECRET=your_secret_key
LOG_LEVEL=INFO
PORT=8000


| Variable       | Required | Description                                            |
| -------------- | -------- | ------------------------------------------------------ |
| WEBHOOK_SECRET | Yes      | Secret key used for HMAC-SHA256 signature verification |
| LOG_LEVEL      | No       | Logging verbosity                                      |
| PORT           | No       | Application port                                       |

---

## API Endpoints

### POST /webhook

Receives and processes incoming SMS messages with HMAC-SHA256 verification.

#### Example Request


curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Signature: <signature>" \
  -d '{
    "message_id": "msg_001",
    "from": "+919876543210",
    "to": "+14155550100",
    "ts": "2025-01-15T10:30:00Z",
    "text": "Test message"
  }'


#### Response

json
{
  "status": "success",
  "message_id": "msg_001",
  "timestamp": "2025-01-15T10:30:00.123Z"
}


#### Status Codes

| Code | Meaning                 |
| ---- | ----------------------- |
| 200  | Message accepted        |
| 400  | Invalid request payload |
| 401  | Invalid HMAC signature  |
| 500  | Internal server error   |

---

### GET /messages

Returns paginated SMS messages stored in SQLite.

#### Query Parameters

| Parameter | Description                         |
| --------- | ----------------------------------- |
| limit     | Maximum number of records to return |
| offset    | Number of records to skip           |

#### Example


curl "http://localhost:8000/messages?limit=10&offset=0"


---

### GET /stats

Returns aggregated message statistics.

#### Example Response

json
{
  "total_messages": 120,
  "unique_senders": 18,
  "unique_recipients": 5
}


---

### GET /metrics

Prometheus-compatible metrics endpoint.


curl http://localhost:8000/metrics


---

## Design Decisions

### HMAC Verification

* Implemented using HMAC with SHA-256
* The raw request body is signed using `WEBHOOK_SECRET`
* Signature is passed via the `X-Webhook-Signature` HTTP header
* Constant-time comparison is used to prevent timing attacks

This guarantees message authenticity and payload integrity.

---

### Pagination Contract

Pagination uses a simple limit-offset model:

* `limit`: number of messages returned
* `offset`: number of messages skipped

This approach was chosen for:

* Simplicity
* Compatibility with SQLite
* Predictable query behavior

---

### Stats and Metrics

#### `/stats`

* Provides business-level aggregates using SQL queries
* Includes total message count and unique senders/recipients

#### `/metrics`

* Exposes operational metrics via `prometheus_client`
* Includes request counts, signature failures, and latency histograms

This cleanly separates business statistics from system observability.

---

## Storage

* SQLite database stored locally inside the container
* Automatically initialized at application startup
* No external databases or caches used

---

## Logging

* Structured JSON logging
* Includes request metadata and processing duration
* Controlled via `LOG_LEVEL` environment variable

---

## Constraints Followed

* No external services (Redis, Postgres, etc.)
* SQLite-only persistence
* Configuration via environment variables only
* Docker and Python only

---

## Setup Used

Development tools and environment:

* VSCode
* Docker
* Git
* Copilot
* Occasional ChatGPT prompts: 
   - What to do in this backend assignment?
   - Does the assignment require tests?
   - How to run the FastAPI app using Docker?
   - Why Swagger is not allowing input in webhook?
   - Why webhook returns success without input?
   - How to fix Swagger request body for webhook?
   - How to verify webhook HMAC signature?
   - Where can I see if the app is running?
   - Why localhost:8000 is not opening?
   - How to structure README.md for backend assignment?





