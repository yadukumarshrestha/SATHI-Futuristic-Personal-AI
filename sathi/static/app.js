const form = document.querySelector("#chat-form");
const input = document.querySelector("#prompt");
const send = document.querySelector("#send");
const messages = document.querySelector("#messages");

const voiceStart = document.querySelector("#voice-start");
const voiceStop = document.querySelector("#voice-stop");
const voiceLanguage = document.querySelector("#voice-language");
const voiceAutoSpeak = document.querySelector("#voice-autospeak");
const voiceStatus = document.querySelector("#voice-status");
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let activeRecognition = null;
let recognizedText = "";

function setVoiceStatus(message, isError = false) {
  voiceStatus.textContent = message;
  voiceStatus.classList.toggle("error", isError);
}

function speakText(text) {
  if (!("speechSynthesis" in window) || typeof window.SpeechSynthesisUtterance !== "function") {
    setVoiceStatus("Speech output is not supported by this browser.", true);
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = voiceLanguage.value;
  const voices = window.speechSynthesis.getVoices();
  const preferredVoice = voices.find((voice) => voice.lang.toLowerCase() === voiceLanguage.value.toLowerCase())
    || voices.find((voice) => voice.lang.toLowerCase().startsWith(voiceLanguage.value.slice(0, 2).toLowerCase()));
  if (preferredVoice) utterance.voice = preferredVoice;
  utterance.onstart = () => setVoiceStatus("SATHI is speaking…");
  utterance.onend = () => setVoiceStatus("Voice output finished.");
  utterance.onerror = () => setVoiceStatus("Could not play the voice response.", true);
  window.speechSynthesis.speak(utterance);
}

function stopVoice() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  if (activeRecognition) {
    // Let onend handle the final transcript so manually stopping also auto-sends it.
    try {
      activeRecognition.stop();
      setVoiceStatus("Finishing speech recognition…");
    } catch (error) {
      activeRecognition = null;
      voiceStart.classList.remove("recording");
      voiceStart.textContent = "🎙";
      voiceStart.setAttribute("aria-label", "Start voice input");
      voiceStop.disabled = true;
      setVoiceStatus("Could not stop microphone: " + error.message, true);
    }
    return;
  }
  voiceStart.classList.remove("recording");
  voiceStart.textContent = "🎙";
  voiceStart.setAttribute("aria-label", "Start voice input");
  voiceStop.disabled = true;
  setVoiceStatus("Voice stopped.");
}

function startVoiceInput() {
  if (!SpeechRecognition) {
    setVoiceStatus("Voice input is not supported here. Try a recent Chrome or Edge browser.", true);
    return;
  }
  if (activeRecognition) {
    stopVoice();
    return;
  }

  const recognition = new SpeechRecognition();
  activeRecognition = recognition;
  recognizedText = "";
  recognition.lang = voiceLanguage.value;
  recognition.continuous = false;
  recognition.interimResults = true;
  voiceStart.classList.add("recording");
  voiceStart.textContent = "■";
  voiceStart.setAttribute("aria-label", "Stop voice input");
  voiceStop.disabled = false;
  setVoiceStatus("Listening… Speak now.");

  recognition.onresult = (event) => {
    let interim = "";
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const transcript = event.results[index][0].transcript;
      if (event.results[index].isFinal) recognizedText += transcript;
      else interim += transcript;
    }
    if (interim) setVoiceStatus("Hearing: " + interim);
    if (recognizedText.trim()) input.value = recognizedText.trim();
  };
  recognition.onerror = (event) => {
    const messages = {
      "not-allowed": "Microphone permission was denied. Allow microphone access in your browser.",
      "no-speech": "No speech detected. Press the microphone and try again.",
      "audio-capture": "No microphone was found. Check your microphone connection.",
      "network": "Speech recognition network service failed. Check your internet connection."
    };
    setVoiceStatus(messages[event.error] || ("Voice input error: " + event.error), true);
  };
  recognition.onend = () => {
    if (activeRecognition !== recognition) return;
    activeRecognition = null;
    voiceStart.classList.remove("recording");
    voiceStart.textContent = "🎙";
    voiceStart.setAttribute("aria-label", "Start voice input");
    voiceStop.disabled = true;
    if (recognizedText.trim()) {
      input.value = recognizedText.trim();
      setVoiceStatus("Speech captured. Sending to SATHI…");
      form.requestSubmit();
    } else if (!voiceStatus.classList.contains("error")) {
      setVoiceStatus("No speech captured. Press the microphone to try again.");
    }
  };

  try {
    recognition.start();
  } catch (error) {
    activeRecognition = null;
    voiceStart.classList.remove("recording");
    voiceStart.textContent = "🎙";
    voiceStop.disabled = true;
    setVoiceStatus("Could not start microphone: " + error.message, true);
  }
}

