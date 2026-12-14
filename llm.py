"""Optional LLM step (answer generation).

If the environment variable GEMINI_API_KEY is set, answers are written by
Google Gemini from the retrieved context. Without a key, `generate` returns
None and the callers fall back to a deterministic template answer, so the
whole pipeline still runs offline (useful for testing and as a demo backup).

    Windows (PowerShell):  $env:GEMINI_API_KEY = "your-key"
    macOS / Linux:         export GEMINI_API_KEY="your-key"

    Or put  GEMINI_API_KEY=your-key  in a .env file next to this module
    (loaded automatically; .env is git-ignored).

Optional: GEMINI_MODEL (default below) to pick another model.
"""
from __future__ import annotations

import os

import requests


def _load_dotenv() -> None:
    """Load KEY=VALUE lines from a .env file next to this module (if present).

    Real environment variables win over the file.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
SYSTEM = (
    "You answer visitor questions about STARLIGHT KINGDOM, a virtual amusement-park tour. "
    "Use ONLY the context given. If the context does not contain the answer, say you don't know. "
    "Answer in 1-3 short English sentences. Keep Chinese names in brackets after the English name. "
    "If the context contains a 'Graph query result', keep every item, number (such as click counts) "
    "and route step from it; do not drop or change any of them."
)


def available() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)


last_error: str | None = None


def generate(question: str, context: str, timeout: int = 60) -> str | None:
    """Return the LLM answer, or None (no key, or the call failed: see last_error)."""
    global last_error
    last_error = None
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name()}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": f"Context:\n{context}\n\nQuestion: {question}"}]}],
        "generationConfig": {"temperature": 0.0},
    }
    try:
        r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=timeout)
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except Exception as e:  # network / quota / model-name problems
        last_error = f"{type(e).__name__}: {e}"
        return None
