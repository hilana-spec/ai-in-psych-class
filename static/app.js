const initialData = JSON.parse(document.getElementById("dashboard-data").textContent);
const THEME_STORAGE_KEY = "research-notes-theme";
const COLOR_MODE_STORAGE_KEY = "research-notes-color-mode";
const LAST_SAVED_NOTE_KEY = "research-notes-last-saved";
const THEME_PRESETS = {
  paper: {
    bg: "#f3ede2",
    panelStrong: "#fff8ed",
    text: "#22201d",
    accent: "#8f3b2e",
  },
  forest: {
    bg: "#dfe9df",
    panelStrong: "#f6fbf2",
    text: "#1e2c22",
    accent: "#35593f",
  },
  ocean: {
    bg: "#dcebf2",
    panelStrong: "#f3fbff",
    text: "#1b2d39",
    accent: "#2c6a8c",
  },
};
const DARK_THEME = {
  bg: "#13171c",
  panelStrong: "#1b232c",
  text: "#edf1f5",
  accent: "#d47e5d",
};

function hexToRgb(hex) {
  const normalized = hex.replace("#", "");
  const value = normalized.length === 3
    ? normalized.split("").map((char) => char + char).join("")
    : normalized;
  return {
    r: parseInt(value.slice(0, 2), 16),
    g: parseInt(value.slice(2, 4), 16),
    b: parseInt(value.slice(4, 6), 16),
  };
}

function mix(hex, target, weight) {
  const start = hexToRgb(hex);
  const end = hexToRgb(target);
  const toHex = (value) => Math.round(value).toString(16).padStart(2, "0");
  const blend = {
    r: start.r + (end.r - start.r) * weight,
    g: start.g + (end.g - start.g) * weight,
    b: start.b + (end.b - start.b) * weight,
  };
  return `#${toHex(blend.r)}${toHex(blend.g)}${toHex(blend.b)}`;
}

function resolveTheme(theme) {
  if (getStoredColorMode() !== "dark") {
    return theme;
  }
  return { ...theme, ...DARK_THEME };
}

function applyTheme(theme) {
  const body = document.body;
  const resolvedTheme = resolveTheme(theme);
  body.dataset.theme = theme.preset === "custom" ? "custom" : theme.preset;
  body.style.setProperty("--bg", resolvedTheme.bg);
  body.style.setProperty("--bg-strong", mix(resolvedTheme.bg, "#000000", 0.18));
  body.style.setProperty("--panel", `${mix(resolvedTheme.panelStrong, "#ffffff", 0.12)}ee`);
  body.style.setProperty("--panel-strong", resolvedTheme.panelStrong);
  body.style.setProperty("--text", resolvedTheme.text);
  body.style.setProperty("--muted", mix(resolvedTheme.text, "#ffffff", getStoredColorMode() === "dark" ? 0.5 : 0.35));
  body.style.setProperty("--line", `${mix(resolvedTheme.text, "#ffffff", getStoredColorMode() === "dark" ? 0.82 : 0.78)}66`);
  body.style.setProperty("--accent", resolvedTheme.accent);
  body.style.setProperty("--accent-strong", mix(resolvedTheme.accent, "#000000", 0.2));
  body.style.setProperty("--danger", mix("#a32626", resolvedTheme.accent, 0.2));
  body.style.setProperty("--shadow", `0 18px 50px ${mix(resolvedTheme.accent, "#000000", 0.7)}22`);
}

function getStoredTheme() {
  const raw = window.localStorage.getItem(THEME_STORAGE_KEY);
  if (!raw) {
    return { preset: "paper", ...THEME_PRESETS.paper };
  }
  try {
    const parsed = JSON.parse(raw);
    return {
      preset: parsed.preset || "custom",
      bg: parsed.bg || THEME_PRESETS.paper.bg,
      panelStrong: parsed.panelStrong || THEME_PRESETS.paper.panelStrong,
      text: parsed.text || THEME_PRESETS.paper.text,
      accent: parsed.accent || THEME_PRESETS.paper.accent,
    };
  } catch (error) {
    return { preset: "paper", ...THEME_PRESETS.paper };
  }
}

