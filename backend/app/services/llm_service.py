"""
Thin wrapper around the Groq client. Every call has a graceful-failure
contract: on any error (network, timeout, malformed response) this never
raises past the caller - it returns {"status": "failed"} so the calling
route/service can save the record with llm_status=failed and let the
background retry job pick it up. Booking/notes always save regardless of
whether the LLM succeeded.
"""
import json
import logging

from groq import Groq

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: Groq | None = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def _parse_json_response(raw_text: str) -> dict | None:
    """
    Groq sometimes wraps JSON in markdown fences even when told not to -
    strip those before parsing.
    """
    text = raw_text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text.strip())
    except (json.JSONDecodeError, ValueError):
        logger.warning("LLM response was not valid JSON: %r", raw_text[:200])
        return None


def _call_groq(prompt: str) -> str | None:
    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            timeout=15,
        )
        return response.choices[0].message.content
    except Exception:
        logger.exception("Groq call failed")
        return None


def generate_pre_visit_summary(symptoms: str, history_context: str | None = None) -> dict:
    """
    Returns: {"status": "success", "urgency_level": "Low"|"Medium"|"High",
              "chief_complaint": str, "suggested_questions": list[str]}
    or {"status": "failed"} on any failure.
    """
    context_block = f"\n\nRelevant history for this patient:\n{history_context}" if history_context else ""
    prompt = (
        "Analyse these symptoms and return: urgency level (Low / Medium / High), "
        "chief complaint, and three suggested questions for the doctor. "
        f"Symptoms: {symptoms}{context_block}\n\n"
        'Respond with ONLY valid JSON, no markdown, in this exact shape: '
        '{"urgency_level": "Low|Medium|High", "chief_complaint": "...", '
        '"suggested_questions": ["...", "...", "..."]}'
    )

    raw = _call_groq(prompt)
    if raw is None:
        return {"status": "failed"}

    parsed = _parse_json_response(raw)
    if parsed is None or "urgency_level" not in parsed:
        return {"status": "failed"}

    if parsed["urgency_level"] not in ("Low", "Medium", "High"):
        return {"status": "failed"}

    parsed["status"] = "success"
    return parsed


def generate_post_visit_summary(notes: str, prescription: list[dict]) -> dict:
    """
    Returns: {"status": "success", "summary_text": str,
              "medication_schedule": list[dict]} or {"status": "failed"}.
    """
    prompt = (
        "Convert these clinical notes into a patient-friendly summary with "
        f"medication schedule and follow-up steps: {notes}\n\n"
        f"Prescription data: {json.dumps(prescription)}\n\n"
        'Respond with ONLY valid JSON, no markdown, in this exact shape: '
        '{"summary_text": "...", "medication_schedule": [{"drug": "...", '
        '"instructions": "..."}], "follow_up_steps": ["...", "..."]}'
    )

    raw = _call_groq(prompt)
    if raw is None:
        return {"status": "failed"}

    parsed = _parse_json_response(raw)
    if parsed is None or "summary_text" not in parsed:
        return {"status": "failed"}

    parsed["status"] = "success"
    return parsed
