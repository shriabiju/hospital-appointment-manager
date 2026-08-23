"""
Longitudinal patient memory (the RAG standout feature).

Embedding model: sentence-transformers/all-MiniLM-L6-v2 (384-dim, matches
VisitEmbedding.EMBEDDING_DIM). Loaded lazily as a singleton since it's a
~90MB download on first use - requires internet access to huggingface.co
at deploy time (documented in README setup steps).
"""
import logging

from sqlalchemy.orm import Session

from app.models.visit_embedding import VisitEmbedding, EMBEDDING_DIM

logger = logging.getLogger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_text(text: str) -> list[float]:
    model = _get_model()
    vector = model.encode(text, normalize_embeddings=True)
    return vector.tolist()


def embed_and_store(patient_id, appointment_id, summary_text: str, db: Session) -> VisitEmbedding | None:
    """
    Called after a post-visit summary is generated. Never raises - if
    embedding fails (model unavailable, etc.) the visit itself has already
    been saved by the caller; missing history for future visits degrades
    gracefully rather than blocking anything.
    """
    try:
        vector = embed_text(summary_text)
    except Exception:
        logger.exception("Failed to embed visit summary for appointment %s", appointment_id)
        return None

    record = VisitEmbedding(
        patient_id=patient_id,
        appointment_id=appointment_id,
        embedding=vector,
        summary_text=summary_text,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def retrieve_relevant_history(patient_id, current_symptoms: str, db: Session, top_k: int = 3) -> str | None:
    """
    Embeds current_symptoms, finds this patient's top_k most similar past
    visits by cosine distance, returns a formatted context block to inject
    into the pre-visit LLM prompt. Returns None (not an empty string) if
    embedding fails or the patient has no history yet - the caller should
    treat None as "no history context available" and proceed without it.
    """
    try:
        query_vector = embed_text(current_symptoms)
    except Exception:
        logger.exception("Failed to embed current symptoms for patient %s", patient_id)
        return None

    matches = (
        db.query(VisitEmbedding)
        .filter(VisitEmbedding.patient_id == patient_id)
        .order_by(VisitEmbedding.embedding.cosine_distance(query_vector))
        .limit(top_k)
        .all()
    )

    if not matches:
        return None

    lines = [f"- {m.summary_text}" for m in matches]
    return "Past relevant visits for this patient:\n" + "\n".join(lines)
