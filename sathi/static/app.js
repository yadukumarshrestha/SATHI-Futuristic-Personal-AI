const form = document.querySelector("#chat-form");
const input = document.querySelector("#prompt");
const send = document.querySelector("#send");
const messages = document.querySelector("#messages");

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
