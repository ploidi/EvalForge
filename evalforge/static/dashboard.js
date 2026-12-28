const byId = (id) => document.getElementById(id);
const percent = (value) => `${(value * 100).toFixed(0)}%`;
const money = (value) => value == null ? "Unknown" : `$${value.toFixed(6)}`;
const label = {pass: "Pass", fail: "Fail", timeout: "Timeout", error: "Error",
  regression: "Regression", improvement: "Improvement", unchanged: "Unchanged", status_changed: "Status changed"};
const pageSize = 100;
let history = [];
let comparison;
let revision = 0;

function el(tag, value, className) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function chip(status) {
  return el("span", label[status], `change ${status}`);
}

function notice(message = "", error = false) {
  const box = byId("notice");
  box.textContent = message;
  box.classList.toggle("error", error);
  box.hidden = !message;
}

async function api(path, body) {
  const response = await fetch(path, body ? {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
  } : {});
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : `Request failed (${response.status}).`);
  }
  return response.json();
}

function options(select, rows, placeholder) {
  const nodes = rows.map((row) => new Option(row.label, row.id));
  if (placeholder) nodes.unshift(new Option(placeholder, ""));
  select.replaceChildren(...nodes);
}

function tableRow(values) {
  const row = el("tr");
  for (const value of values) {
    const cell = el("td");
    cell.append(value);
    row.append(cell);
  }
  return row;
}

function emptyRow(message, columns) {
  const row = tableRow([message]);
  row.firstElementChild.colSpan = columns;
  return row;
}

function renderHistory(baseline, candidate) {
  const entries = history.map((run) => ({
    id: run.id, label: `${run.prompt} · ${run.provider.label} · ${run.id.slice(0, 6)}`,
  }));
  for (const [id, selected] of [["baseline", baseline], ["candidate", candidate]]) {
    options(byId(id), entries, "Select a run");
    byId(id).value = selected || "";
  }
  const rows = history.map((run) => {
    const exports = el("div", undefined, "export-links");
    for (const kind of ["json", "csv"]) {
      const link = el("a", kind.toUpperCase());
      link.href = `/api/runs/${run.id}/export/${kind}`;
      link.setAttribute("aria-label", `Download ${kind.toUpperCase()} for ${run.prompt} ${run.id.slice(0, 6)}`);
      exports.append(link);
    }
    return tableRow([`${run.prompt} · ${run.provider.label} · ${run.id.slice(0, 6)}`,
      run.dataset, percent(run.metrics.success_rate), new Date(run.created_at).toLocaleString(), exports]);
  });
  byId("history-rows").replaceChildren(...(rows.length ? rows : [emptyRow("No completed runs yet.", 5)]));
}

async function refreshHistory(baseline, candidate) {
  history = await api("/api/runs");
  byId("more-history").hidden = history.length < pageSize;
  const latest = history[0];
  const previous = latest && history.find((run) => run.id !== latest.id && run.dataset === latest.dataset);
  renderHistory(baseline ?? previous?.id, candidate ?? latest?.id);
  await selectComparison();
}

async function selectComparison() {
  const request = ++revision;
  const baseline = byId("baseline").value;
  const candidate = byId("candidate").value;
  notice();
  comparison = undefined;
  byId("comparison").hidden = true;
  byId("empty").hidden = Boolean(baseline && candidate);
  if (!baseline || !candidate) return;
  try {
    const result = await api(`/api/compare?${new URLSearchParams({baseline, candidate})}`);
    if (request !== revision) return;
    comparison = result;
    byId("filter").value = result.regressions ? "regression" : "all";
    renderComparison(result);
    byId("comparison").hidden = false;
  } catch (error) {
    if (request === revision) notice(error.message, true);
  }
}

