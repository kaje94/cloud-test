// The local agent. Override with ?agent=http://host:port
const AGENT_URL = new URLSearchParams(location.search).get("agent") || "http://localhost:8080";
const conversationId = crypto.randomUUID();

const log = document.getElementById("log");
const form = document.getElementById("form");
const input = document.getElementById("input");
document.getElementById("endpoint").textContent = AGENT_URL;

function add(role, text) {
  const li = document.createElement("li");
  li.className = role;
  li.textContent = text; // textContent, never innerHTML: replies are untrusted
  log.appendChild(li);
  li.scrollIntoView({ block: "end" });
  return li;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  add("user", message);
  const pending = add("agent pending", "Thinking...");
  form.querySelector("button").disabled = true;
  try {
    const res = await fetch(`${AGENT_URL}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: message, conversation_id: conversationId }),
    });
    const body = await res.json().catch(() => ({}));
    pending.textContent = res.ok ? body.answer : `Error ${res.status}: ${body.detail || res.statusText}`;
    pending.className = res.ok ? "agent" : "agent error";
  } catch (err) {
    pending.textContent = `Cannot reach the agent at ${AGENT_URL}`;
    pending.className = "agent error";
  } finally {
    form.querySelector("button").disabled = false;
    input.focus();
  }
});
