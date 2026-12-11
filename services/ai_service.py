"""
The only file that talks to Google Gemini.

Other files call generate_json() (or generate_model()) and never deal with
API keys, the Gemini library or network errors directly.

Reliability (client requirement 13):
- 15-second timeout for every request.
- Retries temporary failures (busy server, rate limit, timeout, network)
  with a short, growing pause.
- Switches to the next supported model when a model is unavailable,
  busy or out of quota (see MODEL_CHAIN; you can change it in .env).
- A per-session limit on AI requests (retries are not counted twice), so one visit can't use up the quota.
- Identical requests in the same session are answered from a cache
  instead of calling Gemini again.
- Clear, friendly messages for quota, key, network and service problems.
- The API key is never shown in messages or logs.

Security (client requirement 14): the key is read from the environment,
which is loaded from the project's .env file. For older setups only, a key
in .streamlit/secrets.toml still works, and the app suggests moving it.
"""

import hashlib
import logging
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)  # never replaces variables already set

# Default model and the supported fallbacks, in order (Gemini API stable models).
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ["gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]

TEMPERATURE = 0.3            # lower = more careful, less "creative" writing
TIMEOUT_SECONDS = 15         # every request gives up after 15 seconds
RETRY_DELAYS = (1.0, 2.0)    # pauses before retry 1 and retry 2 on the same model
DEFAULT_SESSION_LIMIT = 40   # AI calls allowed per visit (change with AI_SESSION_LIMIT)

USAGE_KEY = "rz_ai_calls"
CACHE_KEY = "rz_ai_cache"
MAX_CACHE_ITEMS = 50

_fallback_state: dict = {}   # used only when running outside a Streamlit session (scripts, tests)


class AIServiceError(Exception):
    """A problem talking to Gemini, with a message that is safe to show users."""


# ---------- Configuration ----------

def _read_secret(name: str, default: str = "") -> str:
    """Read a setting from the environment (.env). Older setups: .streamlit/secrets.toml."""
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default) or default)
    except Exception:  # noqa: BLE001 - no secrets.toml, or not running inside Streamlit
        return default


def key_source() -> str:
    """Where the key comes from: "env", "secrets" (older setup) or "" (missing)."""
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return "env"
    return "secrets" if _read_secret("GEMINI_API_KEY") else ""


def get_model_name() -> str:
    """Return the first Gemini model to try."""
    return _read_secret("GEMINI_MODEL", DEFAULT_MODEL)


def get_model_chain() -> list[str]:
    """The model to use first, then the fallbacks (no duplicates)."""
    extra = _read_secret("GEMINI_FALLBACK_MODELS", "")
    fallbacks = [m.strip() for m in extra.split(",") if m.strip()] if extra else DEFAULT_FALLBACK_MODELS
    chain = []
    for model in [get_model_name(), *fallbacks]:
        if model not in chain:
            chain.append(model)
    return chain


def session_limit() -> int:
    try:
        return max(1, int(_read_secret("AI_SESSION_LIMIT", str(DEFAULT_SESSION_LIMIT))))
    except ValueError:
        return DEFAULT_SESSION_LIMIT


def is_configured() -> bool:
    """Return True if a Gemini API key has been added."""
    return bool(_read_secret("GEMINI_API_KEY"))


# ---------- Session usage and cache ----------

def _state():
    try:
        return st.session_state
    except Exception:  # noqa: BLE001 - outside a Streamlit run
        return _fallback_state


def usage() -> tuple[int, int]:
    """(calls used in this session, calls allowed)."""
    try:
        used = int(_state().get(USAGE_KEY, 0))
    except Exception:  # noqa: BLE001
        used = 0
    return used, session_limit()


def reset_usage() -> None:
    state = _state()
    state[USAGE_KEY] = 0
    state[CACHE_KEY] = {}


def _cache_key(prompt: str, system_instruction: str, response_schema) -> str:
    schema_name = getattr(response_schema, "__name__", str(response_schema))
    raw = "\x1f".join([",".join(get_model_chain()), system_instruction, prompt, schema_name])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _redact(text: str) -> str:
    """Remove the API key from any text before it is logged or shown."""
    key = _read_secret("GEMINI_API_KEY")
    text = str(text)
    return text.replace(key, "[hidden]") if key else text


# ---------- Calling Gemini ----------

