const sessionId = "session_" + Date.now();
let isProcessing = false;

const chatMessages = document.getElementById("chatMessages");
const chatInputArea = document.getElementById("chatInputArea");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const startBtn = document.getElementById("startBtn");
const newSessionBtn = document.getElementById("newSessionBtn");
const welcomeScreen = document.getElementById("welcomeScreen");
const downloadSection = document.getElementById("downloadSection");
const downloadLink = document.getElementById("downloadLink");

// Markdown-aehnliche Formatierung
function formatText(text) {
    let html = text
        // Headers
        .replace(/^### (.+)$/gm, "<h3>$1</h3>")
        .replace(/^## (.+)$/gm, "<h2>$1</h2>")
        .replace(/^# (.+)$/gm, "<h1>$1</h1>")
        // Bold
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        // Italic
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
        // Horizontal rule
        .replace(/^---$/gm, "<hr>")
        // Bullet lists
        .replace(/^- (.+)$/gm, "<li>$1</li>")
        // Numbered lists
        .replace(/^\d+\. (.+)$/gm, "<li>$1</li>");

    // Wrap consecutive <li> in <ul>
    html = html.replace(/((?:<li>.*<\/li>\n?)+)/g, "<ul>$1</ul>");

    // Paragraphs
    html = html
        .split("\n\n")
        .map(p => {
            p = p.trim();
            if (!p) return "";
            if (p.startsWith("<h") || p.startsWith("<ul") || p.startsWith("<hr")) return p;
            return "<p>" + p.replace(/\n/g, "<br>") + "</p>";
        })
        .join("");

    return html;
}

function addMessage(role, text) {
    const msgDiv = document.createElement("div");
    msgDiv.className = "message message-" + role;

    const avatar = role === "assistant" ? "L" : "S";
    const sender = role === "assistant" ? "Assistent" : "Sie";

    msgDiv.innerHTML =
        '<div class="message-avatar">' + avatar + "</div>" +
        '<div class="message-content">' +
        '<div class="message-sender">' + sender + "</div>" +
        '<div class="message-text">' + (role === "user" ? "<p>" + escapeHtml(text) + "</p>" : formatText(text)) + "</div>" +
        "</div>";

    chatMessages.appendChild(msgDiv);
    scrollToBottom();
}

function addToolNotification(text) {
    const div = document.createElement("div");
    div.className = "tool-notification";
    div.innerHTML = "<span>" + text + "</span>";
    chatMessages.appendChild(div);
    scrollToBottom();
}

function showTyping() {
    const div = document.createElement("div");
    div.className = "typing-indicator";
    div.id = "typingIndicator";
    div.innerHTML =
        '<div class="message-avatar" style="background: var(--primary); color: white;">L</div>' +
        '<div class="typing-dots"><span></span><span></span><span></span></div>';
    chatMessages.appendChild(div);
    scrollToBottom();
}

function hideTyping() {
    const el = document.getElementById("typingIndicator");
    if (el) el.remove();
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function setProcessing(state) {
    isProcessing = state;
    sendBtn.disabled = state;
    userInput.disabled = state;
    if (!state) userInput.focus();
}

function updateSteps(stepNum) {
    for (let i = 1; i <= 5; i++) {
        const step = document.getElementById("step" + i);
        step.classList.remove("active", "completed");
        if (i < stepNum) step.classList.add("completed");
        else if (i === stepNum) step.classList.add("active");
    }
}

function detectStep(text) {
    const lower = text.toLowerCase();
    if (lower.includes("checkliste") && (lower.includes("erstellt") || lower.includes("generiert"))) {
        updateSteps(5);
    } else if (lower.includes("ueberwachung") || lower.includes("laufende pflicht")) {
        updateSteps(5);
    } else if (lower.includes("checkliste") || lower.includes("word-dokument") || lower.includes("dokument erstell")) {
        updateSteps(4);
    } else if (lower.includes("limitantrag") || lower.includes("akv") || lower.includes("empfehl") || lower.includes("versicherung")) {
        updateSteps(3);
    } else if (lower.includes("risiko") || lower.includes("sitzland") || lower.includes("sanktion") || lower.includes("volumen-kategorie")) {
        updateSteps(2);
    } else {
        updateSteps(1);
    }
}

async function startSession() {
    welcomeScreen.style.display = "none";
    chatInputArea.style.display = "block";
    showTyping();
    updateSteps(1);

    try {
        const res = await fetch("/api/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId }),
        });
        const data = await res.json();
        hideTyping();

        if (data.error) {
            addMessage("assistant", "Fehler: " + data.error);
        } else {
            addMessage("assistant", data.response);
            detectStep(data.response);
        }
    } catch (err) {
        hideTyping();
        addMessage("assistant", "Verbindungsfehler. Bitte pruefen Sie ob der Server laeuft.");
    }

    userInput.focus();
}

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text || isProcessing) return;

    addMessage("user", text);
    userInput.value = "";
    userInput.style.height = "auto";
    setProcessing(true);
    showTyping();

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text, session_id: sessionId }),
        });
        const data = await res.json();
        hideTyping();

        if (data.error) {
            addMessage("assistant", "Fehler: " + data.error);
        } else {
            if (data.generated_file) {
                addToolNotification("Checkliste wurde erstellt!");
                downloadSection.style.display = "block";
                downloadLink.href = "/api/download/" + encodeURIComponent(data.generated_file);
            }
            addMessage("assistant", data.response);
            detectStep(data.response);
        }
    } catch (err) {
        hideTyping();
        addMessage("assistant", "Verbindungsfehler. Bitte versuchen Sie es erneut.");
    }

    setProcessing(false);
}

// Event Listeners
startBtn.addEventListener("click", startSession);

newSessionBtn.addEventListener("click", function () {
    location.reload();
});

sendBtn.addEventListener("click", sendMessage);

userInput.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// Auto-resize textarea
userInput.addEventListener("input", function () {
    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 120) + "px";
});
