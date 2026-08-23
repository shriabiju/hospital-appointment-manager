import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.core.database import Base

# Must match the embedding model's output dimension (e.g. 384 for
# all-MiniLM-L6-v2). Adjust if a different embedding model is chosen.
EMBEDDING_DIM = 384


class VisitEmbedding(Base):
    __tablename__ = "visit_embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIM), nullable=False)
    summary_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    patient = relationship("User")
    appointment = relationship("Appointment")