function syncThemeForm(theme) {
  const form = document.getElementById("theme-form");
  if (!form) {
    return;
  }
  form.preset.value = theme.preset;
  form.bg.value = theme.bg;
  form.panelStrong.value = theme.panelStrong;
  form.text.value = theme.text;
  form.accent.value = theme.accent;
}

function getStoredColorMode() {
  const raw = window.localStorage.getItem(COLOR_MODE_STORAGE_KEY);
  return raw === "dark" ? "dark" : "light";
}

function syncDarkModeToggle(mode) {
  const toggle = document.getElementById("dark-mode-toggle");
  if (toggle) {
    toggle.checked = mode === "dark";
  }
}

function applyColorMode(mode) {
  document.body.dataset.colorMode = mode;
  syncDarkModeToggle(mode);
}

function setColorMode(mode) {
  window.localStorage.setItem(COLOR_MODE_STORAGE_KEY, mode);
  applyColorMode(mode);
  setTheme(getStoredTheme());
}

function setTheme(theme) {
  applyTheme(theme);
  syncThemeForm(theme);
}

function splitTags(rawTags) {
  return rawTags
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean);
}

function formToPayload(form) {
  const data = new FormData(form);
  const publicationYear = data.get("publication_year");
  const projectId = data.get("project_id");
  return {
    project_id: projectId ? Number(projectId) : null,
    title: data.get("title") || "",
    plain_notes: data.get("plain_notes") || "",
    authors: data.get("authors") || "",
    publication_year: publicationYear ? Number(publicationYear) : null,
    journal: data.get("journal") || "",
    doi: data.get("doi") || "",
    citation: data.get("citation") || "",
    study_design: data.get("study_design") || "",
    methods: data.get("methods") || "",
    findings: data.get("findings") || "",
    limitations: data.get("limitations") || "",
    body: data.get("body") || "",
    attached_text: data.get("attached_text") || "",
    ai_summary: data.get("ai_summary") || "",
    tags: splitTags(data.get("tags") || ""),
  };
}

function getNoteForm() {
  return document.getElementById("note-form");
}

function getNoteIdInput() {
  return document.getElementById("note-id-input");
}

function getCurrentNoteId() {
  return getNoteIdInput()?.value || "";
}

function setCurrentNoteId(noteId) {
  const input = getNoteIdInput();
  if (input) {
    input.value = noteId ? String(noteId) : "";
  }
}

function getTitleInput() {
  return document.getElementById("note-title-input");
}

function getNotePinnedInput() {
  return document.getElementById("note-pinned-input");
}

function getCurrentNotePinned() {
  return getNotePinnedInput()?.value === "true";
}

function setCurrentNotePinned(pinned) {
  const input = getNotePinnedInput();
  if (input) {
    input.value = pinned ? "true" : "false";
  }
}

function resetNoteTemplate() {
  const form = getNoteForm();
  if (!form) {
    return;
  }

  form.querySelectorAll("input, textarea, select").forEach((field) => {
    const tagName = field.tagName.toLowerCase();
    const type = field.getAttribute("type");

    if (field.id === "note-id-input") {
      field.value = "";
      return;
    }

    if (field.id === "note-pinned-input") {
      field.value = "false";
      return;
    }

    if (tagName === "select") {
      field.selectedIndex = 0;
      return;
    }

    if (type === "hidden") {
      field.value = "";
      return;
    }

    if (type === "number" || type === "text" || type === "search") {
      field.value = "";
      return;
    }

    if (tagName === "textarea") {
      field.value = "";
    }
  });

  document.querySelectorAll('[form="note-form"]').forEach((field) => {
    if (field.tagName.toLowerCase() === "textarea" || field.tagName.toLowerCase() === "input") {
      field.value = "";
    }
  });

  document.querySelectorAll(".editor-dropdown").forEach((dropdown, index) => {
    dropdown.open = index === 0 || dropdown.querySelector('textarea[name="body"]') !== null;
  });
}

function buildSelectedNoteUrl(noteId) {
  const params = new URLSearchParams(window.location.search);
  if (noteId) {
    params.set("selected_note_id", String(noteId));
  } else {
    params.delete("selected_note_id");
  }
  return `/?${params.toString()}`;
}

