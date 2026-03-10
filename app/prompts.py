from __future__ import annotations

from textwrap import dedent
from typing import Dict, List


def build_note_analysis_prompt(note_payload: Dict) -> str:
    return dedent(
        f"""
        You organize academic research notes.
        Analyze the note below and return JSON with this exact shape:
        {{
          "summary": "short paragraph",
          "suggestions": [
            {{"name": "tag", "reason": "why it applies", "confidence": 0.0}}
          ]
        }}

        Keep suggestions concise, specific, and useful for organizing research notes.
        Confidence must be a number between 0 and 1.

        Note:
        {note_payload}
        """
    ).strip()


def build_question_prompt(question: str, contexts: List[Dict]) -> str:
    return dedent(
        f"""
        Answer the question using only the provided research notes.
        If the notes do not contain enough information, say that clearly.
        Cite note titles inline in brackets when you use them.

        Question:
        {question}

        Context notes:
        {contexts}

        Return JSON with this exact shape:
        {{
          "answer": "response grounded in the notes",
          "sources": ["Note title 1", "Note title 2"]
        }}
        """
    ).strip()


def build_article_draft_prompt(filename: str, article_text: str) -> str:
    return dedent(
        f"""
        You are drafting a structured research note from an uploaded article.
        Read the article text and return JSON with this exact shape:
        {{
          "title": "note title",
          "plain_notes": "short scratchpad style observations",
          "authors": "author list if available",
          "publication_year": 2024,
          "journal": "journal name if available",
          "doi": "doi if available",
          "citation": "short citation if available",
          "study_design": "study design if inferable",
          "methods": "brief methods summary",
          "findings": "brief findings summary",
          "limitations": "brief limitations summary",
          "body": "concise synthesized note body",
          "ai_summary": "2-4 sentence summary",
          "tags": ["tag1", "tag2"]
        }}

        Rules:
        - Use only information present in the text or directly inferable from it.
        - If a field is unknown, use an empty string or null for publication_year.
        - Keep tags short and useful for organizing research notes.
        - body should be well-written but concise.

        File name:
        {filename}

        Article text:
        {article_text}
        """
    ).strip()
