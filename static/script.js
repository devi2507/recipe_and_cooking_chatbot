/* ═══════════════════════════════════════════════════════════
   Chef AI — script.js  (no API key in the browser)
   ═══════════════════════════════════════════════════════════ */

"use strict";

// ─────────────────────────────────────────────
// State
// ─────────────────────────────────────────────
const state = {
  chatHistory: [],   // [{role, content}]
  isLoading: false,
  sidebarOpen: true,
};

// ─────────────────────────────────────────────
// DOM References
// ─────────────────────────────────────────────
const $ = (id) => document.getElementById(id);

const els = {
  suggestionList:  $("suggestionList"),
  kbDocCount:      $("kbDocCount"),
  apiStatusCard:   $("apiStatusCard"),
  apiStatusIcon:   $("apiStatusIcon"),
  apiStatusText:   $("apiStatusText"),
  sidebar:         $("sidebar"),
  sidebarToggle:   $("sidebarToggle"),
  clearBtn:        $("clearBtn"),
  chatContainer:   $("chatContainer"),
  welcomeScreen:   $("welcomeScreen"),
  messagesList:    $("messagesList"),
  messageInput:    $("messageInput"),
  sendBtn:         $("sendBtn"),
};

// ─────────────────────────────────────────────
// Initialization
// ─────────────────────────────────────────────
async function init() {
  await Promise.all([loadSuggestions(), loadHealth()]);
  setupListeners();
}

// ─────────────────────────────────────────────
// API: Load Suggestions
// ─────────────────────────────────────────────
async function loadSuggestions() {
  try {
    const res = await fetch("/api/suggestions");
    const data = await res.json();
    renderSuggestions(data.suggestions || []);
  } catch {
    renderSuggestions([
      "How do I make carbonara?",
      "What are egg substitutes for baking?",
      "Give me a vegan dinner idea",
    ]);
  }
}

function renderSuggestions(suggestions) {
  const shuffled = suggestions.sort(() => Math.random() - 0.5).slice(0, 6);
  els.suggestionList.innerHTML = shuffled
    .map(
      (s) =>
        `<button class="suggestion-btn" data-query="${escHtml(s)}">${escHtml(s)}</button>`
    )
    .join("");

  els.suggestionList.addEventListener("click", (e) => {
    const btn = e.target.closest(".suggestion-btn");
    if (btn) insertQuery(btn.dataset.query);
  });
}

// ─────────────────────────────────────────────
// API: Health / KB Stats + API status
// ─────────────────────────────────────────────
async function loadHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    els.kbDocCount.textContent = data.docs_loaded ?? "—";

    // Show API key status indicator in sidebar
    els.apiStatusCard.style.display = "";
    if (data.api_key_configured) {
      els.apiStatusIcon.textContent = "🟢";
      els.apiStatusText.textContent = "Ready";
      els.apiStatusText.style.color = "#4ade80";
    } else {
      els.apiStatusIcon.textContent = "🔴";
      els.apiStatusText.textContent = "Key not set";
      els.apiStatusText.style.color = "#f87171";
    }
  } catch {
    els.kbDocCount.textContent = "—";
  }
}

// ─────────────────────────────────────────────
// Event Listeners
// ─────────────────────────────────────────────
function setupListeners() {
  // Sidebar toggle
  els.sidebarToggle.addEventListener("click", toggleSidebar);

  // Clear conversation
  els.clearBtn.addEventListener("click", clearConversation);

  // Message input auto-resize
  els.messageInput.addEventListener("input", () => {
    autoResize(els.messageInput);
    enableSend();
  });

  // Send on Enter (Shift+Enter for newline)
  els.messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  // Send button
  els.sendBtn.addEventListener("click", sendMessage);

  // Welcome chips
  document.querySelectorAll(".welcome-chip").forEach((chip) => {
    chip.addEventListener("click", () => insertQuery(chip.dataset.query));
  });

  // Mobile: close sidebar on overlay click
  document.addEventListener("click", (e) => {
    if (e.target.classList.contains("sidebar-overlay") && window.innerWidth < 768) {
      closeSidebar();
    }
  });
}

