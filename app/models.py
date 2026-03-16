from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""


class Project(ProjectCreate):
    id: int
    created_at: datetime
    updated_at: datetime


class Tag(BaseModel):
    id: int
    name: str
    normalized_name: str


class TagSuggestion(BaseModel):
    name: str
    reason: str = ""
    confidence: float = 0.5


class ResearchNoteBase(BaseModel):
    project_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=255)
    pinned: bool = False
    plain_notes: str = ""
    authors: str = ""
    publication_year: Optional[int] = None
    journal: str = ""
    doi: str = ""
    citation: str = ""
    study_design: str = ""
    methods: str = ""
    findings: str = ""
    limitations: str = ""
    body: str = ""
    attached_text: str = ""
    ai_summary: str = ""


class ResearchNoteCreate(ResearchNoteBase):
    tags: List[str] = Field(default_factory=list)


class ResearchNoteUpdate(BaseModel):
    project_id: Optional[int] = None
    title: Optional[str] = None
    pinned: Optional[bool] = None
    plain_notes: Optional[str] = None
    authors: Optional[str] = None
    publication_year: Optional[int] = None
    journal: Optional[str] = None
    doi: Optional[str] = None
    citation: Optional[str] = None
    study_design: Optional[str] = None
    methods: Optional[str] = None
    findings: Optional[str] = None
    limitations: Optional[str] = None
    body: Optional[str] = None
    attached_text: Optional[str] = None
    ai_summary: Optional[str] = None
    tags: Optional[List[str]] = None


class ResearchNote(ResearchNoteBase):
    id: int
    tags: List[Tag] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class NoteListItem(BaseModel):
    id: int
    title: str
    pinned: bool = False
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    study_design: str = ""
    publication_year: Optional[int] = None
    updated_at: datetime
    tags: List[str] = Field(default_factory=list)


class AnalyzeNoteResponse(BaseModel):
    summary: str
    suggestions: List[TagSuggestion]
    stored_summary: bool


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)
    project_id: Optional[int] = None
    limit: int = Field(default=5, ge=1, le=10)


class QuestionAnswer(BaseModel):
    answer: str
    sources: List[str]
    used_note_ids: List[int]


class DashboardData(BaseModel):
    projects: List[Project]
    notes: List[NoteListItem]
    selected_note: Optional[ResearchNote]
    all_tags: List[str]


class ArticleDraft(BaseModel):
    title: str = "Untitled article note"
    plain_notes: str = ""
    authors: str = ""
    publication_year: Optional[int] = None
    journal: str = ""
    doi: str = ""
    citation: str = ""
    study_design: str = ""
    methods: str = ""
    findings: str = ""
    limitations: str = ""
    body: str = ""
    ai_summary: str = ""
    tags: List[str] = Field(default_factory=list)


class AISettingsUpdate(BaseModel):
    google_api_key: str = Field(min_length=1)


class AISettingsStatus(BaseModel):
    ai_enabled: bool


class PinNoteRequest(BaseModel):
    pinned: bool