async function togglePinned(noteId, nextPinned) {
  const response = await request(`/api/notes/${noteId}/pin`, {
    method: "POST",
    body: JSON.stringify({ pinned: nextPinned }),
  });
  setCurrentNotePinned(response.pinned);
  window.sessionStorage.setItem(LAST_SAVED_NOTE_KEY, String(response.id));
  window.location.href = buildSelectedNoteUrl(response.id);
}

async function request(url, options = {}) {
  const isFormData = options.body instanceof FormData;
  const response = await fetch(url, {
    headers: isFormData
      ? { ...(options.headers || {}) }
      : {
          "Content-Type": "application/json",
          ...(options.headers || {}),
        },
    ...options,
  });
  if (!response.ok) {
    let message = "Request failed";
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch (error) {
      message = await response.text();
    }
    throw new Error(message);
  }
  if (response.status === 204) {
    return null;
  }
  return response.json();
}

function showMessage(container, html) {
  container.innerHTML = `<div class="result-card">${html}</div>`;
}

function updateSaveFeedback(message, tone = "muted") {
  const feedback = document.getElementById("save-feedback");
  if (!feedback) {
    return;
  }
  feedback.textContent = message;
  feedback.className = tone === "success" ? "panel-subtitle" : "muted panel-subtitle";
}

function showInlineError(message) {
  updateSaveFeedback(message);
}

function setAIEnabled(enabled) {
  const status = document.getElementById("ai-settings-status");
  const analyzeButton = document.getElementById("analyze-note-button");
  const askButton = document.querySelector("#qa-form button[type='submit']");
  const uploadButton = document.querySelector("#article-upload-form button[type='submit']");
  if (status) {
    status.textContent = enabled ? "AI enabled" : "AI disabled";
  }
  if (analyzeButton && !getCurrentNoteId()) {
    analyzeButton.disabled = true;
  } else if (analyzeButton) {
    analyzeButton.disabled = !enabled;
  }
  if (askButton) {
    askButton.disabled = !enabled;
  }
  if (uploadButton) {
    uploadButton.disabled = !enabled;
  }
}

function syncPinButtonState() {
  const pinButton = document.getElementById("pin-current-note-button");
  if (!pinButton) {
    return;
  }
  const noteId = getCurrentNoteId();
  const pinned = getCurrentNotePinned();
  pinButton.disabled = !noteId;
  pinButton.textContent = pinned ? "Unpin" : "Pin";
}

function syncScratchpadVisibility(forceOpen) {
  const block = document.getElementById("scratchpad-block");
  const button = document.getElementById("add-scratchpad-button");
  const editor = block?.querySelector(".optional-note-editor");
  const textarea = block?.querySelector("textarea[name='plain_notes']");
  if (!block || !button || !editor || !textarea) {
    return;
  }
  const hasContent = textarea.value.trim().length > 0;
  const open = forceOpen || hasContent;
  block.classList.toggle("is-open", open);
  editor.hidden = !open;
  button.hidden = open;
}

function filterNoteList() {
  const searchInput = document.getElementById("note-search-input");
  const cards = Array.from(document.querySelectorAll(".note-card"));
  const emptyState = document.getElementById("note-search-empty");
  const count = document.getElementById("note-count");
  const query = (searchInput?.value || "").trim().toLowerCase();
  let visibleCount = 0;

  cards.forEach((card) => {
    const haystack = (card.dataset.noteSearch || "").toLowerCase();
    const matches = !query || haystack.includes(query);
    card.hidden = !matches;
    if (matches) {
      visibleCount += 1;
    }
  });

  if (count) {
    count.textContent = String(visibleCount);
  }
  if (emptyState) {
    emptyState.hidden = visibleCount !== 0;
  }
}

function navigateToNoteFromCard(card) {
  const url = card?.dataset.openUrl;
  if (url) {
    window.location.href = url;
  }
}

