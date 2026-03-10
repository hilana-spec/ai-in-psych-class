from __future__ import annotations

import json
from json import JSONDecodeError
from typing import Any, Dict, List, Optional

import httpx

from app.models import AnalyzeNoteResponse, ArticleDraft, QuestionAnswer, ResearchNote, TagSuggestion
from app.prompts import build_article_draft_prompt, build_note_analysis_prompt, build_question_prompt


class AIServiceError(RuntimeError):
    """Raised when AI actions cannot be completed."""


class AIService:
    def __init__(self, api_key: Optional[str], model: str, http_client: Optional[httpx.Client] = None):
        self.api_key = api_key
        self.model = model
        self.http_client = http_client or httpx.Client(timeout=30.0)

    def is_enabled(self) -> bool:
        return bool(self.api_key)

    def set_api_key(self, api_key: Optional[str]) -> None:
        self.api_key = api_key

    def analyze_note(self, note: ResearchNote) -> AnalyzeNoteResponse:
        if not self.api_key:
            raise AIServiceError("GOOGLE_API_KEY is not configured.")
        prompt = build_note_analysis_prompt(
            {
                "title": note.title,
                "plain_notes": note.plain_notes,
                "citation": note.citation,
                "study_design": note.study_design,
                "methods": note.methods,
                "findings": note.findings,
                "limitations": note.limitations,
                "body": note.body,
                "attached_text": note.attached_text[:8000],
            }
        )
        payload = self._generate_json(prompt)
        suggestions = [TagSuggestion.model_validate(item) for item in payload.get("suggestions", [])]
        return AnalyzeNoteResponse(
            summary=str(payload.get("summary", "")).strip(),
            suggestions=suggestions,
            stored_summary=False,
        )

    def answer_question(self, question: str, contexts: List[Dict], used_note_ids: List[int]) -> QuestionAnswer:
        if not self.api_key:
            raise AIServiceError("GOOGLE_API_KEY is not configured.")
        prompt = build_question_prompt(question, contexts)
        payload = self._generate_json(prompt)
        sources = payload.get("sources", [])
        if not isinstance(sources, list):
            sources = []
        return QuestionAnswer(
            answer=str(payload.get("answer", "")).strip(),
            sources=[str(source) for source in sources],
            used_note_ids=used_note_ids,
        )

    def draft_note_from_article(self, filename: str, article_text: str) -> ArticleDraft:
        if not self.api_key:
            raise AIServiceError("GOOGLE_API_KEY is not configured.")
        prompt = build_article_draft_prompt(filename, article_text[:30000])
        payload = self._generate_json(prompt)
        return ArticleDraft.model_validate(self._normalize_article_draft_payload(payload, filename))

    def _generate_json(self, prompt: str) -> Dict:
        response = self.http_client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            params={"key": self.api_key},
            json={
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": prompt}],
                    }
                ],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json",
                },
            },
        )
        response.raise_for_status()
        data = response.json()
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise AIServiceError("Model response did not contain generated text.") from exc
        try:
            return json.loads(text)
        except JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise AIServiceError("Model returned invalid JSON.")
            try:
                return json.loads(text[start : end + 1])
            except JSONDecodeError as exc:
                raise AIServiceError("Model returned malformed JSON.") from exc

    def _normalize_article_draft_payload(self, payload: Dict[str, Any], filename: str) -> Dict[str, Any]:
        normalized: Dict[str, Any] = {
            "title": self._coerce_string(payload.get("title")) or self._filename_to_title(filename),
            "plain_notes": self._coerce_string(payload.get("plain_notes")),
            "authors": self._coerce_string(payload.get("authors")),
            "publication_year": self._coerce_year(payload.get("publication_year")),
            "journal": self._coerce_string(payload.get("journal")),
            "doi": self._coerce_string(payload.get("doi")),
            "citation": self._coerce_string(payload.get("citation")),
            "study_design": self._coerce_string(payload.get("study_design")),
            "methods": self._coerce_string(payload.get("methods")),
            "findings": self._coerce_string(payload.get("findings")),
            "limitations": self._coerce_string(payload.get("limitations")),
            "body": self._coerce_string(payload.get("body")),
            "ai_summary": self._coerce_string(payload.get("ai_summary")),
            "tags": self._coerce_tags(payload.get("tags")),
        }
        return normalized

    def _coerce_string(self, value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, dict):
            if "text" in value:
                return str(value["text"]).strip()
            return ""
        if isinstance(value, list):
            return ", ".join(str(item).strip() for item in value if str(item).strip())
        return str(value).strip()

    def _coerce_year(self, value: Any) -> Optional[int]:
        if value in (None, ""):
            return None
        try:
            year = int(str(value).strip())
        except (TypeError, ValueError):
            return None
        return year if 1000 <= year <= 3000 else None

    def _coerce_tags(self, value: Any) -> List[str]:
        if value is None:
            return []
        raw_items: List[Any]
        if isinstance(value, str):
            raw_items = [part.strip() for part in value.split(",")]
        elif isinstance(value, list):
            raw_items = value
        else:
            raw_items = [value]

        tags: List[str] = []
        for item in raw_items:
            if isinstance(item, dict):
                candidate = item.get("name") or item.get("tag") or item.get("label") or item.get("text")
            else:
                candidate = item
            cleaned = str(candidate).strip() if candidate is not None else ""
            if cleaned:
                tags.append(cleaned)
        seen = set()
        deduped = []
        for tag in tags:
            key = tag.lower()
            if key not in seen:
                seen.add(key)
                deduped.append(tag)
        return deduped

    def _filename_to_title(self, filename: str) -> str:
        stem = filename.rsplit(".", 1)[0]
        cleaned = " ".join(part for part in stem.replace("_", " ").replace("-", " ").split() if part)
        return cleaned.title() if cleaned else "Untitled article note"
