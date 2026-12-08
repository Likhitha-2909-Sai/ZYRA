import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id = Column(String(36), primary_key=True, default=_uuid)
    firebase_uid = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone_number = Column(String(30), unique=True, nullable=True, index=True)
    username = Column(String(80), unique=True, nullable=True, index=True)
    display_name = Column(String(120), nullable=True)
    preferred_language = Column(String(20), default="en", nullable=False)
    theme_preference = Column(String(20), default="light", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    organizations = relationship("Organization", back_populates="owner", cascade="all, delete-orphan")
    uploads = relationship("Upload", back_populates="user", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    comparisons = relationship("Comparison", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")
    chat_history = relationship("ChatHistory", back_populates="user", cascade="all, delete-orphan")


class Organization(Base):
    __tablename__ = "organizations"

    organization_id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(200), nullable=False)
    owner_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    owner = relationship("User", back_populates="organizations")
    events = relationship("Event", back_populates="organization", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "events"

    event_id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    event_type = Column(String(80), default="Workshop", nullable=False)
    event_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    organization = relationship("Organization", back_populates="events")
    phases = relationship("Phase", back_populates="event", cascade="all, delete-orphan", order_by="Phase.phase_order")
    uploads = relationship("Upload", back_populates="event", cascade="all, delete-orphan")


class Phase(Base):
    __tablename__ = "phases"

    phase_id = Column(String(36), primary_key=True, default=_uuid)
    event_id = Column(String(36), ForeignKey("events.event_id", ondelete="CASCADE"), nullable=False, index=True)
    phase_name = Column(String(160), nullable=False)
    phase_order = Column(Integer, default=1, nullable=False)
    phase_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    event = relationship("Event", back_populates="phases")
    uploads = relationship("Upload", back_populates="phase")


class Upload(Base):
    __tablename__ = "uploads"

    upload_id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    event_id = Column(String(36), ForeignKey("events.event_id", ondelete="CASCADE"), nullable=False, index=True)
    phase_id = Column(String(36), ForeignKey("phases.phase_id", ondelete="SET NULL"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)
    file_type = Column(String(20), nullable=False)
    file_size_bytes = Column(Integer, default=0, nullable=False)
    column_mapping = Column(JSON, nullable=True)
    detected_columns = Column(JSON, nullable=True)
    upload_date = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    processing_status = Column(String(40), default="uploaded", nullable=False, index=True)
    progress_message = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)
    row_count = Column(Integer, default=0, nullable=False)
    valid_count = Column(Integer, default=0, nullable=False)
    invalid_count = Column(Integer, default=0, nullable=False)
    duplicate_count = Column(Integer, default=0, nullable=False)

    user = relationship("User", back_populates="uploads")
    event = relationship("Event", back_populates="uploads")
    phase = relationship("Phase", back_populates="uploads")
    feedback_items = relationship("Feedback", back_populates="upload", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="upload", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    feedback_id = Column(String(36), primary_key=True, default=_uuid)
    upload_id = Column(String(36), ForeignKey("uploads.upload_id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=True)
    original_response = Column(Text, nullable=False)
    normalized_response = Column(Text, nullable=True)
    translated_response = Column(Text, nullable=True)
    participant_id = Column(String(120), nullable=True)
    participant_name = Column(String(160), nullable=True)
    participant_email = Column(String(255), nullable=True)
    language = Column(String(20), default="en", nullable=False, index=True)
    is_duplicate = Column(Boolean, default=False, nullable=False)
    is_valid = Column(Boolean, default=True, nullable=False)
    response_date = Column(DateTime(timezone=True), nullable=True)
    overall_sentiment = Column(String(20), nullable=True, index=True)
    sentiment_confidence = Column(Float, nullable=True)
    aspect_sentiments = Column(JSON, nullable=True)
    assigned_theme = Column(String(160), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    upload = relationship("Upload", back_populates="feedback_items")

    __table_args__ = (
        Index("ix_feedback_upload_valid", "upload_id", "is_valid"),
    )


class Analysis(Base):
    __tablename__ = "analysis"

    analysis_id = Column(String(36), primary_key=True, default=_uuid)
    upload_id = Column(String(36), ForeignKey("uploads.upload_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    overall_summary = Column(Text, nullable=True)
    sentiment_results = Column(JSON, nullable=True)
    theme_results = Column(JSON, nullable=True)
    aspect_results = Column(JSON, nullable=True)
    complaint_results = Column(JSON, nullable=True)
    highlight_results = Column(JSON, nullable=True)
    suggestion_results = Column(JSON, nullable=True)
    keyword_results = Column(JSON, nullable=True)
    temporal_results = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    language_distribution = Column(JSON, nullable=True)
    target_language = Column(String(20), default="en", nullable=False)
    llm_provider = Column(String(60), nullable=True)
    llm_model = Column(String(120), nullable=True)
    analysis_limitations = Column(Text, nullable=True)
    status = Column(String(40), default="completed", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    upload = relationship("Upload", back_populates="analyses")
    user = relationship("User", back_populates="analyses")
    themes = relationship("ThemeDetail", back_populates="analysis", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="analysis", cascade="all, delete-orphan")


class ThemeDetail(Base):
    __tablename__ = "theme_details"

    theme_id = Column(String(36), primary_key=True, default=_uuid)
    analysis_id = Column(String(36), ForeignKey("analysis.analysis_id", ondelete="CASCADE"), nullable=False, index=True)
    theme_name = Column(String(180), nullable=False)
    description = Column(Text, nullable=True)
    frequency = Column(Integer, default=0, nullable=False)
    percentage = Column(Float, default=0.0, nullable=False)
    sentiment_distribution = Column(JSON, nullable=False)
    representative_feedback = Column(JSON, nullable=True)
    main_insights = Column(JSON, nullable=True)

    analysis = relationship("Analysis", back_populates="themes")


class Comparison(Base):
    __tablename__ = "comparisons"

    comparison_id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    comparison_type = Column(String(40), default="events", nullable=False)
    motive = Column(Text, nullable=True)
    event_ids = Column(JSON, nullable=False)
    analysis_ids = Column(JSON, nullable=False)
    comparison_results = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="comparisons")
    reports = relationship("Report", back_populates="comparison", cascade="all, delete-orphan")


class Report(Base):
    __tablename__ = "reports"

    report_id = Column(String(36), primary_key=True, default=_uuid)
    analysis_id = Column(String(36), ForeignKey("analysis.analysis_id", ondelete="CASCADE"), nullable=True, index=True)
    comparison_id = Column(
        String(36), ForeignKey("comparisons.comparison_id", ondelete="CASCADE"), nullable=True, index=True
    )
    user_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(40), default="analysis", nullable=False)
    language = Column(String(20), default="en", nullable=False)
    report_path = Column(String(512), nullable=False)
    generated_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    analysis = relationship("Analysis", back_populates="reports")
    comparison = relationship("Comparison", back_populates="reports")
    user = relationship("User", back_populates="reports")


class ChatHistory(Base):
    __tablename__ = "chat_history"

    chat_id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    report_context = Column(JSON, nullable=True)
    message = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="chat_history")
