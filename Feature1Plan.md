# Feature 1 Plan: Pin / Favorite Notes

## Overview
Add a `pinned` state to notes so users can mark important notes and keep them at the top of the Saved Notes list. The feature should work for both pinning and unpinning, persist in the database, and apply consistently across note creation, editing, filtering, and sorting.

---

## 1. UI Changes

### Notes list
Add a visible pin control to each note card in the Saved Notes list.

Changes:
- Add a pin icon or `Pin` / `Unpin` button on each note card in the Saved Notes sidebar.
- Show pinned notes with a distinct visual treatment:
  - pin icon filled or highlighted
  - optional `Pinned` badge
- Keep the existing note card clickable for opening the note.
- Ensure the pin control does not trigger note navigation when clicked.

Implementation details:
- In the note list template, add a small button inside each note card.
- The button should:
  - call a frontend handler
  - toggle pinned state for that note
  - update the UI without requiring a full manual refresh

### Editor area
Optionally show pinned status in the editor header for the currently open note.

Changes:
- Add a pin toggle near `Save note` / `Delete`.
- Keep the same behavior as the note-list pin toggle.

### Visual styling
Add styles for:
- pinned icon/button
- pinned badge
- pinned note card emphasis
- hover/focus states

Files:
- `templates/index.html`
- `static/styles.css`
- `static/app.js`

---

## 2. Data Structure Changes

### Database
Add a persistent `pinned` field to notes.

Changes:
- Add `pinned INTEGER NOT NULL DEFAULT 0` to the `notes` table.
- Add a migration path for existing databases:
  - check whether `pinned` exists
  - if not, `ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0`

### Models
Add `pinned` to note models.

Changes:
- `ResearchNoteBase`
- `ResearchNoteCreate`
- `ResearchNoteUpdate`
- `ResearchNote`
- `NoteListItem`

Recommended type:
- `bool` in Python models
- stored as `0/1` in SQLite

Files:
- `app/db.py`
- `app/models.py`

---

## 3. Functions Required To Pin And Unpin Notes

### Repository layer
Add note pinning helpers.

Functions:
- `set_note_pinned(note_id: int, pinned: bool) -> ResearchNote`
- optional convenience wrappers:
  - `pin_note(note_id: int) -> ResearchNote`
  - `unpin_note(note_id: int) -> ResearchNote`

Behavior:
- update `notes.pinned`
- update `updated_at`
- return the updated note
- raise `KeyError` if note does not exist

### API layer
Expose a lightweight toggle endpoint.

Recommended route:
- `POST /api/notes/{note_id}/pin`

Request body:
```json
{
  "pinned": true
}
```

Response:
- updated `ResearchNote`

Alternative:
- use `PATCH /api/notes/{note_id}` with `{"pinned": true}`
- but a dedicated pin endpoint is simpler for frontend intent

### Frontend functions
Add a toggle handler.

Functions:
- `togglePinned(noteId, nextPinnedState)`
- update the pin button UI
- reload or rerender the notes list view after success

Behavior:
- call the API
- preserve current filter/sort query params
- keep the pinned note selected if it is currently open

Files:
- `app/repository.py`
- `app/main.py`
- `static/app.js`

---

## 4. Sorting / Displaying Pinned Notes First

### Default behavior
Pinned notes should always appear before unpinned notes.

Recommended ordering:
1. `pinned DESC`
2. current secondary sort selection

Examples:
- `pinned DESC, updated_at DESC`
- `pinned DESC, title ASC`
- `pinned DESC, publication_year DESC, updated_at DESC`

### Repository update
Update `list_notes()` ordering logic so every sort mode starts with `pinned DESC`.

Current sort map should become something like:
- `updated_desc`: `n.pinned DESC, n.updated_at DESC`
- `updated_asc`: `n.pinned DESC, n.updated_at ASC`
- `title_asc`: `n.pinned DESC, n.title COLLATE NOCASE ASC`
- `year_desc`: `n.pinned DESC, n.publication_year DESC, n.updated_at DESC`
- `year_asc`: `n.pinned DESC, n.publication_year ASC, n.updated_at DESC`

### UX rule
Pinned notes should remain above newly added unpinned notes automatically because sort always prioritizes `pinned`.

File:
- `app/repository.py`

---

## 5. Files To Modify

### Backend
- `app/db.py`
  - add `pinned` column
  - add migration logic for existing databases
- `app/models.py`
  - add `pinned` field to note-related models
- `app/repository.py`
  - include `pinned` in create/get/update/list flows
  - add pin/unpin repository function
  - change sort ordering to pinned-first
- `app/main.py`
  - add pin/unpin API endpoint

### Frontend
- `templates/index.html`
  - add pin button/icon in note cards
  - optionally add pin control in editor header
- `static/app.js`
  - add API call and event handler for pin/unpin
  - preserve current selection and filters after toggle
- `static/styles.css`
  - add styling for pinned notes and controls

### Tests
- `tests/test_repository.py`
  - verify pin/unpin persistence
  - verify pinned notes sort first
- `tests/test_app.py`
  - verify pin API works
  - verify rendered page includes pin controls
- optional future frontend test coverage if JS test stack is added later

---

## Implementation Steps

### Step 1: Data layer
- Add `pinned` column to `notes`
- Add migration for existing databases
- Update Pydantic note models to include `pinned`

### Step 2: Repository logic
- Include `pinned` in note creation, retrieval, update, and list queries
- Add `set_note_pinned()` repository helper
- Update all sort modes to prioritize pinned notes

### Step 3: API layer
- Add `POST /api/notes/{note_id}/pin`
- Validate note existence
- Return updated note payload

### Step 4: Template updates
- Add pin button/icon to each note card
- Add optional pin toggle in note editor header
- Add pinned visual indicators

### Step 5: Frontend behavior
- Add click handlers for pin/unpin
- Prevent pin button clicks from opening the note card accidentally
- Refresh or rerender list after toggling
- Preserve selected note and current filters

### Step 6: Testing
- Add repository tests for:
  - pin note
  - unpin note
  - pinned notes ordered first
- Add API tests for:
  - pin endpoint success
  - unpin endpoint success
  - 404 on missing note
- Add rendered-page assertion for pin button presence

---

## Acceptance Criteria

- A user can pin a note from the Saved Notes list.
- A user can unpin a pinned note.
- Pinned notes always appear above unpinned notes.
- Pin state persists after reload and after creating new notes.
- Pinning does not break note selection, filtering, or sorting.
- Existing databases continue to work through migration.

---

## Suggested Output Filename
`Feature1Plan.md`
