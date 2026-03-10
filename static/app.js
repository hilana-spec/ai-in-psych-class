const initialData = JSON.parse(document.getElementById("dashboard-data").textContent);
const THEME_STORAGE_KEY = "research-notes-theme";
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

function applyTheme(theme) {
  const body = document.body;
  body.dataset.theme = theme.preset === "custom" ? "custom" : theme.preset;
  body.style.setProperty("--bg", theme.bg);
  body.style.setProperty("--bg-strong", mix(theme.bg, "#000000", 0.08));
  body.style.setProperty("--panel", `${mix(theme.panelStrong, "#ffffff", 0.12)}ee`);
  body.style.setProperty("--panel-strong", theme.panelStrong);
  body.style.setProperty("--text", theme.text);
  body.style.setProperty("--muted", mix(theme.text, "#ffffff", 0.35));
  body.style.setProperty("--line", `${mix(theme.text, "#ffffff", 0.78)}66`);
  body.style.setProperty("--accent", theme.accent);
  body.style.setProperty("--accent-strong", mix(theme.accent, "#000000", 0.2));
  body.style.setProperty("--danger", mix("#a32626", theme.accent, 0.2));
  body.style.setProperty("--shadow", `0 18px 50px ${mix(theme.accent, "#000000", 0.7)}22`);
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

function setAIEnabled(enabled) {
  const status = document.getElementById("ai-settings-status");
  const analyzeButton = document.getElementById("analyze-note-button");
  const askButton = document.querySelector("#qa-form button[type='submit']");
  const uploadButton = document.querySelector("#article-upload-form button[type='submit']");
  if (status) {
    status.textContent = enabled ? "AI enabled" : "AI disabled";
  }
  if (analyzeButton && !document.getElementById("note-form").id.value) {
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

const activeTheme = getStoredTheme();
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
    alert(error.message);
  }
});

document.getElementById("ai-settings-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    google_api_key: form.google_api_key.value.trim(),
  };
  if (!payload.google_api_key) {
    alert("Enter a Gemini API key first.");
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
    alert(error.message);
  }
});

document.getElementById("article-upload-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const fileInput = form.querySelector("input[name='article']");
  if (!fileInput.files.length) {
    alert("Choose an article file first.");
    return;
  }
  const formData = new FormData();
  formData.append("article", fileInput.files[0]);
  if (form.project_id.value) {
    formData.append("project_id", form.project_id.value);
  }
  try {
    const response = await request("/api/articles/draft", {
      method: "POST",
      body: formData,
    });
    window.location.href = `/?selected_note_id=${response.id}`;
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("new-note-button")?.addEventListener("click", () => {
  const form = document.getElementById("note-form");
  form.reset();
  form.id.value = "";
  document.getElementById("editor-heading").textContent = "New note";
  document.getElementById("delete-note-button").disabled = true;
  syncScratchpadVisibility(false);
});

document.getElementById("add-scratchpad-button")?.addEventListener("click", () => {
  syncScratchpadVisibility(true);
  document.querySelector("textarea[name='plain_notes']")?.focus();
});

document.getElementById("save-note-button")?.addEventListener("click", async () => {
  const form = document.getElementById("note-form");
  const payload = formToPayload(form);
  const noteId = form.id.value;
  try {
    const response = await request(noteId ? `/api/notes/${noteId}` : "/api/notes", {
      method: noteId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
    window.location.href = `/?selected_note_id=${response.id}`;
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("delete-note-button")?.addEventListener("click", async () => {
  const form = document.getElementById("note-form");
  const noteId = form.id.value;
  if (!noteId || !window.confirm("Delete this note?")) {
    return;
  }
  try {
    await request(`/api/notes/${noteId}`, { method: "DELETE" });
    window.location.href = "/";
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("analyze-note-button")?.addEventListener("click", async () => {
  const output = document.getElementById("analysis-output");
  const noteId = document.getElementById("note-form").id.value;
  if (!noteId) {
    alert("Save the note before running AI analysis.");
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
}

setAIEnabled(Boolean(document.getElementById("ai-settings-status")?.textContent.includes("enabled")));
