import json
import time
from django.conf import settings
from google import genai
from google.genai import types

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def embed(text, kind="document"):
    """Returns a list of floats. kind is 'document' (agent profiles) or 'query' (posts)."""
    task = "RETRIEVAL_DOCUMENT" if kind == "document" else "RETRIEVAL_QUERY"
    res = _get_client().models.embed_content(
        model=settings.GEMINI_EMBED_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task, output_dimensionality=settings.EMBED_DIM
        ),
    )
    return list(res.embeddings[0].values)


def chat_json(prompt, system=None, retries=4, temperature=0.2):
    """Calls Gemini and returns parsed JSON. Retries on 429/503 with backoff."""
    delay = 2
    for attempt in range(retries):
        try:
            res = _get_client().models.generate_content(
                model=settings.GEMINI_CHAT_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            return json.loads(res.text)
        except Exception as exc:
            transient = any(code in str(exc) for code in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
            if not transient or attempt == retries - 1:
                raise
            print(f"[llm] transient error, retry {attempt + 1} in {delay}s")
            time.sleep(delay)
            delay *= 2