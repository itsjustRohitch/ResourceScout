"""
LLM Handler Module (google-genai SDK).

Thread-safe Gemini client wrapper supporting:
1. Strict Pydantic structured outputs (response_schema) — zero regex/split hacks.
2. Exponential backoff retries on transient rate limits (429 / 503).
3. Clean per-request client instantiation (safe for multi-user Streamlit deployments).
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Type, TypeVar
from urllib.parse import urlparse

from google import genai
from google.genai import types
import httpx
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

    def search_web_grounded(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Cloud-resilient web fallback using Gemini's built-in Google Search Grounding.
        Uses the user's existing Gemini API key ($0 extra) and works reliably from
        cloud datacenter IPs where DuckDuckGo scraping gets blocked.
        """
        if not self._client or not query.strip():
            return []

        config = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.1,
        )
        prompt = (
            f"Find {max_results} authoritative official documentation pages, technical guides, "
            f"or in-depth educational articles for learning: {query}. "
            "Briefly summarize the key technical takeaway of each."
        )
        try:
            response = self._call_with_retry(
                lambda: self._client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=config,
                )
            )
        except Exception:
            return []

        summary_text = (response.text or "").strip()[:1400]
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            return []
        meta = getattr(candidates[0], "grounding_metadata", None)
        chunks = getattr(meta, "grounding_chunks", None) or []

        results: List[Dict[str, Any]] = []
        seen_urls = set()
        for chunk in chunks:
            web = getattr(chunk, "web", None)
            if not web:
                continue
            raw_uri = (getattr(web, "uri", None) or "").strip()
            title = (getattr(web, "title", None) or "").strip()
            domain = (getattr(web, "domain", None) or "").strip()
            if not raw_uri:
                continue

            # Resolve Google grounding redirect URLs to clean destination URLs when possible
            final_url = raw_uri
            if "grounding-api-redirect" in raw_uri:
                try:
                    with httpx.Client(timeout=4.0, follow_redirects=True) as http_c:
                        r = http_c.head(raw_uri)
                        if r.url:
                            final_url = str(r.url)
                except Exception:
                    final_url = raw_uri

            if not domain:
                domain = urlparse(final_url).netloc.replace("www.", "")
            if any(skip in domain.lower() for skip in ("youtube.com", "youtu.be", "github.com")):
                continue
            if final_url in seen_urls:
                continue
            seen_urls.add(final_url)

            results.append(
                {
                    "title": title or domain,
                    "url": final_url,
                    "domain": domain,
                    "excerpt": summary_text,
                    "read_time_min": None,
                    "verified": True,
                }
            )
            if len(results) >= max_results:
                break

        return results