function markRecentlySavedNote() {
  const savedId = window.sessionStorage.getItem(LAST_SAVED_NOTE_KEY);
  if (!savedId) {
    return;
  }
  const activeCard = document.querySelector(`.note-card[data-note-id="${savedId}"]`);
  if (!activeCard) {
    return;
  }
  activeCard.classList.add("recently-saved");
  activeCard.scrollIntoView({ block: "nearest", behavior: "smooth" });
  updateSaveFeedback("Saved. Your note is highlighted in Saved Notes.", "success");
  window.sessionStorage.removeItem(LAST_SAVED_NOTE_KEY);
}

const activeTheme = getStoredTheme();
applyColorMode(getStoredColorMode());
setTheme(activeTheme);

document.getElementById("theme-preset")?.addEventListener("change", (event) => {
  const preset = event.currentTarget.value;
  if (preset === "custom") {
    setTheme({ preset: "custom", ...formThemeValues() });
    return;
  }
  const theme = { preset, ...THEME_PRESETS[preset] };
  setTheme(theme);
});

function formThemeValues() {
  const form = document.getElementById("theme-form");
  return {
    bg: form.bg.value,
    panelStrong: form.panelStrong.value,
    text: form.text.value,
    accent: form.accent.value,
  };
}

document.querySelectorAll("#theme-form input[type='color']").forEach((input) => {
  input.addEventListener("input", () => {
    const theme = { preset: "custom", ...formThemeValues() };
    setTheme(theme);
    document.getElementById("theme-preset").value = "custom";
  });
});

document.getElementById("save-theme-button")?.addEventListener("click", () => {
  const form = document.getElementById("theme-form");
  const theme = {
    preset: form.preset.value,
    ...formThemeValues(),
  };
  window.localStorage.setItem(THEME_STORAGE_KEY, JSON.stringify(theme));
});

document.getElementById("reset-theme-button")?.addEventListener("click", () => {
  const theme = { preset: "paper", ...THEME_PRESETS.paper };
  window.localStorage.setItem(THEME_STORAGE_KEY, JSON.stringify(theme));
  setTheme(theme);
});

document.getElementById("dark-mode-toggle")?.addEventListener("change", (event) => {
  setColorMode(event.currentTarget.checked ? "dark" : "light");
});

document.getElementById("project-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    name: form.name.value.trim(),
    description: form.description.value.trim(),
  };
  try {
    await request("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    window.location.reload();
  } catch (error) {
    showInlineError(`Project save error: ${error.message}`);
  }
});

document.getElementById("ai-settings-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    google_api_key: form.google_api_key.value.trim(),
  };
  if (!payload.google_api_key) {
    showInlineError("Enter a Gemini API key first.");
    return;
  }
  try {
    const response = await request("/api/settings/ai", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setAIEnabled(response.ai_enabled);
    form.google_api_key.value = "";
  } catch (error) {
    showInlineError(`Gemini key save error: ${error.message}`);
  }
});

document.getElementById("article-upload-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const fileInput = document.getElementById("article-file-input");
  if (!fileInput.files.length) {
    showInlineError("Choose an article file first.");
    return;
  }
  const formData = new FormData();
  formData.append("article", fileInput.files[0]);
  if (form.project_id.value) {
    formData.append("project_id", form.project_id.value);
  }
  try {
    updateSaveFeedback("Reading article and drafting a note...");
    const response = await request("/api/articles/draft", {
      method: "POST",
      body: formData,
    });
    window.sessionStorage.setItem(LAST_SAVED_NOTE_KEY, String(response.id));
    window.location.href = buildSelectedNoteUrl(response.id);
  } catch (error) {
    updateSaveFeedback(`Save error: ${error.message}`);
  }
});

document.getElementById("article-file-input")?.addEventListener("change", (event) => {
  const nameTarget = document.getElementById("article-file-name");
  const file = event.currentTarget.files?.[0];
  if (nameTarget) {
    nameTarget.textContent = file ? file.name : "No file chosen";
  }
});

