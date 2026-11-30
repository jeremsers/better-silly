"""packages/llm_runtime — Connecteur llama-server, GBNF, budget additif & split canal thought."""

from packages.llm_runtime.base import CompletionResult, ConnectorError, StreamChunk, post_json, stream_sse_json
from packages.llm_runtime.grammars import load_grammar_text
from packages.llm_runtime.llama_cpp import LlamaCppConnector, extract_thought_channel

__all__ = [
    "CompletionResult",
    "ConnectorError",
    "LlamaCppConnector",
    "StreamChunk",
    "extract_thought_channel",
    "load_grammar_text",
    "post_json",
    "stream_sse_json",
]
