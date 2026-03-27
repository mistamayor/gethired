// GetHired — Frontend WebSocket client & UI logic

const BACKEND_URL = "ws://localhost:8765/ws";
const API_BASE = "http://localhost:8765";

// DOM elements
const statusDot = document.getElementById("status-dot");
const providerBadge = document.getElementById("provider-badge");
const startStopBtn = document.getElementById("start-stop-btn");
const configToggle = document.getElementById("config-toggle");
const configArrow = document.getElementById("config-arrow");
const configBody = document.getElementById("config-body");
const cvInput = document.getElementById("cv-input");
const jdInput = document.getElementById("jd-input");
const companyInput = document.getElementById("company-input");
const roleInput = document.getElementById("role-input");
const providerSelect = document.getElementById("provider-select");
const saveBtn = document.getElementById("save-btn");
const saveStatus = document.getElementById("save-status");
const transcriptList = document.getElementById("transcript-list");
const answerLabel = document.getElementById("answer-label");
const answerText = document.getElementById("answer-text");
const copyBtn = document.getElementById("copy-btn");
const prevAnswersList = document.getElementById("prev-answers-list");
const stateText = document.getElementById("state-text");
const deviceText = document.getElementById("device-text");
const providerText = document.getElementById("provider-text");

let ws = null;
let isRunning = false;
let currentAnswer = "";
let previousAnswers = [];

// --- WebSocket ---

function connect() {
  ws = new WebSocket(BACKEND_URL);

  ws.onopen = () => {
    statusDot.className = "dot connected";
    stateText.textContent = "Connected";
    loadSession();
  };

  ws.onclose = () => {
    statusDot.className = "dot disconnected";
    stateText.textContent = "Disconnected";
    setTimeout(connect, 2000);
  };

  ws.onerror = () => {
    statusDot.className = "dot disconnected";
  };

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    handleEvent(msg);
  };
}

function handleEvent(msg) {
  switch (msg.type) {
    case "interim":
      updateInterim(msg.text);
      break;

    case "final":
      addFinalUtterance(msg.text);
      break;

    case "question":
      addQuestion(msg.text);
      break;

    case "answer_token":
      appendAnswerToken(msg.text);
      break;

    case "answer_complete":
      onAnswerComplete();
      break;

    case "provider":
      updateProviderDisplay(msg.name);
      break;

    case "status":
      stateText.textContent = msg.text;
      // Extract device name if present
      if (msg.text.startsWith("Listening on:")) {
        deviceText.textContent = msg.text.replace("Listening on: ", "");
      }
      break;

    case "error":
      stateText.textContent = `Error: ${msg.text}`;
      break;
  }
}

// --- Transcript ---

let interimEl = null;
const MAX_UTTERANCES = 5;

function updateInterim(text) {
  if (!interimEl) {
    interimEl = document.createElement("div");
    interimEl.className = "transcript-item interim";
    transcriptList.appendChild(interimEl);
  }
  interimEl.textContent = text;
  transcriptList.scrollTop = transcriptList.scrollHeight;
}

function addFinalUtterance(text) {
  // Remove interim
  if (interimEl) {
    interimEl.remove();
    interimEl = null;
  }

  const el = document.createElement("div");
  el.className = "transcript-item";
  el.textContent = text;
  transcriptList.appendChild(el);

  // Keep only last N utterances
  while (transcriptList.children.length > MAX_UTTERANCES) {
    transcriptList.removeChild(transcriptList.firstChild);
  }

  transcriptList.scrollTop = transcriptList.scrollHeight;
}

function addQuestion(text) {
  const el = document.createElement("div");
  el.className = "transcript-item question";
  el.textContent = text;
  transcriptList.appendChild(el);

  while (transcriptList.children.length > MAX_UTTERANCES + 1) {
    transcriptList.removeChild(transcriptList.firstChild);
  }

  transcriptList.scrollTop = transcriptList.scrollHeight;

  // Clear answer for new question
  currentAnswer = "";
  answerText.textContent = "";
  copyBtn.style.display = "none";
}

// --- Answer ---

