from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from typing import Optional


_tracer_provider: Optional[TracerProvider] = None


def setup_tracing(
    service_name: str = "fastapi-app",
    service_version: str = "1.0.0",
    otlp_endpoint: Optional[str] = None
) -> TracerProvider:
    global _tracer_provider
    
    resource = Resource.create({
        SERVICE_NAME: service_name,
        SERVICE_VERSION: service_version
    })
    
    _tracer_provider = TracerProvider(resource=resource)
    
    if otlp_endpoint:
        otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
        span_processor = BatchSpanProcessor(otlp_exporter)
        _tracer_provider.add_span_processor(span_processor)
    
    trace.set_tracer_provider(_tracer_provider)
    
    return _tracer_provider


def instrument_fastapi(app):
    FastAPIInstrumentor.instrument_app(app)


def get_tracer(name: str) -> trace.Tracer:
    return trace.get_tracer(name)


def get_current_span() -> trace.Span:
    return trace.get_current_span()


def get_trace_context():
    span = get_current_span()
    if span and span.get_span_context().is_valid:
        ctx = span.get_span_context()
        return {
            "trace_id": format(ctx.trace_id, '032x'),
            "span_id": format(ctx.span_id, '016x')
        }
    return {"trace_id": None, "span_id": None}