@st.cache_resource
def _get_client(api_key: str) -> genai.Client:
    """Create the Gemini client once and reuse it. Timeout: 15 s; our own code does retries."""
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(
        timeout=TIMEOUT_SECONDS * 1000, retry_options=types.HttpRetryOptions(attempts=1)))


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _classify(error: Exception) -> tuple[str, str]:
    """Return (kind, friendly message). kind decides whether to retry or switch model."""
    if isinstance(error, errors.ClientError):
        code = getattr(error, "code", 0)
        if code == 429:
            return "quota", "Gemini's usage limit was reached. Please wait a minute and try again."
        if code in (401, 403) or (code == 400 and "api key" in str(error).lower()):
            return "key", ("Gemini rejected the request. Check that your API key is correct "
                           "and that the model name is valid.")
        if code == 404:
            return "model", f"Gemini returned an error (code {code})."
        return "fatal", f"Gemini returned an error (code {code})."
    if isinstance(error, errors.ServerError):
        return "busy", "Gemini is busy or unavailable. Please try again shortly."
    name = type(error).__name__.lower()
    if "timeout" in name or "timed out" in str(error).lower():
        return "timeout", "Gemini took longer than 15 seconds to answer. Please try again."
    return "network", "Could not reach Gemini. Check your internet connection and try again."


def generate_json(prompt: str, system_instruction: str, response_schema) -> str:
    """Send a prompt to Gemini and return its answer as a JSON string.

    Raises AIServiceError with a friendly message if anything goes wrong.
    """
    api_key = _read_secret("GEMINI_API_KEY")
    if not api_key:
        raise AIServiceError(
            "No Gemini API key found. Add GEMINI_API_KEY to the .env file "
            "(copy .env.example to .env) and restart the app."
        )

    state = _state()
    cache = state.get(CACHE_KEY) or {}
    key = _cache_key(prompt, system_instruction, response_schema)
    if key in cache:
        return cache[key]

    used, limit = usage()
    if used >= limit:
        raise AIServiceError(
            f"You have used all {limit} AI requests for this session. Use Download My Data to keep your "
            "work, then open Resumeora again later to continue. Tools that don't use AI keep working."
        )

    state[USAGE_KEY] = used + 1   # one request = one use, however many retries it needs
    client = _get_client(api_key)
    last_message = "Could not reach Gemini. Check your internet connection and try again."
    for model in get_model_chain():
        for attempt in range(len(RETRY_DELAYS) + 1):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=TEMPERATURE,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                    ),
                )
            except Exception as error:  # noqa: BLE001 - every failure gets a friendly message
                kind, last_message = _classify(error)
                logger.warning("Gemini %s problem on %s (attempt %d): %s", kind, model, attempt + 1,
                               _redact(type(error).__name__))
                if kind == "key" or kind == "fatal":
                    raise AIServiceError(last_message) from error
                if kind in ("model", "quota"):
                    break  # try the next model straight away
                if attempt < len(RETRY_DELAYS):
                    _sleep(RETRY_DELAYS[attempt])
                    continue
                break
            text = getattr(response, "text", "") or ""
            if not text.strip():
                last_message = "Gemini returned an empty answer. Please try again."
                break
            cache[key] = text
            if len(cache) > MAX_CACHE_ITEMS:
                cache.pop(next(iter(cache)))
            state[CACHE_KEY] = cache
            return text
    raise AIServiceError(last_message)


def generate_model(prompt: str, system_instruction: str, response_schema, ai_call=None):
    """Call Gemini and return a validated Pydantic object of `response_schema`.

    A malformed answer is never shown: it raises AIServiceError with a
    friendly message. `ai_call` lets tests pass a fake Gemini.
    """
    raw = (ai_call or generate_json)(prompt=prompt, system_instruction=system_instruction,
                                     response_schema=response_schema)
    try:
        return response_schema.model_validate_json(raw)
    except (ValidationError, ValueError, TypeError) as error:
        _forget(prompt, system_instruction, response_schema)
        raise AIServiceError("Gemini returned an incomplete or invalid answer. Please try again.") from error


def _forget(prompt, system_instruction, response_schema) -> None:
    """Drop a cached answer that turned out to be invalid, so a retry really asks again."""
    cache = _state().get(CACHE_KEY) or {}
    cache.pop(_cache_key(prompt, system_instruction, response_schema), None)
