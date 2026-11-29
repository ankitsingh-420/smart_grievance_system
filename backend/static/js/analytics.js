async function loadAnalytics() {
  const res = await fetch("/api/analytics");
  const data = await res.json();
  const s = data.summary;
  document.getElementById("analyticsKpis").innerHTML = `
    <div class="kpi-card"><div class="kpi-value">${s.total}</div><div class="kpi-label">Total Complaints</div></div>
    <div class="kpi-card kpi-success"><div class="kpi-value">${s.resolution_rate}%</div><div class="kpi-label">Resolution Rate (${s.resolved}/${s.total})</div></div>
    <div class="kpi-card kpi-info"><div class="kpi-value">${s.avg_qa_score}/100</div><div class="kpi-label">Avg AI QA Closure Score</div></div>
    <div class="kpi-card kpi-danger"><div class="kpi-value">${s.fake_flagged}</div><div class="kpi-label">Fake / Manipulated Flagged</div></div>
    <div class="kpi-card kpi-warn"><div class="kpi-value">★ ${s.avg_rating}</div><div class="kpi-label">Citizen Rating (Reopen: ${s.reopen_rate}%)</div></div>`;
  document.getElementById("insightsList").innerHTML = data.predictive_insights.map(i => `<li>${i}</li>`).join("");

  // Proactive SLA Risk Watchlist
  const slaBody = document.getElementById("slaRiskBody");
  if (data.sla_risks && data.sla_risks.length) {
    slaBody.innerHTML = data.sla_risks.map(r => `
      <tr>
        <td><a href="/track?ticket_id=${r.ticket_id}" class="ticket-link">${r.ticket_id}</a></td>
        <td>${r.department}</td>
        <td><span class="badge badge-${r.priority.toLowerCase()}">${r.priority}</span></td>
        <td><strong>${r.elapsed_pct}%</strong></td>
        <td><span class="badge badge-risk-high">${r.risk_score}/100</span></td>
        <td class="small">${r.recommendation}</td>
      </tr>`).join("");
  } else {
    slaBody.innerHTML = '<tr><td colspan="6" class="text-success" style="text-align:center;">All active tickets are safely within SLA limits.</td></tr>';
  }

  // 30-Day Forecast Line Chart
  if (data.forecast) {
    new Chart(document.getElementById("forecastChart"), {
      type: "line",
      data: {
        labels: data.forecast.labels,
        datasets: [{
          label: "Projected Total Complaints / Week",
          data: data.forecast.total_projected,
          borderColor: "#0d9488",
          backgroundColor: "rgba(13,148,136,0.16)",
          fill: true,
          tension: 0.35,
        }]
      }
    });
  }

  // Multi-Channel Chart
  if (data.by_channel) {
    new Chart(document.getElementById("channelChart"), {
      type: "doughnut",
      data: {
        labels: Object.keys(data.by_channel),
        datasets: [{ data: Object.values(data.by_channel), backgroundColor: ["#0d9488","#0284c7","#6366f1","#f59e0b","#ef4444","#10b981","#8b5cf6","#64748b"] }]
      }
    });
  }

  new Chart(document.getElementById("deptChart"), { type: "bar", data: { labels: Object.keys(data.by_department), datasets: [{ label: "Complaints", data: Object.values(data.by_department), backgroundColor: "#0d9488", borderRadius: 6 }] }, options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } } } });
  new Chart(document.getElementById("priorityChart"), { type: "doughnut", data: { labels: Object.keys(data.by_priority), datasets: [{ data: Object.values(data.by_priority), backgroundColor: ["#ef4444", "#f97316", "#0284c7", "#94a3b8"] }] } });
  new Chart(document.getElementById("riskChart"), { type: "pie", data: { labels: ["Low Risk (Authentic)", "Medium Risk", "High Fake Risk"], datasets: [{ data: [data.by_risk.Low, data.by_risk.Medium, data.by_risk.High], backgroundColor: ["#10b981", "#f59e0b", "#ef4444"] }] } });
  new Chart(document.getElementById("statusChart"), { type: "bar", data: { labels: Object.keys(data.by_status), datasets: [{ label: "Tickets", data: Object.values(data.by_status), backgroundColor: "#0f2942", borderRadius: 6 }] }, options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { stepSize: 1 } } } } });

  const mlBody = document.getElementById("mlMetricsBody");
  if (mlBody && data.ml_models) {
    mlBody.innerHTML = Object.entries(data.ml_models).map(([name, m]) => `
      <tr>
        <td><strong>${name.replace(/_/g, " ").toUpperCase()}</strong></td>
        <td>${m.algorithm}</td>
        <td>${m.train_samples} / ${m.test_samples} (${m.classes} classes)</td>
        <td><span class="badge badge-risk-low">${m.accuracy}%</span></td>
        <td><span class="badge badge-risk-low">${m.macro_f1}%</span></td>
      </tr>`).join("");
  }

  const map = L.map("hotspotMap").setView([31.6340, 74.8723], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
  const colorMap = { Critical: "#ef4444", High: "#f97316", Medium: "#0284c7", Low: "#64748b" };
  data.hotspots.forEach(h => {
    L.circleMarker([h.lat, h.lng], { radius: 10, fillColor: colorMap[h.priority] || "#0284c7", color: "#fff", weight: 2, opacity: 1, fillOpacity: 0.85 })
      .addTo(map).bindPopup(`<strong>${h.ticket_id}</strong><br>${h.title}<br><em>${h.department}</em><br>Priority: <strong>${h.priority}</strong> | Status: ${h.status}<br><a href="/track?ticket_id=${h.ticket_id}">Open Tracker</a>`);
  });
}
loadAnalytics();
