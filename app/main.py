from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.ai import AIService, AIServiceError
from app.article_ingest import ArticleIngestError, extract_article_text
from app.config import Settings, get_settings
from app.db import connect, init_db
from app.local_settings import LocalSettingsStore
from app.models import (
    AISettingsStatus,
    AISettingsUpdate,
    AnalyzeNoteResponse,
    DashboardData,
    PinNoteRequest,
    Project,
    ProjectCreate,
    QuestionAnswer,
    QuestionRequest,
    ResearchNote,
    ResearchNoteCreate,
    ResearchNoteUpdate,
)
from app.repository import DuplicateProjectNameError, Repository


BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    app = FastAPI(title="Local Research Notes App")
    resolved_settings = settings or get_settings()
    conn = connect(resolved_settings.database_path)
    init_db(conn)
    repository = Repository(conn)
    local_settings = LocalSettingsStore(resolved_settings.database_path.parent / "local_settings.json")
    runtime_api_key = local_settings.get_google_api_key() or resolved_settings.google_api_key
    ai_service = AIService(runtime_api_key, resolved_settings.google_model)
    templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    app.state.settings = resolved_settings
    app.state.repository = repository
    app.state.ai_service = ai_service
    app.state.templates = templates
    app.state.local_settings = local_settings

    def get_repository() -> Repository:
        return app.state.repository

    def get_ai_service() -> AIService:
        return app.state.ai_service

    def get_local_settings() -> LocalSettingsStore:
        return app.state.local_settings

    @app.get("/", response_class=HTMLResponse)
    def dashboard(
        request: Request,
        selected_note_id: Optional[int] = Query(default=None),
        project_id: Optional[int] = Query(default=None),
        tag: Optional[str] = Query(default=None),
        study_design: Optional[str] = Query(default=None),
        sort: str = Query(default="updated_desc"),
        repo: Repository = Depends(get_repository),
    ) -> HTMLResponse:
        notes = repo.list_notes(project_id=project_id, tag=tag, study_design=study_design, sort=sort)
        selected_note = None
        if selected_note_id is not None:
            try:
                selected_note = repo.get_note(selected_note_id)
            except KeyError:
                selected_note = None
        elif notes:
            selected_note = repo.get_note(notes[0].id)
        dashboard_data = DashboardData(
            projects=repo.list_projects(),
            notes=notes,
            selected_note=selected_note,
            all_tags=repo.list_tags(),
        )
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "data": dashboard_data.model_dump(mode="json"),
                "filters": {
                    "project_id": project_id,
                    "tag": tag or "",
                    "study_design": study_design or "",
                    "sort": sort,
                },
                "ai_enabled": get_ai_service().is_enabled(),
            },
        )

    @app.get("/api/settings/ai", response_model=AISettingsStatus)
    def get_ai_settings(service: AIService = Depends(get_ai_service)) -> AISettingsStatus:
        return AISettingsStatus(ai_enabled=service.is_enabled())

    @app.post("/api/settings/ai", response_model=AISettingsStatus)
    def update_ai_settings(
        payload: AISettingsUpdate,
        service: AIService = Depends(get_ai_service),
        store: LocalSettingsStore = Depends(get_local_settings),
    ) -> AISettingsStatus:
        cleaned_key = payload.google_api_key.strip()
        store.save({"google_api_key": cleaned_key})
        service.set_api_key(cleaned_key)
        return AISettingsStatus(ai_enabled=service.is_enabled())

    @app.get("/api/projects", response_model=list[Project])
    def list_projects(repo: Repository = Depends(get_repository)) -> list[Project]:
        return repo.list_projects()

    @app.post("/api/projects", response_model=Project, status_code=201)
    def create_project(payload: ProjectCreate, repo: Repository = Depends(get_repository)) -> Project:
        try:
            return repo.create_project(payload)
        except DuplicateProjectNameError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/notes", response_model=list[ResearchNote])
    def list_full_notes(repo: Repository = Depends(get_repository)) -> list[ResearchNote]:
        return [repo.get_note(item.id) for item in repo.list_notes()]

    @app.post("/api/notes", response_model=ResearchNote, status_code=201)
    def create_note(payload: ResearchNoteCreate, repo: Repository = Depends(get_repository)) -> ResearchNote:
        try:
            return repo.create_note(payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/articles/draft", response_model=ResearchNote, status_code=201)
    async def draft_note_from_article(
        article: UploadFile = File(...),
        project_id: Optional[int] = Form(default=None),
        repo: Repository = Depends(get_repository),
        service: AIService = Depends(get_ai_service),
    ) -> ResearchNote:
        try:
            content = await article.read()
            extracted_text = extract_article_text(article.filename or "article", content)
            draft = service.draft_note_from_article(article.filename or "article", extracted_text)
            note = repo.create_note(
                ResearchNoteCreate(
                    project_id=project_id,
                    title=draft.title or "Untitled article note",
                    plain_notes=draft.plain_notes,
                    authors=draft.authors,
                    publication_year=draft.publication_year,
                    journal=draft.journal,
                    doi=draft.doi,
                    citation=draft.citation,
                    study_design=draft.study_design,
                    methods=draft.methods,
                    findings=draft.findings,
                    limitations=draft.limitations,
                    body=draft.body,
                    attached_text=extracted_text,
                    ai_summary=draft.ai_summary,
                    tags=draft.tags,
                )
            )
            return note
        except ArticleIngestError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except AIServiceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/notes/{note_id}", response_model=ResearchNote)
    def get_note(note_id: int, repo: Repository = Depends(get_repository)) -> ResearchNote:
        try:
            return repo.get_note(note_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.patch("/api/notes/{note_id}", response_model=ResearchNote)
    def update_note(
        note_id: int,
        payload: ResearchNoteUpdate,
        repo: Repository = Depends(get_repository),
    ) -> ResearchNote:
        try:
            return repo.update_note(note_id, payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/notes/{note_id}", status_code=204)
    def delete_note(note_id: int, repo: Repository = Depends(get_repository)) -> None:
        try:
            repo.delete_note(note_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/notes/{note_id}/pin", response_model=ResearchNote)
    def pin_note(
        note_id: int,
        payload: PinNoteRequest,
        repo: Repository = Depends(get_repository),
    ) -> ResearchNote:
        try:
            return repo.set_note_pinned(note_id, payload.pinned)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/notes/{note_id}/pin")
    def pin_note_from_form(
        note_id: int,
        pinned: bool = Form(...),
        redirect_to: str = Form(default="/"),
        repo: Repository = Depends(get_repository),
    ) -> RedirectResponse:
        try:
            repo.set_note_pinned(note_id, pinned)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return RedirectResponse(url=redirect_to, status_code=303)

    @app.post("/api/notes/{note_id}/analyze", response_model=AnalyzeNoteResponse)
    def analyze_note(
        note_id: int,
        repo: Repository = Depends(get_repository),
        service: AIService = Depends(get_ai_service),
    ) -> AnalyzeNoteResponse:
        try:
            note = repo.get_note(note_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        try:
            response = service.analyze_note(note)
        except AIServiceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if response.summary:
            repo.store_ai_summary(note_id, response.summary)
            response.stored_summary = True
        return response

    @app.post("/api/questions", response_model=QuestionAnswer)
    def answer_question(
        payload: QuestionRequest,
        repo: Repository = Depends(get_repository),
        service: AIService = Depends(get_ai_service),
    ) -> QuestionAnswer:
        contexts = repo.search_notes(payload.question, project_id=payload.project_id, limit=payload.limit)
        if not contexts:
            return QuestionAnswer(
                answer="No matching notes were found for that question.",
                sources=[],
                used_note_ids=[],
            )
        used_note_ids = [item["id"] for item in contexts]
        prompt_contexts = [
            {
                "id": item["id"],
                "title": item["title"],
                "plain_notes": item["plain_notes"],
                "body": item["body"],
                "findings": item["findings"],
                "limitations": item["limitations"],
                "attached_text": item["attached_text"][:4000],
            }
            for item in contexts
        ]
        try:
            answer = service.answer_question(payload.question, prompt_contexts, used_note_ids)
        except AIServiceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        repo.store_qa_history(payload.question, answer.answer, answer.used_note_ids, payload.project_id)
        return answer

    return app


app = create_app()
