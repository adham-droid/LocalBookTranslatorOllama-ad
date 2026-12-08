"""Fork modification 2026-12-08; GPL-3.0. Provider-neutral translation dispatch."""
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class TranslationResult:
    text: str
    provider: str
    model: str
    ok: bool

def dispatch(prompt, *, engine, local_call, remote_call, local_model, backup_model,
             remote_model, failure_marker="[TRANSLATION FAILED]"):
    if engine not in ("ollama", "deepseek"):
        raise ValueError("Unsupported translation provider")
    candidates = ([("deepseek", remote_model, lambda: remote_call(prompt))]
                  if engine == "deepseek" else
                  [("ollama", model, lambda model=model: local_call(model, prompt))
                   for model in dict.fromkeys((local_model, backup_model)) if model])
    for provider, model, call in candidates:
        try:
            value = call()
        except Exception:
            logger.warning("Translation provider request failed: %s", provider)
            continue
        if isinstance(value, str) and value.strip() and value.strip() != failure_marker:
            return TranslationResult(value.strip(), provider, model, True)
    return TranslationResult(failure_marker, engine, "", False)
