from prometheus_client import Counter, Histogram, generate_latest

http_requests_total = Counter(
    "http_requests_total", "Total HTTP requests", ["path", "status"]
)

webhook_requests_total = Counter(
    "webhook_requests_total", "Webhook outcomes", ["result"]
)

request_latency = Histogram(
    "request_latency_ms", "Request latency in ms", buckets=(100, 500, 1000, float("inf"))
)

def metrics_response():
    return generate_latest()
