"""Model provider implementations for ThinkShift."""

from thinkshift.providers.anthropic_provider import AnthropicProvider
from thinkshift.providers.antigravity import AntigravityProvider
from thinkshift.providers.base import (
    ModelProvider,
    ProviderRequest,
    ProviderResponse,
    StructuredOutputError,
    parse_structured,
)
from thinkshift.providers.codex_cli import CodexCLIProvider
from thinkshift.providers.gemini import GeminiProvider
from thinkshift.providers.mock import MockProvider
from thinkshift.providers.openai_provider import OpenAIProvider
from thinkshift.providers.presets import (
    make_azure_openai_provider,
    make_deepseek_provider,
    make_ollama_provider,
    make_openrouter_provider,
)

__all__ = [
    "AnthropicProvider",
    "AntigravityProvider",
    "CodexCLIProvider",
    "GeminiProvider",
    "MockProvider",
    "ModelProvider",
    "OpenAIProvider",
    "ProviderRequest",
    "ProviderResponse",
    "StructuredOutputError",
    "make_azure_openai_provider",
    "make_deepseek_provider",
    "make_ollama_provider",
    "make_openrouter_provider",
    "parse_structured",
]
