from prometheus_client import Counter, Gauge, Histogram

api_requests_total = Counter(
    "api_requests_total",
    "Total number of HTTP requests handled by the Monitoring API",
    ["method", "endpoint", "status_code"],
)

api_request_duration_seconds = Histogram(
    "api_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)

health_checks_total = Counter(
    "health_checks_total",
    "Total number of service health checks executed by the worker",
    ["service", "outcome"],
)

active_incidents_count = Gauge(
    "active_incidents_count",
    "Current number of OPEN incidents",
)

worker_check_duration_seconds = Histogram(
    "worker_check_duration_seconds",
    "Duration of a single service health check in seconds",
    ["service"],
)

worker_check_failures_total = Counter(
    "worker_check_failures_total",
    "Total number of failed service health checks",
    ["service", "incident_type"],
)
