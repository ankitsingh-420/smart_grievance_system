async function loadDashboard() {
  const params = new URLSearchParams();
  for (const [id, key] of [["filterSearch","q"],["filterDept","department"],["filterPriority","priority"],["filterRisk","risk"],["filterStatus","status"]]) {
    const el = document.getElementById(id);
    if (el && !el.disabled && el.value.trim()) params.set(key, el.value.trim());
  }
  const tbody = document.getElementById("dashboardBody");
  tbody.innerHTML = '<tr><td colspan="7" class="muted" style="text-align:center;">Refreshing...</td></tr>';
  const res = await fetch("/api/complaints?" + params.toString());
  const data = await res.json();
  if (!res.ok) { tbody.innerHTML = `<tr><td colspan="7" class="text-danger" style="text-align:center;">${data.error || "Unauthorized"}</td></tr>`; return; }
  if (!data.complaints.length) { tbody.innerHTML = '<tr><td colspan="7" class="muted" style="text-align:center;">No grievances match your filter criteria.</td></tr>'; return; }

  tbody.innerHTML = data.complaints.map(t => {
    const flags = (t.forensic_flags || []).slice(0, 2).map(f => `<div class="small text-danger">${f}</div>`).join("");
    const dupBadge = t.is_duplicate ? `<div class="small" style="color:#d97706;font-weight:700;">Dup of ${t.duplicate_of} (${t.duplicate_score}%)</div>` : "";
    const qaBadge = (t.qa_score !== null && t.qa_score !== undefined) ? `<div class="small text-success">AI QA: ${t.qa_score}/100</div>` : "";
    let slaBadge = `<div class="small muted">SLA: ${t.sla_hours}h</div>`;
    if (t.is_escalated) slaBadge = `<div class="small text-danger">SLA Breached / Escalated</div>`;
    else if (t.sla_risk) slaBadge = `<div class="small" style="color:#d97706;font-weight:700;">At SLA Risk (${t.sla_risk.elapsed_pct}% elapsed)</div>`;

    const reassignBtn = window.IS_ADMIN ? `<button class="btn btn-sm" style="background:#0284c7;color:#fff;" onclick="reassignDept('${t.ticket_id}')">Reassign Dept</button>` : "";
    return `<tr>
      <td><a href="/track?ticket_id=${t.ticket_id}" class="ticket-link">${t.ticket_id}</a><div class="small muted">${t.channel || 'Portal'}</div><div class="small muted">${t.created_at.slice(0, 16)}</div></td>
      <td><strong>${t.title}</strong><div class="small muted">${t.location_text} &bull; by ${t.citizen_name}</div></td>
      <td><div><strong>${t.department}</strong></div><div class="small muted">${t.assigned_officer}</div></td>
      <td><span class="badge badge-${t.priority.toLowerCase()}">${t.priority} (${t.priority_score})</span>${slaBadge}</td>
      <td><span class="badge badge-risk-${t.fake_risk_level.toLowerCase()}">${t.authenticity_score}/100 (${t.fake_risk_level})</span>${qaBadge}${dupBadge}${flags}</td>
      <td><span class="status-pill">${t.status}</span></td>
      <td><div class="action-btns">
        <button class="btn btn-sm" style="background:linear-gradient(135deg,#6366f1,#0d9488);color:#fff;" onclick="aiDraftReply('${t.ticket_id}')">AI Draft Reply</button>
        <button class="btn btn-sm btn-secondary" onclick="updateStatus('${t.ticket_id}', 'Field Inspection')">Field Inspect</button>
        <button class="btn btn-sm btn-primary" onclick="openQaModal('${t.ticket_id}')">Resolve + QA Photo</button>
        ${t.is_duplicate ? `<button class="btn btn-sm" style="background:#f59e0b;color:#fff;" onclick="updateStatus('${t.ticket_id}', 'Merged Duplicate')">Merge Dup</button>` : ""}
        ${reassignBtn}
        <button class="btn btn-sm" style="background:#ef4444;color:#fff;" onclick="updateStatus('${t.ticket_id}', 'Rejected (Fake)')">Reject Fake</button>
      </div></td></tr>`;
  }).join("");
}

function openQaModal(tid) {
  document.getElementById("qaTicketId").value = tid;
  document.getElementById("qaModalTitle").textContent = `Resolve ${tid} + AI Work Verification`;
  document.getElementById("qaModal").classList.remove("hidden");
}
function closeQaModal() {
  document.getElementById("qaModal").classList.add("hidden");
}

document.getElementById("qaResolveForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const tid = document.getElementById("qaTicketId").value;
  const res = await fetch(`/api/complaints/${tid}/resolve-qa`, { method: "POST", body: new FormData(e.target) });
  const data = await res.json();
  if (res.ok) {
    alert(data.message + "\n" + data.qa.qa_notes);
    closeQaModal();
    e.target.reset();
    loadDashboard();
  } else alert(data.error || "QA Resolution failed.");
});

async function updateStatus(ticketId, status) {
  const notes = prompt(`Optional officer note for marking ${ticketId} as "${status}":`, "");
  if (notes === null) return;
  const res = await fetch(`/api/complaints/${ticketId}/status`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, notes }),
  });
  const data = await res.json();
  if (res.ok) loadDashboard(); else alert(data.error || "Failed to update status.");
}

async function reassignDept(ticketId) {
  const list = window.ALL_DEPTS.map((d, i) => `${i + 1}. ${d}`).join("\n");
  const choice = prompt(`Select new department number for ${ticketId}:\n${list}`);
  if (!choice) return;
  const idx = parseInt(choice, 10) - 1;
  if (isNaN(idx) || idx < 0 || idx >= window.ALL_DEPTS.length) { alert("Invalid selection."); return; }
  const res = await fetch(`/api/complaints/${ticketId}/reassign`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ department: window.ALL_DEPTS[idx] }),
  });
  const data = await res.json();
  if (res.ok) { alert(data.message); loadDashboard(); } else alert(data.error || "Reassign failed.");
}

async function aiDraftReply(ticketId) {
  const res = await fetch(`/api/complaints/${ticketId}/ai-draft`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) { alert(data.error || "Failed to generate AI draft."); return; }
  const edited = prompt(`[${data.engine}]\nReview/edit the AI-drafted response for ${ticketId}. Click OK to save & mark In Progress:`, data.draft);
  if (edited === null) return;
  const upd = await fetch(`/api/complaints/${ticketId}/status`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: "In Progress", notes: edited }),
  });
  if (upd.ok) loadDashboard();
}

document.getElementById("refreshBtn").addEventListener("click", loadDashboard);
["filterDept", "filterPriority", "filterRisk", "filterStatus"].forEach(id => {
  const el = document.getElementById(id);
  if (el) el.addEventListener("change", loadDashboard);
});
loadDashboard();
