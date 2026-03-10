from app.article_ingest import ArticleIngestError, extract_article_text


def test_extract_plain_text_article():
    text = extract_article_text("paper.txt", b"Hello article")
    assert text == "Hello article"


def test_reject_unsupported_article_type():
    try:
        extract_article_text("paper.docx", b"bad")
    except ArticleIngestError as exc:
        assert "Unsupported file type" in str(exc)
    else:
        raise AssertionError("Expected ArticleIngestError")
