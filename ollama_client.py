import json
import urllib.request


DEFAULT_OLLAMA_URL = "http://localhost:11434"


def suggest_name(
    text_snippet: str,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = "llama3",
) -> str:
    """Ask a local Ollama model for a concise section title.

    Returns the suggested title string, or an empty string if Ollama is
    unreachable or returns an unusable response.
    """
    prompt = (
        "Give a concise title (max 5 words) for this book section. "
        "Reply with only the title, no punctuation at the end:\n\n"
        + text_snippet[:300]
    )
    payload = {"model": model, "prompt": prompt, "stream": False}
    try:
        req = urllib.request.Request(
            f"{ollama_url}/api/generate",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            return data.get("response", "").strip()
    except Exception:
        return ""
