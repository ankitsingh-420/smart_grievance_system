let map, marker;
const defaultLat = 31.6340, defaultLng = 74.8723;
function initSubmitMap() {
  map = L.map("submitMap").setView([defaultLat, defaultLng], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
  marker = L.marker([defaultLat, defaultLng], { draggable: true }).addTo(map);
  marker.on("dragend", () => { const p = marker.getLatLng(); updateCoords(p.lat, p.lng); });
  map.on("click", (e) => { marker.setLatLng(e.latlng); updateCoords(e.latlng.lat, e.latlng.lng); });
}
function updateCoords(lat, lng) {
  document.getElementById("latitude").value = lat.toFixed(6);
  document.getElementById("longitude").value = lng.toFixed(6);
  document.getElementById("coordsDisplay").textContent = `Pinned: ${lat.toFixed(4)}, ${lng.toFixed(4)}`;
}
document.getElementById("useGpsBtn").addEventListener("click", () => {
  if (!navigator.geolocation) { alert("Geolocation not supported."); return; }
  navigator.geolocation.getCurrentPosition(
    (pos) => { const { latitude, longitude } = pos.coords; map.setView([latitude, longitude], 15); marker.setLatLng([latitude, longitude]); updateCoords(latitude, longitude); },
    () => alert("Could not fetch GPS location. Please click directly on the map.")
  );
});
document.getElementById("image").addEventListener("change", (e) => {
  const file = e.target.files[0], wrap = document.getElementById("imagePreviewWrap");
  if (file) { const reader = new FileReader(); reader.onload = (ev) => { document.getElementById("imagePreview").src = ev.target.result; wrap.classList.remove("hidden"); }; reader.readAsDataURL(file); }
  else { wrap.classList.add("hidden"); }
});
let debounceTimer;
async function runLivePreview() {
  const title = document.getElementById("title").value.trim(), description = document.getElementById("description").value.trim(), location_text = document.getElementById("location_text").value.trim();
  const box = document.getElementById("livePreviewContent");
  if (title.length + description.length < 12) { box.innerHTML = '<div class="muted">Keep typing to activate real-time AI classification...</div>'; return; }
  try {
    const res = await fetch("/api/ai/preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title, description, location_text }) });
    const data = await res.json();
    if (!data.ready) return;
    const c = data.classification, s = data.sentiment;
    const confPct = Math.round(c.confidence * 100);
    box.innerHTML = `<div><strong>Predicted Department:</strong> ${c.department}</div><div class="small muted" style="margin-top:4px;">ML Confidence: ${confPct}%</div><div class="meter-bar"><div class="meter-fill" style="width:${confPct}%"></div></div><div style="margin-top:8px;"><strong>Zonal Office:</strong> ${c.zonal_office}</div><div style="margin-top:6px;"><strong>Priority:</strong> <span class="badge badge-${s.priority.toLowerCase()}">${s.priority} (${s.priority_score}/100)</span></div><div style="margin-top:4px;"><strong>Sentiment:</strong> ${s.sentiment_label}</div><div style="margin-top:4px;"><strong>Estimated SLA:</strong> ${c.sla_hours} hours</div>`;
  } catch (err) {}
}
["title", "description", "location_text"].forEach((id) => { document.getElementById(id).addEventListener("input", () => { clearTimeout(debounceTimer); debounceTimer = setTimeout(runLivePreview, 400); }); });
document.getElementById("grievanceForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("submitBtn"); btn.disabled = true; btn.textContent = "Running AI Forensics & Routing...";
  try {
    const res = await fetch("/api/complaints", { method: "POST", body: new FormData(e.target) });
    const data = await res.json();
    if (!res.ok) { alert(data.error || "Submission failed."); return; }
    const t = data.ticket, dup = data.ai_report.duplicate, auth = data.ai_report.authenticity;
    const modal = document.getElementById("resultModal"); modal.classList.remove("hidden");
    document.getElementById("resultContent").innerHTML = `
      <h2>✅ Grievance Registered: ${t.ticket_id}</h2>
      <p class="muted">Processed in real time by the AI Classification, Deduplication & Forensics Engine.</p>
      <div class="info-grid" style="margin:1rem 0;">
        <div class="info-box"><div class="small muted">Department</div><strong>${t.department}</strong></div>
        <div class="info-box"><div class="small muted">Assigned Officer</div><strong>${t.assigned_officer}</strong></div>
        <div class="info-box"><div class="small muted">Priority & SLA</div><strong>${t.priority} (${t.sla_hours}h SLA)</strong></div>
        <div class="info-box"><div class="small muted">Authenticity Score</div><strong>${auth.authenticity_score}/100 (${auth.fake_risk_level} Risk)</strong></div>
      </div>
      ${dup.is_duplicate ? `<div class="alert-warn"><strong>⚠️ Possible Duplicate (${dup.duplicate_score}% match):</strong> Matches existing ticket <strong>${dup.duplicate_of}</strong>.</div>` : ""}
      ${auth.forensic_flags.length ? `<div class="alert-danger" style="margin-top:.75rem;"><strong>🔍 Forensics Alerts:</strong><ul>${auth.forensic_flags.map(f => `<li>${f}</li>`).join("")}</ul></div>` : ""}
      <div style="margin-top:1.25rem;display:flex;gap:.75rem;flex-wrap:wrap;"><a href="/track?ticket_id=${t.ticket_id}" class="btn btn-primary">Track This Ticket Live</a><a href="/dashboard" class="btn btn-secondary">View in Officer Dashboard</a></div>`;
    modal.scrollIntoView({ behavior: "smooth" });
    e.target.reset();
    document.getElementById("imagePreviewWrap").classList.add("hidden");
  } catch (err) { alert("Network error: " + err.message); }
  finally { btn.disabled = false; btn.textContent = "Run AI Verification & Submit Grievance"; }
});
initSubmitMap();


// Voice AI Speech-to-Text (Web Speech API - English & Hindi)
const voiceBtn = document.getElementById("voiceBtn");
const voiceStatus = document.getElementById("voiceStatus");
if (voiceBtn) {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    voiceBtn.addEventListener("click", () => alert("Voice AI requires Chrome or Edge browser with microphone access."));
  } else {
    const recognition = new SpeechRecognition();
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    let listening = false;
    voiceBtn.addEventListener("click", () => {
      if (listening) { recognition.stop(); return; }
      recognition.lang = document.getElementById("voiceLang").value || "en-IN";
      recognition.start();
      listening = true;
      voiceBtn.textContent = "Listening... (Click to Stop)";
      voiceStatus.textContent = "Voice AI active — speak your grievance clearly...";
    });
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      const descEl = document.getElementById("description");
      const titleEl = document.getElementById("title");
      descEl.value = (descEl.value ? descEl.value + " " : "") + transcript;
      if (!titleEl.value.trim()) titleEl.value = transcript.slice(0, 68);
      voiceStatus.textContent = "Voice AI transcribed & triggered live NLP classification.";
      runLivePreview();
    };
    recognition.onend = () => { listening = false; voiceBtn.innerHTML = '<i data-lucide="mic" width="15" height="15"></i> Speak Complaint'; if (window.lucide) lucide.createIcons(); };
    recognition.onerror = (e) => { listening = false; voiceStatus.textContent = "Voice AI error: " + e.error; };
  }
}