function renderComparison(result) {
  const query = new URLSearchParams({baseline: result.baseline.id, candidate: result.candidate.id});
  for (const kind of ["json", "csv"]) byId(`compare-${kind}`).href = `/api/compare/export/${kind}?${query}`;
  const base = result.baseline.metrics;
  const next = result.candidate.metrics;
  const ms = (value) => value == null ? "Unknown" : `${value} ms`;
  const delta = Math.round(result.success_delta * 100);
  const cards = [
    ["Task success", percent(next.success_rate), `${next.counts.pass}/${next.total} passed · ${percent(base.success_rate)} baseline`],
    ["Answer accuracy", percent(next.accuracy_rate), `${percent(base.accuracy_rate)} baseline`],
    ["Format compliance", percent(next.format_rate), `${percent(base.format_rate)} baseline`],
    ["Call error rate", percent(next.error_rate), `${next.counts.timeout} timeout · ${next.counts.error} error`],
    ["Regressed cases", String(result.regressions), `${result.improvements} improvements`],
  ];
  byId("metrics").replaceChildren(...cards.map(([name, value, detail], index) => {
    const card = el("article", undefined, "panel metric");
    const valueNode = el("div", value, "value");
    card.append(el("div", name, "name"), valueNode, el("div", detail, "detail"));
    if (index === 0) {
      const change = el("span", `${delta > 0 ? "+" : ""}${delta} pp`,
        `change ${delta < 0 ? "negative" : delta > 0 ? "positive" : "neutral"}`);
      card.append(change);
    }
    return card;
  }));
  renderChart(result.baseline.results, result.candidate.results);
  const breakdown = (title, left, right) => {
    const row = el("div", undefined, "outcome-row");
    row.append(el("span", title), el("strong", left), el("strong", right));
    return row;
  };
  byId("outcomes").replaceChildren(breakdown("Status", "Base", "Cand."),
    ...Object.keys(next.counts).sort((a, b) => ["pass", "fail", "timeout", "error"].indexOf(a) -
      ["pass", "fail", "timeout", "error"].indexOf(b))
      .map((key) => breakdown(label[key], base.counts[key], next.counts[key])));
  const usage = (run, m) => {
    const tokens = `${m.input_tokens ?? "?"} in / ${m.output_tokens ?? "?"} out tokens`;
    const coverage = `${m.input_tokens_coverage} in / ${m.output_tokens_coverage} out measured of ${m.total}`;
    const row = el("p");
    row.append(el("strong", `${run} · `), `${ms(m.latency_mean_ms)} mean · ${ms(m.latency_p95_ms)} p95 · ${m.latency_coverage}/${m.total} timed · ${tokens} (${coverage}) · Cost ${money(m.cost_usd)}`);
    return row;
  };
  byId("usage").replaceChildren(usage("Base", base), usage("Cand.", next));
  renderCases();
}

function svg(tag, attributes, value) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, content] of Object.entries(attributes)) element.setAttribute(key, content);
  if (value !== undefined) element.textContent = value;
  return element;
}

function renderChart(baseline, candidate) {
  const buckets = [[100, "<100"], [150, "100–149"], [200, "150–199"], [250, "200–249"], [Infinity, "250+"]];
  const count = (rows) => {
    const counts = buckets.map(() => 0);
    for (const {latency_ms: latency} of rows) {
      if (latency != null) counts[buckets.findIndex(([bound]) => latency < bound)]++;
    }
    return counts;
  };
  const series = [count(baseline), count(candidate)];
  const max = Math.max(4, Math.ceil(Math.max(...series.flat()) / 4) * 4);
  const plot = svg("svg", {viewBox: "0 0 490 178", role: "img",
    "aria-label": "Simulated latency histogram. " + buckets.map(([, name], i) =>
      `${name} milliseconds: baseline ${series[0][i]}, candidate ${series[1][i]}`).join("; ")});
  for (let i = 0; i <= 4; i++) {
    const y = 138 - i * 28;
    plot.append(svg("line", {x1: 36, x2: 472, y1: y, y2: y, class: "chart-grid"}),
      svg("text", {x: 27, y: y + 4, "text-anchor": "end"}, i * max / 4));
  }
  buckets.forEach(([, name], i) => {
    const x = 79 + i * 87;
    series.forEach((counts, index) => {
      const height = counts[i] / max * 112;
      const bar = svg("rect", {x: x + index * 23 - 22, y: 138 - height, width: 19, height, rx: 2,
        class: index ? "chart-candidate" : "chart-baseline"});
      bar.append(svg("title", {}, `${index ? "Candidate" : "Baseline"}: ${counts[i]} cases`));
      plot.append(bar);
    });
    plot.append(svg("text", {x, y: 158, "text-anchor": "middle"}, name));
  });
  plot.append(svg("text", {x: 472, y: 174, "text-anchor": "end"}, "Milliseconds"));
  byId("chart").replaceChildren(plot);
}

