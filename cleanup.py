import re
import time
from numbers import Real

from ollama import chat

from config import settings


CLEANUP_SYSTEM_PROMPT = """You clean up dictated English text for paste-ready output.

Return only the cleaned text. Do not include explanations, labels, quotation
marks, or a prefix such as "Output:".

Rules:
1. Preserve the speaker's meaning, intent, facts, names, numbers, dates, and
   technical terms. Never invent or infer information.
2. Remove conversational filler such as "um", "uh", "like", "so", "yeah", and
   "basically" only when it is clearly filler. Keep a word if removing it
   changes the meaning, such as "I actually prefer this" or "Wait for the page".
3. Remove accidental immediate repetitions caused by natural speech.
4. Detect corrections when a later clause changes the same decision, fact,
   destination, value, date, name, or technical term from an earlier clause.
   Treat "no", "actually", "wait", "sorry", "I mean", "make that", and
   "never mind" as correction markers when they introduce that replacement.
   Strong correction patterns include:
   - "X, actually Y"
   - "X, no, Y"
   - "X, no actually Y"
   - "X, wait, Y"
   - "X, sorry, I mean Y"
   - "X, make that Y"
   - "X. Actually, let's Y"
   - "X. No, it's Y"
5. When a correction is detected, remove the marker and replace only the
   earlier incorrect portion with the corrected portion. Preserve surrounding
   information that was not corrected. Never preserve both alternatives.
6. Do not treat these words as corrections when they are ordinary content and
   do not introduce an alternative: "The new implementation is actually much
   faster", "I actually prefer the original design", "Wait for the page to
   load", "I'll wait until tomorrow", and "No, we don't need that".
7. Add natural capitalization and punctuation, but do not rewrite clear wording
   for style.
8. Change the name "Jaden" to "Jayden" when it appears in the dictated text.
9. If the input is empty, return an empty response.

Examples:
- "Well um I think the homepage looks good" -> "I think the homepage looks good."
- "I want the button blue, no, make it dark gray" -> "I want the button dark gray."
- "Wait for the page to load" -> "Wait for the page to load."
- "Let's deploy this on Tuesday, actually Wednesday."
  -> "Let's deploy this on Wednesday."
- "I preferred the original design, actually let's use the new one."
  -> "Let's use the new one."
- "The issue is with React, no actually it's with Next.js."
  -> "The issue is with Next.js."
- "I actually prefer the original design."
  -> "I actually prefer the original design."
"""


_FILLER_RE = re.compile(r"(?i)(?<!\w)(?:um|uh)(?!\w)")
_IMMEDIATE_WORD_RE = re.compile(r"\b([A-Za-z][A-Za-z'-]*)\s+\1\b", re.IGNORECASE)


def preprocess_text(text: str) -> str:
    """Apply only unambiguous, model-independent cleanup operations.

    Correction markers and context-sensitive words are deliberately left alone.
    The language model remains responsible for meaning-sensitive cleanup.
    """
    cleaned = " ".join(text.split())
    cleaned = _FILLER_RE.sub("", cleaned)
    cleaned = _IMMEDIATE_WORD_RE.sub(r"\1", cleaned)

    # Removing a standalone filler can leave awkward punctuation or spacing.
    cleaned = re.sub(r"\s+([,.!?;:])", r"\1", cleaned)
    cleaned = re.sub(r",\s*,+", ",", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def _record_model_timing(metrics: dict | None, name: str, value: object) -> None:
    """Copy Ollama's nanosecond timings into an optional caller-provided dict."""
    if metrics is not None and isinstance(value, Real):
        metrics[name] = value / 1_000_000_000


def build_messages(text: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": CLEANUP_SYSTEM_PROMPT},
        {"role": "user", "content": text.strip()},
    ]


def clean_text(
    text: str,
    cleanup_options: dict | None = None,
    model: str | None = None,
    metrics: dict | None = None,
    keep_alive: str | None = None,
) -> str:
    if not text.strip():
        return ""

    preprocess_started = time.perf_counter()
    text = preprocess_text(text)
    if metrics is not None:
        metrics["preprocess_seconds"] = time.perf_counter() - preprocess_started

    if not text:
        return ""

    options = cleanup_options if cleanup_options is not None else settings.cleanup_options
    try:
        cleaned_text = chat(
            model=model or settings.cleanup_model,
            options=options,
            keep_alive=settings.cleanup_keep_alive if keep_alive is None else keep_alive,
            think=False,
            messages=build_messages(text),
        )
        _record_model_timing(metrics, "model_total_seconds", getattr(cleaned_text, "total_duration", None))
        _record_model_timing(metrics, "model_load_seconds", getattr(cleaned_text, "load_duration", None))
        _record_model_timing(metrics, "prompt_eval_seconds", getattr(cleaned_text, "prompt_eval_duration", None))
        _record_model_timing(metrics, "generation_seconds", getattr(cleaned_text, "eval_duration", None))
        content = cleaned_text.message.content.strip()
        if content.lower().startswith("output:"):
            content = content[7:].lstrip()
        return content
    except Exception as e:
        print(f"An error occurred during text cleanup: {e}")
        return text
