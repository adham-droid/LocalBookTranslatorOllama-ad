"""Fork modification 2026-12-08; GPL-3.0. Application-side offline policy."""
from urllib.parse import urlsplit

def cloud_enabled(environment):
    return environment.get("BOOK_TRANSLATOR_ENABLE_CLOUD") == "1"

def require_loopback(url):
    address = urlsplit(url)
    if address.scheme != "http" or address.hostname not in ("127.0.0.1", "::1") or address.username or address.password:
        raise ValueError("Ollama must use a loopback HTTP address")
    return url

def require_local_model(model):
    # Known cloud naming conventions are rejected; the Ollama daemon must
    # independently have its own cloud access disabled for strict isolation.
    if not isinstance(model, str) or not model.strip() or model.lower().endswith((":cloud", "-cloud")):
        raise ValueError("A local model is required")
    return model