voiceStart.addEventListener("click", startVoiceInput);
voiceStop.addEventListener("click", stopVoice);
voiceLanguage.addEventListener("change", () => {
  if (activeRecognition) stopVoice();
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  setVoiceStatus("Voice language set to " + (voiceLanguage.value === "ne-NP" ? "Nepali" : "English") + ".");
});


function addMessage(role, content) {
  const row = document.createElement("div");
  row.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "assistant" ? "S" : "Y";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  // textContent prevents model/user text from being interpreted as HTML.
  bubble.textContent = content;
  row.append(avatar, bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  if (role === "assistant" && voiceAutoSpeak.checked) speakText(content);
}

async function loadHistory() {
  try {
    const response = await fetch("/api/history");
    if (!response.ok) return;
    const data = await response.json();
    if (!Array.isArray(data.messages) || data.messages.length === 0) return;
    messages.replaceChildren();
    for (const item of data.messages) {
      if (["user", "assistant"].includes(item.role) && typeof item.content === "string") {
        addMessage(item.role, item.content);
      }
    }
  } catch {
    // Keep the welcome message visible if history cannot be loaded.
  }
}

async function refreshStatus() {
  const dot = document.querySelector("#status-dot");
  const label = document.querySelector("#status-text");
  const model = document.querySelector("#model-label");
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    dot.classList.toggle("online", data.ok);
    label.textContent = data.ollama_available ? "Local AI connected" : "Core online · AI offline";
    model.textContent = data.ollama_available ? data.model : "OFFLINE MODE";
  } catch {
    label.textContent = "Status unavailable";
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  addMessage("user", message);
  input.value = "";
  send.disabled = true;
  send.querySelector("span").textContent = "…";
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed");
    addMessage("assistant", data.reply);
    await loadAuditLog();
  } catch (error) {
    addMessage("assistant", `माफ गर्नुहोस्, request पूरा भएन: ${error.message}`);
  } finally {
    send.disabled = false;
    send.querySelector("span").textContent = "↑";
    input.focus();
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

loadHistory();
refreshStatus();
setInterval(refreshStatus, 15000);


// User-controlled long-term memory dashboard.
const memoryForm = document.querySelector("#memory-form");
const memoryCategory = document.querySelector("#memory-category");
const memoryContent = document.querySelector("#memory-content");
const memorySearch = document.querySelector("#memory-search");
const memoryList = document.querySelector("#memory-list");
const memoryStatus = document.querySelector("#memory-status");

function setMemoryStatus(message, isError = false) {
  memoryStatus.textContent = message;
  memoryStatus.classList.toggle("error", isError);
}

async function memoryRequest(action, data = {}) {
  const response = await fetch("/api/memories", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action, ...data})
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Memory request failed.");
  return result;
}

function renderMemories(items) {
  memoryList.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "memory-empty";
    empty.textContent = "No saved memories found.";
    memoryList.append(empty);
    return;
  }

  for (const item of items) {
    const card = document.createElement("article");
    card.className = "memory-item";
    const details = document.createElement("div");
    details.className = "memory-details";
    const category = document.createElement("strong");
    category.textContent = item.category;
    const content = document.createElement("p");
    content.textContent = item.content;
    const identifier = document.createElement("small");
    identifier.textContent = "MEMORY #" + item.id;
    details.append(category, content, identifier);

    const actions = document.createElement("div");
    actions.className = "memory-actions";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "Edit";
    edit.addEventListener("click", () => {
      const existingEditor = card.querySelector(".memory-edit-form");
      if (existingEditor) {
        existingEditor.remove();
        edit.textContent = "Edit";
        return;
      }

      const editor = document.createElement("form");
      editor.className = "memory-edit-form";
      const field = document.createElement("textarea");
      field.maxLength = 500;
      field.rows = 3;
      field.value = item.content;
      field.setAttribute("aria-label", "Edit memory content");
      const controls = document.createElement("div");
      controls.className = "memory-edit-actions";
      const save = document.createElement("button");
      save.type = "submit";
      save.textContent = "Save changes";
      const cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "secondary";
      cancel.textContent = "Cancel";
      cancel.addEventListener("click", () => {
        editor.remove();
        edit.textContent = "Edit";
      });
      controls.append(save, cancel);
      editor.append(field, controls);
      details.append(editor);
      field.focus();
      edit.textContent = "Close editor";

      editor.addEventListener("submit", async (event) => {
        event.preventDefault();
        const next = field.value.trim();
        if (!next) {
          setMemoryStatus("Memory content cannot be empty.", true);
          field.focus();
          return;
        }
        if (next === item.content) {
          editor.remove();
          edit.textContent = "Edit";
          return;
        }
        save.disabled = true;
        try {
          await memoryRequest("update", {id: item.id, content: next});
          setMemoryStatus("Memory #" + item.id + " updated.");
          await loadMemories();
          await loadAuditLog();
        } catch (error) {
          setMemoryStatus(error.message, true);
          save.disabled = false;
        }
      });
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = "Delete";
    remove.addEventListener("click", async () => {
      if (!window.confirm("Delete memory #" + item.id + "? This cannot be undone.")) return;
      try {
        await memoryRequest("delete", {id: item.id});
        setMemoryStatus("Memory #" + item.id + " deleted.");
        await loadMemories();
        await loadAuditLog();
      } catch (error) {
        setMemoryStatus(error.message, true);
      }
    });
    actions.append(edit, remove);
    card.append(details, actions);
    memoryList.append(card);
  }
}

async function loadMemories() {
  try {
    const query = memorySearch.value.trim();
    const response = await fetch("/api/memories" + (query ? "?q=" + encodeURIComponent(query) : ""));
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load memories.");
    renderMemories(Array.isArray(data.memories) ? data.memories : []);
    if (!query) setMemoryStatus(data.memories.length + " saved memory item(s).");
  } catch (error) {
    setMemoryStatus(error.message, true);
  }
}

memoryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const category = memoryCategory.value.trim();
  const content = memoryContent.value.trim();
  if (!category || !content) return;
  const saveButton = document.querySelector("#memory-save");
  saveButton.disabled = true;
  try {
    const result = await memoryRequest("save", {category, content});
    memoryForm.reset();
    setMemoryStatus("Memory #" + result.id + " saved.");
    await loadMemories();
    await loadAuditLog();
  } catch (error) {
    setMemoryStatus(error.message, true);
  } finally {
    saveButton.disabled = false;
  }
});

