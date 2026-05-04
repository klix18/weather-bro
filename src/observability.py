from __future__ import annotations

import logging

from traceloop.sdk import Traceloop

from src.config import load_settings

log = logging.getLogger(__name__)

_initialized = False


def init_observability() -> None:
    """Initialize Traceloop -> OTLP -> Jaeger.

    Traceloop auto-instruments LangChain, LangGraph, and the OpenAI SDK so each
    LLM call, tool invocation, and graph step becomes an OTel span. Spans are
    sent over OTLP HTTP to Jaeger at OTEL_EXPORTER_OTLP_ENDPOINT.

    Note: prompts and outputs land in spans by default. The schedule + closet
    contain personal data — keep Jaeger local-only or scrub sensitive attrs
    before exporting elsewhere.
    """
    global _initialized
    if _initialized:
        return

    settings = load_settings()
    Traceloop.init(
        app_name=settings.traceloop_app_name,
        api_endpoint=settings.otel_endpoint,
        disable_batch=True,
    )
    _initialized = True
    log.info("Traceloop initialized → %s", settings.otel_endpoint)
