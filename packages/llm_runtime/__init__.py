"""packages/llm_runtime — Connecteur llama-server, GBNF, budget additif & split canal thought."""

from packages.llm_runtime.base import CompletionResult, ConnectorError, StreamChunk, post_json, stream_sse_json
from packages.llm_runtime.grammars import load_grammar_text
from packages.llm_runtime.llama_cpp import LlamaCppConnector, extract_thought_channel
from packages.llm_runtime.steering import (
    CONTROL_VECTOR_NAMES,
    BaseSteeringAdapter,
    ManifestSteeringAdapter,
    NullSteerer,
    SteeringPayload,
    SteeringVectorSpec,
)
from packages.llm_runtime.steering_mapper import (
    CpuSteeringSignals,
    compute_steering_gains,
    extract_cpu_steering_signals,
    map_trace_to_steering_gains,
    render_steering_modulation_hint,
)

__all__ = [
    "BaseSteeringAdapter",
    "CONTROL_VECTOR_NAMES",
    "CompletionResult",
    "ConnectorError",
    "CpuSteeringSignals",
    "LlamaCppConnector",
    "ManifestSteeringAdapter",
    "NullSteerer",
    "SteeringPayload",
    "SteeringVectorSpec",
    "StreamChunk",
    "compute_steering_gains",
    "extract_cpu_steering_signals",
    "extract_thought_channel",
    "load_grammar_text",
    "map_trace_to_steering_gains",
    "post_json",
    "render_steering_modulation_hint",
    "stream_sse_json",
]
