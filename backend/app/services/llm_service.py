"""
Multi-provider LLM service.

Supports:
  - OpenAI (GPT-4o-mini, GPT-4o)
  - Ollama (Llama 3, Mistral, Gemma — local inference)
  - HuggingFace Inference API (open-source models)
  - Google Gemini

Falls back gracefully across providers.
"""

import json
import os
from typing import Optional, Dict, Any, List
from enum import Enum

import httpx


class LLMProvider(str, Enum):
    OPENAI = "openai"
    OLLAMA = "ollama"
    HUGGINGFACE = "huggingface"
    GEMINI = "gemini"


class LLMConfig:
    """Configuration for each LLM provider."""

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_BASE_URL = "https://api.openai.com/v1"

    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")

    HF_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")
    HF_MODEL = os.getenv("HF_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")
    HF_BASE_URL = "https://api-inference.huggingface.co/models"

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    # Primary → fallback chain
    PROVIDER_CHAIN = os.getenv(
        "LLM_PROVIDER_CHAIN", "ollama,openai,huggingface"
    ).split(",")


async def _call_openai(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """Call OpenAI-compatible API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{LLMConfig.OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {LLMConfig.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": LLMConfig.OPENAI_MODEL,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


async def _call_ollama(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """Call local Ollama server (Llama 3, Mistral, Gemma, etc.)."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{LLMConfig.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": LLMConfig.OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]


async def _call_huggingface(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """Call HuggingFace Inference API."""
    # HF expects a single prompt string for most models
    prompt = "\n".join(
        f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
        for m in messages
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{LLMConfig.HF_BASE_URL}/{LLMConfig.HF_MODEL}",
            headers={"Authorization": f"Bearer {LLMConfig.HF_API_KEY}"},
            json={
                "inputs": prompt,
                "parameters": {
                    "temperature": temperature,
                    "max_new_tokens": max_tokens,
                    "return_full_text": False,
                },
            },
        )
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            return data[0].get("generated_text", "")
        return str(data)


async def _call_gemini(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """Call Google Gemini API."""
    # Convert messages to Gemini format
    contents = []
    for msg in messages:
        role = "user" if msg["role"] in ("user", "system") else "model"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{LLMConfig.GEMINI_BASE_URL}/models/{LLMConfig.GEMINI_MODEL}:generateContent",
            params={"key": LLMConfig.GEMINI_API_KEY},
            json={
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            },
        )
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            return parts[0].get("text", "") if parts else ""
        return ""


# ─── Provider Dispatch ───────────────────────────────────

PROVIDER_HANDLERS = {
    LLMProvider.OPENAI: _call_openai,
    LLMProvider.OLLAMA: _call_ollama,
    LLMProvider.HUGGINGFACE: _call_huggingface,
    LLMProvider.GEMINI: _call_gemini,
}


async def llm_generate(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1024,
    preferred_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate text using the LLM provider chain.

    Tries providers in order: preferred → chain order.
    Returns {"text": ..., "provider": ..., "model": ...}
    """
    chain = list(LLMConfig.PROVIDER_CHAIN)
    if preferred_provider and preferred_provider in chain:
        chain.remove(preferred_provider)
        chain.insert(0, preferred_provider)

    last_error = None
    for provider_name in chain:
        try:
            provider = LLMProvider(provider_name.strip())
            handler = PROVIDER_HANDLERS.get(provider)
            if not handler:
                continue

            # Skip providers without API keys
            if provider == LLMProvider.OPENAI and not LLMConfig.OPENAI_API_KEY:
                continue
            if provider == LLMProvider.HUGGINGFACE and not LLMConfig.HF_API_KEY:
                continue
            if provider == LLMProvider.GEMINI and not LLMConfig.GEMINI_API_KEY:
                continue

            text = await handler(messages, temperature, max_tokens)
            model = {
                LLMProvider.OPENAI: LLMConfig.OPENAI_MODEL,
                LLMProvider.OLLAMA: LLMConfig.OLLAMA_MODEL,
                LLMProvider.HUGGINGFACE: LLMConfig.HF_MODEL,
                LLMProvider.GEMINI: LLMConfig.GEMINI_MODEL,
            }.get(provider, "unknown")

            return {
                "text": text.strip(),
                "provider": provider.value,
                "model": model,
            }
        except Exception as e:
            last_error = e
            continue

    raise RuntimeError(
        f"All LLM providers failed. Last error: {last_error}. "
        f"Tried: {chain}. Ensure at least one provider is configured."
    )


async def llm_generate_json(
    messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 1024,
    preferred_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate and parse JSON from LLM output."""
    # Add JSON instruction to system message
    json_instruction = {
        "role": "system",
        "content": "You must respond with valid JSON only. No markdown, no explanation, just JSON.",
    }
    augmented = [json_instruction] + messages

    result = await llm_generate(augmented, temperature, max_tokens, preferred_provider)
    text = result["text"]

    # Extract JSON from response (handle markdown code blocks)
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    try:
        parsed = json.loads(text.strip())
        result["parsed"] = parsed
    except json.JSONDecodeError:
        result["parsed"] = None
        result["raw_text"] = text

    return result