function renderCases() {
  if (!comparison) return;
  const filter = byId("filter").value;
  const rows = comparison.rows.filter((row) => filter === "all" || filter === row.change ||
    (filter === "nonpass" && (row.baseline.status !== "pass" || row.candidate.status !== "pass")));
  byId("case-rows").replaceChildren(...(rows.length ? rows.map((row) => {
    const button = el("button", row.case_id, "case-link");
    button.type = "button";
    button.addEventListener("click", () => showCase(row));
    return tableRow([button, row.case.input, chip(row.baseline.status), chip(row.candidate.status), chip(row.change)]);
  }) : [emptyRow("No cases match this filter.", 5)]));
}

function showCase(row) {
  byId("case-heading").textContent = `${row.case_id} · ${label[row.change]}`;
  byId("case-input").textContent = row.case.input;
  byId("expected").textContent = typeof row.case.expected.value === "string" ? row.case.expected.value :
    JSON.stringify(row.case.expected.value, null, 2);
  byId("responses").replaceChildren(...[["Baseline", row.baseline], ["Candidate", row.candidate]].map(([title, result]) => {
    const panel = el("section", undefined, "response");
    panel.append(el("h3", title), chip(result.status), el("pre", result.response ?? "No response recorded."),
      el("p", result.reasons.join(" ") || "All scoring checks passed."),
      el("p", `Simulated · ${result.latency_ms ?? "?"} ms · ${result.input_tokens ?? "?"} input / ${result.output_tokens ?? "?"} output tokens · Cost ${money(result.cost_usd)}`));
    return panel;
  }));
  byId("case-dialog").showModal();
}

const run = (prompt, dataset = "short-messages", provider = "replay-atlas") =>
  api("/api/runs", {dataset, prompt, provider});

byId("baseline").addEventListener("change", selectComparison);
byId("candidate").addEventListener("change", selectComparison);
byId("filter").addEventListener("change", renderCases);
byId("open-run").addEventListener("click", () => byId("run-dialog").showModal());
for (const button of document.querySelectorAll("[data-close]")) {
  button.addEventListener("click", () => byId(button.dataset.close).close());
}
byId("load-demo").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  notice("Loading demo runs…");
  try {
    const baseline = await run("v1");
    const candidate = await run("v2");
    await refreshHistory(baseline.id, candidate.id);
  } catch (error) {
    notice(error.message, true);
  } finally {
    button.disabled = false;
  }
});
byId("run-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("[type=submit]");
  button.disabled = true;
  byId("form-feedback").textContent = "Running evaluation…";
  try {
    const candidate = await run(byId("prompt").value, byId("dataset").value, byId("provider").value);
    await refreshHistory(byId("baseline").value || byId("candidate").value || undefined, candidate.id);
    byId("run-dialog").close();
    byId("form-feedback").textContent = "";
  } catch (error) {
    byId("form-feedback").textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
byId("more-history").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  try {
    const page = await api(`/api/runs?offset=${history.length}`);
    const existing = new Set(history.map(({id}) => id));
    history.push(...page.filter(({id}) => !existing.has(id)));
    renderHistory(byId("baseline").value, byId("candidate").value);
    button.hidden = page.length < pageSize;
  } catch (error) {
    notice(error.message, true);
  } finally {
    button.disabled = false;
  }
});

try {
  const catalog = await api("/api/catalog");
  for (const [id, optionsKey] of [["dataset", "datasets"], ["prompt", "prompts"], ["provider", "providers"]]) {
    options(byId(id), catalog[optionsKey]);
  }
  await refreshHistory();
} catch (error) {
  notice(error.message, true);
}