let memorySearchTimer;
memorySearch.addEventListener("input", () => {
  window.clearTimeout(memorySearchTimer);
  memorySearchTimer = window.setTimeout(loadMemories, 180);
});
document.querySelector("#memory-refresh").addEventListener("click", loadMemories);
loadMemories();


// Persist voice preferences locally and show a privacy-conscious activity log.
const settingsStatus = document.querySelector("#settings-status");
const auditList = document.querySelector("#audit-list");

async function saveVoiceSettings() {
  settingsStatus.textContent = "Saving settings…";
  try {
    const response = await fetch("/api/settings", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({settings: {
        voice_language: voiceLanguage.value,
        voice_autospeak: voiceAutoSpeak.checked
      }})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not save settings.");
    settingsStatus.textContent = "Settings saved on this device.";
    await loadAuditLog();
  } catch (error) {
    settingsStatus.textContent = error.message;
  }
}

async function loadVoiceSettings() {
  try {
    const response = await fetch("/api/settings");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load settings.");
    voiceLanguage.value = data.settings.voice_language;
    voiceAutoSpeak.checked = data.settings.voice_autospeak;
    settingsStatus.textContent = "Settings loaded from this device.";
  } catch (error) {
    settingsStatus.textContent = error.message;
  }
}

function renderAuditEvents(events) {
  auditList.replaceChildren();
  if (!events.length) {
    const empty = document.createElement("p");
    empty.className = "memory-empty";
    empty.textContent = "No recorded activity yet.";
    auditList.append(empty);
    return;
  }
  for (const event of events) {
    const row = document.createElement("article");
    row.className = "audit-item";
    const main = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = event.summary;
    const meta = document.createElement("small");
    meta.textContent = event.event_type + " · " + new Date(event.created_at).toLocaleString();
    const outcome = document.createElement("span");
    outcome.className = "audit-outcome " + event.outcome;
    outcome.textContent = event.outcome.toUpperCase();
    main.append(title, meta);
    row.append(main, outcome);
    auditList.append(row);
  }
}

async function loadAuditLog() {
  try {
    const response = await fetch("/api/audit");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load activity.");
    renderAuditEvents(Array.isArray(data.events) ? data.events : []);
  } catch (error) {
    auditList.textContent = error.message;
  }
}

voiceLanguage.addEventListener("change", saveVoiceSettings);
voiceAutoSpeak.addEventListener("change", saveVoiceSettings);
document.querySelector("#audit-refresh").addEventListener("click", loadAuditLog);
loadVoiceSettings();
loadAuditLog();

// Sidebar navigation active state.
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
    link.classList.add("active");
  });
});
