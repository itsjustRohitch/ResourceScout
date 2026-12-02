"""
LLM Handler Module (google-genai SDK).

Thread-safe Gemini client wrapper supporting:
1. Strict Pydantic structured outputs (response_schema) — zero regex/split hacks.
2. Exponential backoff retries on transient rate limits (429 / 503).
3. Clean per-request client instantiation (safe for multi-user Streamlit deployments).
"""

from __future__ import annotations

import time
from typing import Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-2.5-flash"


class GeminiClient:
    """Thread-safe wrapper around the official google-genai SDK."""

    def __init__(self, api_key: str, model_name: str = DEFAULT_MODEL):
        self.api_key = (api_key or "").strip()
        self.model_name = model_name
        self._client: Optional[genai.Client] = (
            genai.Client(api_key=self.api_key) if self.api_key else None
        )

    @property
    def is_ready(self) -> bool:
        return self._client is not None

    def _call_with_retry(self, fn, retries: int = 3):
        """Execute an API call with exponential backoff on rate-limit / server errors."""
        last_err: Optional[Exception] = None
        for attempt in range(retries):
            try:
                return fn()
            except Exception as exc:
                last_err = exc
                msg = str(exc).lower()
                is_transient = any(
                    token in msg for token in ("429", "quota", "resource_exhausted", "503", "unavailable")
                )
                if is_transient and attempt < retries - 1:
                    wait_seconds = 2 ** (attempt + 1)
                    time.sleep(wait_seconds)
                    continue
                raise
        if last_err:
            raise last_err
        return None

    def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
    ) -> T:
        """Generate output strictly conforming to a Pydantic v2 schema."""
        if not self._client:
            raise ValueError("Gemini API key is missing.")

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema,
            temperature=temperature,
            system_instruction=system_instruction,
        )

        response = self._call_with_retry(
            lambda: self._client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config,
            )
        )

        if response.parsed is not None:
            return response.parsed
        return schema.model_validate_json(response.text)

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.4,
    ) -> str:
        """Generate free-form markdown text."""
        if not self._client:
            raise ValueError("Gemini API key is missing.")

        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
        )
        response = self._call_with_retry(
            lambda: self._client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config,
            )
        )
        return response.text or ""

    def extract_image_notes(self, image_bytes: bytes, mime_type: str = "image/png") -> str:
        """Extract text, equations, and diagram descriptions from an uploaded image."""
        if not self._client:
            raise ValueError("Gemini API key is required to read uploaded images.")

        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        prompt = (
            "Transcribe all text, equations, and diagram labels from this study image. "
            "If there are diagrams or charts, briefly describe what concept they illustrate."
        )
        response = self._call_with_retry(
            lambda: self._client.models.generate_content(
                model=self.model_name,
                contents=[prompt, part],
            )
        )
        return (response.text or "").strip()
