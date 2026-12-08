from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class UserOut(BaseModel):
    user_id: str
    email: str
    phone_number: Optional[str] = None
    username: Optional[str] = None
    display_name: Optional[str] = None
    preferred_language: str = "en"
    theme_preference: str = "light"
    created_at: datetime

    model_config = {"from_attributes": True}


class EmailValidationRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)


class SettingsOut(BaseModel):
    preferred_language: str
    theme_preference: str
    username: Optional[str] = None
    display_name: Optional[str] = None
    llm_provider: str
    llm_model: str
    llm_configured: bool
    firebase_configured: bool


class SettingsUpdate(BaseModel):
    preferred_language: Optional[str] = Field(default=None, max_length=20)
    theme_preference: Optional[str] = Field(default=None, pattern="^(light|dark|system)$")
    username: Optional[str] = Field(default=None, min_length=3, max_length=50)
    display_name: Optional[str] = Field(default=None, max_length=120)


class PhaseCreate(BaseModel):
    phase_name: str = Field(..., min_length=1, max_length=160)
    phase_order: int = Field(default=1, ge=1)
    phase_date: Optional[datetime] = None


class PhaseOut(BaseModel):
    phase_id: str
    event_id: str
    phase_name: str
    phase_order: int
    phase_date: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    event_type: str = Field(default="Workshop", max_length=80)
    event_date: Optional[datetime] = None
    initial_phase_name: Optional[str] = Field(default=None, max_length=160)


class EventOut(BaseModel):
    event_id: str
    organization_id: str
    title: str
    description: Optional[str] = None
    event_type: str
    event_date: Optional[datetime] = None
    created_at: datetime
    phases: List[PhaseOut] = []

    model_config = {"from_attributes": True}


class ColumnMapping(BaseModel):
    response_column: str = Field(..., min_length=1)
    question_column: Optional[str] = None
    participant_name_column: Optional[str] = None
    participant_email_column: Optional[str] = None
    participant_id_column: Optional[str] = None
    language_column: Optional[str] = None
    date_column: Optional[str] = None
    deduplicate_exact: bool = True


class UploadOut(BaseModel):
    upload_id: str
    user_id: str
    event_id: str
    phase_id: Optional[str] = None
    filename: str
    file_type: str
    file_size_bytes: int
    file_hash: str
    processing_status: str
    progress_message: Optional[str] = None
    error_message: Optional[str] = None
    detected_columns: Optional[List[str]] = None
    column_mapping: Optional[Dict[str, Any]] = None
    row_count: int
    valid_count: int
    invalid_count: int
    duplicate_count: int
    upload_date: datetime
    is_duplicate_file: bool = False
    event_title: Optional[str] = None
    phase_name: Optional[str] = None
    latest_analysis_id: Optional[str] = None

    model_config = {"from_attributes": True}


class UploadPreviewOut(BaseModel):
    upload: UploadOut
    columns: List[str]
    suggested_mapping: Dict[str, Any]
    mapping_ambiguous: bool
    preview_rows: List[Dict[str, Any]]
    total_rows: int


class RunAnalysisRequest(BaseModel):
    target_language: str = Field(default="en", max_length=20)
    num_themes: Optional[int] = Field(default=None, ge=2, le=15)


class ThemeRenameRequest(BaseModel):
    old_name: str
    new_name: str = Field(..., min_length=2, max_length=180)


class ThemeMergeRequest(BaseModel):
    source_themes: List[str] = Field(..., min_length=2)
    target_name: str = Field(..., min_length=2, max_length=180)


class ComparisonCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    comparison_type: str = Field(default="events", pattern="^(events|phases)$")
    motive: str = Field(..., min_length=5, max_length=1500)
    analysis_ids: List[str] = Field(..., min_length=2, max_length=10)


class ReportCreateRequest(BaseModel):
    language: str = Field(default="en", max_length=20)
    comparison_id: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    scope: str = Field(default="current", pattern="^(current|selected|all)$")
    analysis_ids: List[str] = []
    language: str = Field(default="en", max_length=20)


class ChatMessageOut(BaseModel):
    chat_id: str
    message: str
    response: str
    sources: Optional[List[Dict[str, Any]]] = None
    report_context: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}
