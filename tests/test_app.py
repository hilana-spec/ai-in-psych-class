from pathlib import Path

from fastapi.testclient import TestClient

from app.ai import AIService
from app.config import Settings
from app.main import create_app


def make_client(tmp_path: Path):
    settings = Settings(
        app_host="127.0.0.1",
        app_port=8000,
        database_path=tmp_path / "app.db",
        google_api_key=None,
        google_model="gemini-2.5-flash",
    )
    app = create_app(settings)
    return TestClient(app)


class FakeAIService(AIService):
    def __init__(self):
        super().__init__(api_key="test", model="gemini-2.5-flash", http_client=None)

    def draft_note_from_article(self, filename: str, article_text: str):
        from app.models import ArticleDraft

        return ArticleDraft(
            title="Drafted from upload",
            plain_notes="Flag for review",
            authors="Doe; Smith",
            publication_year=2025,
            journal="Journal of Testing",
            doi="10.1000/example",
            citation="Doe & Smith (2025)",
            study_design="Systematic review",
            methods="Uploaded article parsed locally",
            findings="Generated from article text",
            limitations="Needs manual verification",
            body=f"Draft body from {filename}",
            ai_summary="Summary from upload",
            tags=["upload", "draft"],
        )


def test_create_note_and_project_flow(tmp_path):
    client = make_client(tmp_path)
    project = client.post("/api/projects", json={"name": "Depression", "description": "Trials"}).json()
    assert project["name"] == "Depression"

    response = client.post(
        "/api/notes",
        json={
            "project_id": project["id"],
            "title": "Behavioral activation",
            "plain_notes": "Regular note text for a supervision meeting.",
            "authors": "Doe",
            "publication_year": 2023,
            "journal": "JCP",
            "doi": "",
            "citation": "",
            "study_design": "RCT",
            "methods": "Randomized two-arm trial",
            "findings": "Symptoms improved",
            "limitations": "Short follow-up",
            "body": "Promising intervention",
            "attached_text": "",
            "ai_summary": "",
            "tags": ["depression", "behavioral activation"],
        },
    )
    assert response.status_code == 201
    note = response.json()
    assert note["title"] == "Behavioral activation"
    assert note["plain_notes"] == "Regular note text for a supervision meeting."
    assert len(note["tags"]) == 2

    patched = client.patch(f"/api/notes/{note['id']}", json={"ai_summary": "Useful summary"})
    assert patched.status_code == 200
    assert patched.json()["ai_summary"] == "Useful summary"


def test_question_flow_without_matches(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/api/questions", json={"question": "Compare retention findings"})
    assert response.status_code == 200
    assert response.json()["used_note_ids"] == []


def test_duplicate_project_name_returns_friendly_error(tmp_path):
    client = make_client(tmp_path)
    first = client.post("/api/projects", json={"name": "Depression", "description": "Trials"})
    assert first.status_code == 201

    duplicate = client.post("/api/projects", json={"name": " depression ", "description": "Again"})
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "A project with this name already exists."


def test_article_upload_creates_draft_note(tmp_path):
    settings = Settings(
        app_host="127.0.0.1",
        app_port=8000,
        database_path=tmp_path / "app.db",
        google_api_key="test",
        google_model="gemini-2.5-flash",
    )
    app = create_app(settings)
    app.state.ai_service = FakeAIService()
    client = TestClient(app)

    response = client.post(
        "/api/articles/draft",
        files={"article": ("paper.txt", b"Sample article text for drafting.", "text/plain")},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["title"] == "Drafted from upload"
    assert payload["attached_text"] == "Sample article text for drafting."
    assert payload["tags"][0]["name"] == "draft"


def test_can_save_ai_key_from_web_settings(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/api/settings/ai", json={"google_api_key": "gemini-secret"})
    assert response.status_code == 200
    assert response.json() == {"ai_enabled": True}

    settings_file = tmp_path / "local_settings.json"
    assert settings_file.exists()
    assert "gemini-secret" in settings_file.read_text()


def test_dashboard_renders_explicit_note_form_hooks(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/notes",
        json={
            "title": "Hook check",
            "pinned": False,
            "plain_notes": "",
            "authors": "",
            "publication_year": None,
            "journal": "",
            "doi": "",
            "citation": "",
            "study_design": "",
            "methods": "",
            "findings": "",
            "limitations": "",
            "body": "",
            "attached_text": "",
            "ai_summary": "",
            "tags": [],
        },
    )
    assert created.status_code == 201
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    assert 'id="note-id-input"' in body
    assert 'id="note-pinned-input"' in body
    assert 'id="note-title-input"' in body
    assert 'id="save-feedback"' in body
    assert 'id="note-search-input"' in body
    assert 'id="pin-current-note-button"' in body
    assert 'id="dark-mode-toggle"' in body
    assert 'data-open-note-link="true"' in body


def test_pin_note_endpoint_updates_note(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/notes",
        json={
            "title": "Pin me",
            "pinned": False,
            "plain_notes": "",
            "authors": "",
            "publication_year": None,
            "journal": "",
            "doi": "",
            "citation": "",
            "study_design": "",
            "methods": "",
            "findings": "",
            "limitations": "",
            "body": "",
            "attached_text": "",
            "ai_summary": "",
            "tags": [],
        },
    ).json()

    response = client.post(f"/api/notes/{created['id']}/pin", json={"pinned": True})
    assert response.status_code == 200
    assert response.json()["pinned"] is True


def test_pin_note_form_route_redirects_and_persists(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/notes",
        json={
            "title": "Pin from form",
            "pinned": False,
            "plain_notes": "",
            "authors": "",
            "publication_year": None,
            "journal": "",
            "doi": "",
            "citation": "",
            "study_design": "",
            "methods": "",
            "findings": "",
            "limitations": "",
            "body": "",
            "attached_text": "",
            "ai_summary": "",
            "tags": [],
        },
    ).json()

    response = client.post(
        f"/notes/{created['id']}/pin",
        data={"pinned": "true", "redirect_to": f"/?selected_note_id={created['id']}"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/?selected_note_id={created['id']}"

    stored = client.get(f"/api/notes/{created['id']}").json()
    assert stored["pinned"] is True