// ─────────────────────────────────────────────
// Sidebar
// ─────────────────────────────────────────────
function toggleSidebar() {
  if (window.innerWidth < 768) {
    els.sidebar.classList.toggle("open");
    const existingOverlay = document.querySelector(".sidebar-overlay");
    if (els.sidebar.classList.contains("open")) {
      if (!existingOverlay) {
        const overlay = document.createElement("div");
        overlay.className = "sidebar-overlay";
        document.body.appendChild(overlay);
      }
    } else {
      existingOverlay?.remove();
    }
  } else {
    state.sidebarOpen = !state.sidebarOpen;
    els.sidebar.style.display = state.sidebarOpen ? "" : "none";
  }
}

function closeSidebar() {
  els.sidebar.classList.remove("open");
  document.querySelector(".sidebar-overlay")?.remove();
}

// ─────────────────────────────────────────────
// Send Message — no API key needed
// ─────────────────────────────────────────────
async function sendMessage() {
  const text = els.messageInput.value.trim();
  if (!text || state.isLoading) return;

  // Hide welcome screen
  hideWelcome();

  // Append user bubble
  appendUserBubble(text);

  // Clear input
  els.messageInput.value = "";
  autoResize(els.messageInput);
  enableSend();

  // Add to history
  state.chatHistory.push({ role: "user", content: text });

  // Show typing indicator
  const typingEl = appendTypingIndicator();
  state.isLoading = true;
  els.sendBtn.disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        history: state.chatHistory.slice(-10), // last 5 conversation turns
      }),
    });

    const data = await res.json();
    typingEl.remove();

    if (!res.ok) {
      appendErrorBubble(data.error || "Something went wrong. Please try again.");
    } else {
      appendAssistantBubble(data.response, data.sources || []);
      state.chatHistory.push({ role: "assistant", content: data.response });
    }
  } catch (err) {
    typingEl.remove();
    appendErrorBubble("Network error. Please check your connection.");
  } finally {
    state.isLoading = false;
    enableSend();
    scrollToBottom();
  }
}

// ─────────────────────────────────────────────
// Insert Query (from chips / suggestions)
// ─────────────────────────────────────────────
function insertQuery(query) {
  els.messageInput.value = query;
  autoResize(els.messageInput);
  enableSend();
  els.messageInput.focus();
  if (window.innerWidth < 768) closeSidebar();
}

// ─────────────────────────────────────────────
// Clear Conversation
// ─────────────────────────────────────────────
function clearConversation() {
  state.chatHistory = [];
  els.messagesList.innerHTML = "";
  showWelcome();
}

// ─────────────────────────────────────────────
// Render Helpers
// ─────────────────────────────────────────────

function hideWelcome() {
  if (els.welcomeScreen) els.welcomeScreen.style.display = "none";
}
function showWelcome() {
  if (els.welcomeScreen) els.welcomeScreen.style.display = "";
}

function appendUserBubble(text) {
  const group = document.createElement("div");
  group.className = "message-group msg-user";
  group.innerHTML = `<div class="bubble">${escHtml(text).replace(/\n/g, "<br>")}</div>`;
  els.messagesList.appendChild(group);
  scrollToBottom();
}

function appendAssistantBubble(text, sources) {
  const group = document.createElement("div");
  group.className = "message-group msg-assistant";

  const sourcesHtml = buildSourcesHtml(sources);

  group.innerHTML = `
    <div class="msg-assistant-header">
      <div class="assistant-avatar">👨‍🍳</div>
      <span class="assistant-name">Chef AI</span>
    </div>
    <div class="bubble">
      <div class="bubble-content">${markdownToHtml(text)}</div>
    </div>
    ${sourcesHtml}
  `;

  els.messagesList.appendChild(group);

  // Sources toggle
  const header = group.querySelector(".sources-header");
  const body   = group.querySelector(".sources-body");
  const toggle = group.querySelector(".sources-toggle");
  if (header && body) {
    header.addEventListener("click", () => {
      const isOpen = body.classList.toggle("expanded");
      toggle.classList.toggle("open", isOpen);
    });
  }

  scrollToBottom();
}

