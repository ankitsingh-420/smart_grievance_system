if (window.lucide) lucide.createIcons();

const themeBtn = document.getElementById("themeToggle");
if (themeBtn) {
  const syncIcon = () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    themeBtn.innerHTML = `<i data-lucide="${isDark ? 'sun' : 'moon'}" width="17" height="17"></i>`;
    if (window.lucide) lucide.createIcons();
  };
  syncIcon();
  themeBtn.addEventListener("click", () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    if (isDark) {
      document.documentElement.removeAttribute("data-theme");
      localStorage.setItem("sg_theme", "light");
    } else {
      document.documentElement.setAttribute("data-theme", "dark");
      localStorage.setItem("sg_theme", "dark");
    }
    syncIcon();
  });
}

const chatLauncher = document.getElementById("chatLauncher");
const chatBox = document.getElementById("chatBox");
const chatClose = document.getElementById("chatClose");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");
const chatSuggestions = document.getElementById("chatSuggestions");
if (chatLauncher) {
  chatLauncher.addEventListener("click", () => chatBox.classList.toggle("hidden"));
  chatClose.addEventListener("click", () => chatBox.classList.add("hidden"));
}
function appendMsg(text, role) {
  const div = document.createElement("div");
  div.className = `chat-msg ${role}`;
  div.innerHTML = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}
async function sendQuickChat(text) {
  chatBox.classList.remove("hidden");
  appendMsg(text, "user");
  try {
    const res = await fetch("/api/chatbot", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: text }) });
    const data = await res.json();
    appendMsg(data.reply, "bot");
    if (data.suggestions && data.suggestions.length) {
      chatSuggestions.innerHTML = data.suggestions.map((s) => `<button class="chip" onclick="sendQuickChat('${s.replace(/'/g, "\\'")}')">${s}</button>`).join("");
    }
  } catch (e) { appendMsg("Unable to reach AI assistant right now.", "bot"); }
}
if (chatForm) {
  chatForm.addEventListener("submit", (e) => { e.preventDefault(); const txt = chatInput.value.trim(); if (!txt) return; chatInput.value = ""; sendQuickChat(txt); });
}