document.getElementById("new-note-button")?.addEventListener("click", () => {
  resetNoteTemplate();
  setCurrentNoteId("");
  setCurrentNotePinned(false);
  document.querySelectorAll(".note-card.active, .note-card.recently-saved").forEach((card) => {
    card.classList.remove("active", "recently-saved");
  });
  document.getElementById("editor-heading").textContent = "New note";
  document.getElementById("delete-note-button").disabled = true;
  document.getElementById("analyze-note-button").disabled = true;
  document.getElementById("pin-current-note-button").disabled = true;
  document.getElementById("pin-current-note-button").textContent = "Pin";
  document.getElementById("analysis-output").innerHTML = "";
  document.getElementById("qa-output").innerHTML = "";
  syncScratchpadVisibility(false);
  updateSaveFeedback("Drafting a new note. Save it to add it to Saved Notes.");
  getTitleInput()?.focus();
});

document.getElementById("add-scratchpad-button")?.addEventListener("click", () => {
  syncScratchpadVisibility(true);
  document.querySelector("#scratchpad-block textarea[name='plain_notes']")?.focus();
});

document.getElementById("save-note-button")?.addEventListener("click", async () => {
  const form = getNoteForm();
  const payload = formToPayload(form);
  const noteId = getCurrentNoteId();
  try {
    updateSaveFeedback("Saving note...");
    const response = await request(noteId ? `/api/notes/${noteId}` : "/api/notes", {
      method: noteId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
    window.sessionStorage.setItem(LAST_SAVED_NOTE_KEY, String(response.id));
    window.location.href = buildSelectedNoteUrl(response.id);
  } catch (error) {
    updateSaveFeedback(`Save error: ${error.message}`);
  }
});

document.getElementById("delete-note-button")?.addEventListener("click", async () => {
  const noteId = getCurrentNoteId();
  if (!noteId || !window.confirm("Delete this note?")) {
    return;
  }
  try {
    await request(`/api/notes/${noteId}`, { method: "DELETE" });
    window.sessionStorage.removeItem(LAST_SAVED_NOTE_KEY);
    window.location.href = buildSelectedNoteUrl(null);
  } catch (error) {
    showInlineError(`Delete error: ${error.message}`);
  }
});

document.getElementById("analyze-note-button")?.addEventListener("click", async () => {
  const output = document.getElementById("analysis-output");
  const noteId = getCurrentNoteId();
  if (!noteId) {
    showInlineError("Save the note before running AI analysis.");
    return;
  }
  showMessage(output, "<p>Analyzing note...</p>");
  try {
    const response = await request(`/api/notes/${noteId}/analyze`, { method: "POST" });
    const tags = response.suggestions
      .map(
        (item) =>
          `<span class="chip">${item.name} (${Math.round(item.confidence * 100)}%)</span>`
      )
      .join("");
    showMessage(
      output,
      `<strong>Summary</strong><p>${response.summary || "No summary returned."}</p>
       <strong>Suggested tags</strong>
       <div class="chips">${tags || "<span class='muted'>No tags suggested.</span>"}</div>`
    );
    if (response.summary) {
      document.querySelector("textarea[name='ai_summary']").value = response.summary;
    }
  } catch (error) {
    showMessage(output, `<p>${error.message}</p>`);
  }
});

document.getElementById("qa-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const output = document.getElementById("qa-output");
  const form = event.currentTarget;
  const projectId = form.project_id.value;
  const payload = {
    question: form.question.value.trim(),
    project_id: projectId ? Number(projectId) : null,
  };
  if (!payload.question) {
    return;
  }
  showMessage(output, "<p>Searching notes and drafting an answer...</p>");
  try {
    const response = await request("/api/questions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const sources = response.sources.map((source) => `<span class="chip">${source}</span>`).join("");
    showMessage(
      output,
      `<p>${response.answer}</p><div class="chips">${sources}</div>`
    );
  } catch (error) {
    showMessage(output, `<p>${error.message}</p>`);
  }
});

if (!initialData.selected_note) {
  document.getElementById("new-note-button")?.click();
} else {
  syncScratchpadVisibility(false);
  setCurrentNoteId(initialData.selected_note.id);
  setCurrentNotePinned(Boolean(initialData.selected_note.pinned));
}

setAIEnabled(Boolean(document.getElementById("ai-settings-status")?.textContent.includes("enabled")));
syncPinButtonState();
document.getElementById("note-search-input")?.addEventListener("input", filterNoteList);
filterNoteList();
markRecentlySavedNote();