function appendAnswerToken(token) {
  currentAnswer += token;
  answerText.textContent = currentAnswer;
  answerText.scrollTop = answerText.scrollHeight;
}

function onAnswerComplete() {
  copyBtn.style.display = "inline-block";

  // Save to previous answers
  if (currentAnswer.trim()) {
    previousAnswers.unshift(currentAnswer.trim());
    if (previousAnswers.length > 5) previousAnswers.pop();
    renderPreviousAnswers();
  }
}

function renderPreviousAnswers() {
  prevAnswersList.innerHTML = "";
  previousAnswers.forEach((ans) => {
    const el = document.createElement("div");
    el.className = "prev-answer";
    el.textContent = ans;
    prevAnswersList.appendChild(el);
  });
}

// --- Provider ---

function updateProviderDisplay(name) {
  providerText.textContent = name;

  if (name.toLowerCase().includes("claude")) {
    providerBadge.textContent = "Claude";
    providerBadge.className = "badge badge-claude";
    answerLabel.textContent = "Suggested Answer \u00B7 Claude";
  } else if (name.toLowerCase().includes("gemini")) {
    providerBadge.textContent = "Gemini";
    providerBadge.className = "badge badge-gemini";
    answerLabel.textContent = "Suggested Answer \u00B7 Gemini";
  } else {
    providerBadge.textContent = name;
    providerBadge.className = "badge";
    answerLabel.textContent = `Suggested Answer \u00B7 ${name}`;
  }
}

// --- Session ---

async function loadSession() {
  try {
    const res = await fetch(`${API_BASE}/session`);
    const data = await res.json();
    cvInput.value = data.cv_text || "";
    jdInput.value = data.job_description || "";
    companyInput.value = data.company_name || "";
    roleInput.value = data.role_title || "";
    providerSelect.value = data.ai_provider || "claude";

    // Set tone radio
    const toneRadio = document.querySelector(`input[name="tone"][value="${data.tone || "professional"}"]`);
    if (toneRadio) toneRadio.checked = true;
  } catch (e) {
    console.error("Failed to load session:", e);
  }
}

async function saveSession() {
  const tone = document.querySelector('input[name="tone"]:checked')?.value || "professional";

  const session = {
    cv_text: cvInput.value,
    job_description: jdInput.value,
    company_name: companyInput.value,
    role_title: roleInput.value,
    ai_provider: providerSelect.value,
    tone: tone,
  };

  try {
    const res = await fetch(`${API_BASE}/session`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(session),
    });

    if (res.ok) {
      saveStatus.textContent = "Session saved \u2713";
      setTimeout(() => { saveStatus.textContent = ""; }, 3000);
    }
  } catch (e) {
    saveStatus.textContent = "Save failed";
    console.error("Failed to save session:", e);
  }
}

// --- Start/Stop ---

async function toggleStartStop() {
  const endpoint = isRunning ? "/stop" : "/start";
  try {
    await fetch(`${API_BASE}${endpoint}`, { method: "POST" });
    isRunning = !isRunning;
    startStopBtn.textContent = isRunning ? "Stop" : "Start";
    startStopBtn.className = isRunning ? "btn btn-stop" : "btn btn-start";
    stateText.textContent = isRunning ? "Listening..." : "Idle";
  } catch (e) {
    console.error("Failed to toggle:", e);
  }
}

// --- Config toggle ---

configToggle.addEventListener("click", () => {
  configBody.classList.toggle("open");
  configArrow.innerHTML = configBody.classList.contains("open") ? "&#9660;" : "&#9654;";
});

// --- Copy ---

copyBtn.addEventListener("click", () => {
  navigator.clipboard.writeText(currentAnswer).then(() => {
    copyBtn.textContent = "Copied!";
    setTimeout(() => { copyBtn.textContent = "Copy"; }, 1500);
  });
});

// --- Event listeners ---

startStopBtn.addEventListener("click", toggleStartStop);
saveBtn.addEventListener("click", saveSession);

// Manual answer trigger from global shortcut
if (window.electronAPI) {
  window.electronAPI.onTriggerAnswer(() => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "trigger_answer" }));
    }
  });
}

// --- Init ---
connect();
