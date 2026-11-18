from time import perf_counter

from fastapi import Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)


HTTP_REQUESTS = Counter(
    "snowtech_http_requests_total",
    "Quantidade total de requisicoes HTTP processadas pela SNOWTECH.",
    ["method", "path", "status"],
)


HTTP_DURATION = Histogram(
    "snowtech_http_request_duration_seconds",
    "Duracao das requisicoes HTTP processadas pela SNOWTECH.",
    ["method", "path"],
)


SECURITY_EVENTS = Counter(
    "snowtech_security_events_total",
    "Quantidade de eventos de seguranca gerados pela SNOWTECH.",
    ["tipo", "severidade", "http_status"],
)

# SNOWINN: inicializa series de seguranca
SECURITY_EVENTS.labels(tipo="AUTH_FAILED", severidade="medium", http_status="401")
SECURITY_EVENTS.labels(tipo="AUTH_SUCCESS", severidade="info", http_status="200")
SECURITY_EVENTS.labels(tipo="INVALID_TOKEN", severidade="medium", http_status="401")
SECURITY_EVENTS.labels(tipo="RATE_LIMIT_EXCEEDED", severidade="high", http_status="429")



async def metrics_middleware(request: Request, call_next):
    inicio = perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        duracao = perf_counter() - inicio

        route = request.scope.get("route")

        if route is not None and hasattr(route, "path"):
            path = route.path
        else:
            path = request.url.path

        # Não contabiliza o próprio scrape do Prometheus.
        if path != "/metrics":
            HTTP_REQUESTS.labels(
                method=request.method,
                path=path,
                status=str(status_code),
            ).inc()

            HTTP_DURATION.labels(
                method=request.method,
                path=path,
            ).observe(duracao)


def record_security_event(
    tipo: str,
    severidade: str = "info",
    http_status: int | None = None,
):
    SECURITY_EVENTS.labels(
        tipo=tipo,
        severidade=severidade,
        http_status=str(http_status or 0),
    ).inc()


def metrics_response():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
