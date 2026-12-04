import os
import time
from typing import Optional, Type, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash")


def create_gemini_client() -> genai.Client:
    """Create a Gemini API client using GEMINI_API_KEY from the environment."""
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def generate_structured(
    client: genai.Client,
    *,
    prompt: str,
    system_instruction: str,
    response_schema: Type[T],
    temperature: float,
    model: str = DEFAULT_MODEL,
    max_retries: int = 3,
) -> Optional[T]:
    """Call Gemini with structured Pydantic output and retry/fallback on transient 503/429 errors."""
    models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]
    last_error: Optional[Exception] = None

    for candidate_model in models_to_try:
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                    ),
                )
                return response.parsed
            except Exception as exc:
                last_error = exc
                msg = str(exc)
                is_transient = any(code in msg for code in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
                if not is_transient:
                    raise
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)

    if last_error:
        raise last_error
    return None
