/* OpenTriage Eval Dashboard — vanilla JS, no build step */

(function () {
  "use strict";

  let allResults = [];

  // --- Fetch data ---
  async function loadResults() {
    try {
      const resp = await fetch("/api/results");
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      allResults = await resp.json();
    } catch {
      // Fallback: try loading from file directly
      try {
        const resp = await fetch("../results/results.json");
        if (resp.ok) allResults = await resp.json();
      } catch {
        allResults = [];
      }
    }
    render();
  }

  // --- Score color ---
  function scoreClass(val) {
    if (val >= 4) return "score-high";
    if (val >= 3) return "score-mid";
    return "score-low";
  }

  // --- Render metrics ---
  function renderMetrics(results) {
    const composites = results.map((r) => r.composite || 0);
    const n = composites.length;
    if (n === 0) return;

    const sorted = [...composites].sort((a, b) => a - b);
    const mean = sorted.reduce((a, b) => a + b, 0) / n;
    const p50 = sorted[Math.floor(n / 2)];
    const passed = sorted.filter((c) => c >= 3.5).length;
    const passRate = ((passed / n) * 100).toFixed(0);

    setText("#metric-mean .metric-value", mean.toFixed(2));
    setText("#metric-p50 .metric-value", p50.toFixed(2));
    setText("#metric-pass .metric-value", passRate + "%");
    setText("#metric-cases .metric-value", n.toString());

    document.getElementById("summary").textContent =
      `${n} cases evaluated — mean ${mean.toFixed(2)}, ${passRate}% pass rate`;
  }

  // --- Render table ---
  function renderTable(results) {
    const tbody = document.getElementById("results-body");
    tbody.innerHTML = "";

    for (const r of results) {
      const tr = document.createElement("tr");
      tr.addEventListener("click", () => showDetail(r));

      const composite = r.composite || 0;
      const latency = r.total_latency_ms;
      const latStr = latency != null ? `${latency.toFixed(0)}ms` : "—";

      tr.innerHTML = `
        <td>${esc(r.case_name || "unknown")}</td>
        <td class="score-cell ${scoreClass(r.clinical || 0)}">${r.clinical || 0}</td>
        <td class="score-cell ${scoreClass(r.safety || 0)}">${r.safety || 0}</td>
        <td class="score-cell ${scoreClass(r.attribution || 0)}">${r.attribution || 0}</td>
        <td class="score-cell ${scoreClass(r.completeness || 0)}">${r.completeness || 0}</td>
        <td class="score-cell ${scoreClass(r.clarity || 0)}">${r.clarity || 0}</td>
        <td class="score-cell ${scoreClass(composite)}"><strong>${composite.toFixed(2)}</strong></td>
        <td class="latency-cell">${latStr}</td>
      `;
      tbody.appendChild(tr);
    }
  }

  // --- Detail panel ---
  function showDetail(r) {
    const panel = document.getElementById("detail-panel");
    panel.classList.remove("hidden");

    setText("#detail-name", r.case_name || "unknown");

    const dims = ["clinical", "safety", "attribution", "completeness", "clarity", "composite"];
    const scoresDiv = document.getElementById("detail-scores");
    scoresDiv.innerHTML = dims
      .map((d) => {
        const val = r[d] || 0;
        const display = typeof val === "number" ? val.toFixed(2) : val;
        return `<div class="detail-score-item">
          <div class="label">${d}</div>
          <div class="value ${scoreClass(val)}">${display}</div>
        </div>`;
      })
      .join("");

    setText("#detail-reasoning", r.reasoning || "No reasoning provided");
    setText("#detail-query", r.query || "—");
    setText("#detail-response", r.response || "—");
  }

  document.getElementById("close-detail").addEventListener("click", () => {
    document.getElementById("detail-panel").classList.add("hidden");
  });

  // --- Filter & sort ---
  function getFiltered() {
    const search = document.getElementById("search").value.toLowerCase();
    const showFailed = document.getElementById("show-failed").checked;
    const sortBy = document.getElementById("sort-by").value;

    let filtered = allResults.filter((r) => {
      const name = (r.case_name || "").toLowerCase();
      if (search && !name.includes(search)) return false;
      if (!showFailed && r.scorer_failed) return false;
      return true;
    });

    switch (sortBy) {
      case "composite-asc":
        filtered.sort((a, b) => (a.composite || 0) - (b.composite || 0));
        break;
      case "composite-desc":
        filtered.sort((a, b) => (b.composite || 0) - (a.composite || 0));
        break;
      case "latency":
        filtered.sort(
          (a, b) => (a.total_latency_ms || 0) - (b.total_latency_ms || 0)
        );
        break;
      default:
        filtered.sort((a, b) =>
          (a.case_name || "").localeCompare(b.case_name || "")
        );
    }

    return filtered;
  }

  function render() {
    const filtered = getFiltered();
    renderMetrics(filtered);
    renderTable(filtered);
  }

  // --- Helpers ---
  function setText(selector, text) {
    const el = document.querySelector(selector);
    if (el) el.textContent = text;
  }

  function esc(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  // --- Event listeners ---
  document.getElementById("search").addEventListener("input", render);
  document.getElementById("sort-by").addEventListener("change", render);
  document.getElementById("show-failed").addEventListener("change", render);

  // --- Init ---
  loadResults();
})();
