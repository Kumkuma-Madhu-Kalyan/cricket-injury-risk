"""ChromaDB needs the OpenTelemetry gRPC exporter at import time, but on this laptop a Windows
Application Control policy blocks grpc's cygrpc DLL. Telemetry is not used here, so when grpc cannot
be loaded we register a do-nothing exporter before chromadb is imported. Everything else is unchanged."""
import sys
import types


def ensure_chroma_importable() -> bool:
    """Return True if a stub was needed."""
    try:
        import grpc  # noqa: F401
        return False
    except Exception:
        name = "opentelemetry.exporter.otlp.proto.grpc.trace_exporter"
        if name not in sys.modules:
            mod = types.ModuleType(name)

            class OTLPSpanExporter:  # never used: telemetry is off
                def __init__(self, *a, **k):
                    pass

            mod.OTLPSpanExporter = OTLPSpanExporter
            sys.modules[name] = mod
        return True
