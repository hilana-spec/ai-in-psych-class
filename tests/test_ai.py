import httpx

from app.ai import AIService, AIServiceError
from app.models import ArticleDraft, ResearchNote, TagSuggestion


class DummyClient:
    def __init__(self, payload):
        self.payload = payload

    def post(self, *args, **kwargs):
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": self.payload,
                                }
                            ]
                        }
                    }
                ]
            },
            request=httpx.Request("POST", "https://example.com"),
        )


def make_note():
    return ResearchNote(
        id=1,
        project_id=None,
        title="Study note",
        authors="",
        publication_year=2024,
        journal="",
        doi="",
        citation="",
        study_design="RCT",
        methods="Structured trial",
        findings="Improved treatment response",
        limitations="Small sample",
        body="Detailed notes",
        attached_text="",
        ai_summary="",
        tags=[],
        created_at="2024-01-01T00:00:00",
        updated_at="2024-01-01T00:00:00",
    )


def test_analyze_note_parses_json():
    service = AIService(
        api_key="secret",
        model="gemini-2.5-flash",
        http_client=DummyClient(
            '{"summary":"Concise summary","suggestions":[{"name":"RCT","reason":"Design","confidence":0.9}]}'
        ),
    )
    response = service.analyze_note(make_note())
    assert response.summary == "Concise summary"
    assert response.suggestions == [TagSuggestion(name="RCT", reason="Design", confidence=0.9)]


def test_answer_question_raises_without_key():
    service = AIService(api_key=None, model="gemini-2.5-flash", http_client=DummyClient("{}"))
    try:
        service.answer_question("What changed?", [], [])
    except AIServiceError as exc:
        assert "GOOGLE_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected AIServiceError")


def test_draft_note_from_article_parses_json():
    service = AIService(
        api_key="secret",
        model="gemini-2.5-flash",
        http_client=DummyClient(
            '{"title":"Uploaded paper","plain_notes":"Interesting follow-up","authors":"Doe","publication_year":2024,"journal":"JCP","doi":"10.1000/test","citation":"Doe (2024)","study_design":"RCT","methods":"Two-arm trial","findings":"Improved outcomes","limitations":"Small sample","body":"Drafted body","ai_summary":"Short summary","tags":["cbt","trial"]}'
        ),
    )
    response = service.draft_note_from_article("paper.pdf", "article text")
    assert response == ArticleDraft(
        title="Uploaded paper",
        plain_notes="Interesting follow-up",
        authors="Doe",
        publication_year=2024,
        journal="JCP",
        doi="10.1000/test",
        citation="Doe (2024)",
        study_design="RCT",
        methods="Two-arm trial",
        findings="Improved outcomes",
        limitations="Small sample",
        body="Drafted body",
        ai_summary="Short summary",
        tags=["cbt", "trial"],
    )


def test_draft_note_from_article_normalizes_loose_model_output():
    service = AIService(
        api_key="secret",
        model="gemini-2.5-flash",
        http_client=DummyClient(
            '{"title":"","publication_year":"2024","methods":["Step 1","Step 2"],"findings":{"text":"Main outcome"},"tags":[{"name":"CBT"},{"label":"Trial"}]}'
        ),
    )
    response = service.draft_note_from_article("sample_paper.pdf", "article text")
    assert response.title == "Sample Paper"
    assert response.publication_year == 2024
    assert response.methods == "Step 1, Step 2"
    assert response.findings == "Main outcome"
    assert response.tags == ["CBT", "Trial"]
