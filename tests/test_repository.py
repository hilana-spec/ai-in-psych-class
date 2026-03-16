from app.db import connect, init_db
from app.models import ProjectCreate, ResearchNoteCreate, ResearchNoteUpdate
from app.repository import Repository


def make_repo(tmp_path):
    conn = connect(tmp_path / "test.db")
    init_db(conn)
    return Repository(conn)


def test_note_crud_and_tag_deduplication(tmp_path):
    repo = make_repo(tmp_path)
    project = repo.create_project(ProjectCreate(name="Psychotherapy", description="CBT notes"))
    note = repo.create_note(
        ResearchNoteCreate(
            project_id=project.id,
            title="CBT trial",
            plain_notes="Quick plain note about therapy planning.",
            study_design="RCT",
            findings="Reduced anxiety symptoms",
            body="Strong adherence protocol.",
            tags=["CBT", "cbt", "anxiety"],
        )
    )
    assert [tag.name.lower() for tag in note.tags] == ["anxiety", "cbt"]

    updated = repo.update_note(
        note.id,
        ResearchNoteUpdate(
            title="Updated CBT trial",
            tags=["intervention", "Anxiety"],
        ),
    )
    assert updated.title == "Updated CBT trial"
    assert updated.plain_notes == "Quick plain note about therapy planning."
    assert [tag.name.lower() for tag in updated.tags] == ["anxiety", "intervention"]

    listed = repo.list_notes(project_id=project.id, sort="title_asc")
    assert listed[0].title == "Updated CBT trial"


def test_fts_search_and_delete(tmp_path):
    repo = make_repo(tmp_path)
    first = repo.create_note(
        ResearchNoteCreate(
            title="Mindfulness cohort",
            plain_notes="General notes about retention and engagement.",
            study_design="Cohort",
            findings="Mindfulness improved retention",
            body="Observed over six months",
            attached_text="Retention outcomes were strongest in the intervention arm.",
            tags=[],
        )
    )
    repo.create_note(
        ResearchNoteCreate(
            title="Sleep survey",
            findings="Sleep quality was unrelated to retention",
            body="Cross-sectional design",
            tags=[],
        )
    )
    results = repo.search_notes("engagement intervention", limit=5)
    assert results[0]["id"] == first.id

    repo.delete_note(first.id)
    assert repo.search_notes("mindfulness", limit=5) == []


def test_pinned_notes_sort_first_and_can_toggle(tmp_path):
    repo = make_repo(tmp_path)
    first = repo.create_note(ResearchNoteCreate(title="First note", tags=[]))
    second = repo.create_note(ResearchNoteCreate(title="Second note", tags=[]))

    pinned = repo.set_note_pinned(second.id, True)
    assert pinned.pinned is True

    listed = repo.list_notes(sort="updated_desc")
    assert listed[0].id == second.id
    assert listed[0].pinned is True

    unpinned = repo.set_note_pinned(second.id, False)
    assert unpinned.pinned is False