function buildSourcesHtml(sources) {
  if (!sources || sources.length === 0) return "";

  const items = sources
    .map(
      (s, i) => `
      <div class="source-item">
        <div class="source-rank">${i + 1}</div>
        <div class="source-info">
          <div class="source-title">${escHtml(s.title)}</div>
          <span class="source-category">${escHtml(s.category)}</span>
          ${s.meta ? `<div class="source-meta">${escHtml(s.meta)}</div>` : ""}
        </div>
      </div>`
    )
    .join("");

  return `
    <div class="sources-card">
      <div class="sources-header">
        <span class="sources-icon">📚</span>
        Retrieved from knowledge base (${sources.length} source${sources.length > 1 ? "s" : ""})
        <span class="sources-toggle">▼</span>
      </div>
      <div class="sources-body">${items}</div>
    </div>`;
}

function appendTypingIndicator() {
  const group = document.createElement("div");
  group.className = "message-group msg-assistant";
  group.innerHTML = `
    <div class="msg-assistant-header">
      <div class="assistant-avatar">👨‍🍳</div>
      <span class="assistant-name">Chef AI</span>
    </div>
    <div class="typing-indicator">
      <div class="typing-dots">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
      <span class="typing-label">Cooking up an answer…</span>
    </div>`;
  els.messagesList.appendChild(group);
  scrollToBottom();
  return group;
}

function appendErrorBubble(message) {
  const group = document.createElement("div");
  group.className = "message-group msg-assistant";
  group.innerHTML = `
    <div class="msg-assistant-header">
      <div class="assistant-avatar">⚠️</div>
      <span class="assistant-name" style="color:#f87171">Error</span>
    </div>
    <div class="error-bubble">
      <span class="error-icon">🚫</span>
      <span>${escHtml(message)}</span>
    </div>`;
  els.messagesList.appendChild(group);
  scrollToBottom();
}

// ─────────────────────────────────────────────
// Minimal Markdown → HTML converter
// ─────────────────────────────────────────────
function markdownToHtml(md) {
  if (!md) return "";

  let html = md
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm, "<h2>$1</h2>")
    .replace(/^# (.+)$/gm, "<h2>$1</h2>")
    .replace(/^---+$/gm, "<hr>")
    .replace(/^\d+\.\s+(.+)$/gm, "<li>$1</li>")
    .replace(/^[\*\-•]\s+(.+)$/gm, "<li>$1</li>")
    .replace(/(<li>.*<\/li>\n?)+/g, (match) => `<ul>${match}</ul>`)
    .replace(/\n\n+/g, "</p><p>")
    .replace(/\n/g, "<br>");

  if (!html.startsWith("<")) html = "<p>" + html + "</p>";

  html = html.replace(/<p><\/p>/g, "");
  html = html.replace(/<p>(<h[123]>|<ul>|<hr>)/g, "$1");
  html = html.replace(/(<\/h[123]>|<\/ul>|<hr>)<\/p>/g, "$1");

  return html;
}

// ─────────────────────────────────────────────
// Utilities
// ─────────────────────────────────────────────
function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 150) + "px";
}

function scrollToBottom() {
  requestAnimationFrame(() => {
    els.chatContainer.scrollTop = els.chatContainer.scrollHeight;
  });
}

function enableSend() {
  const hasText = els.messageInput.value.trim().length > 0;
  els.sendBtn.disabled = !hasText || state.isLoading;
}

// ─────────────────────────────────────────────
// Bootstrap
// ─────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", init);
