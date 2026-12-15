const themeButton = document.getElementById("theme");

function setTheme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  themeButton.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
  themeButton.title = themeButton.getAttribute("aria-label");
}

setTheme(true);
themeButton.addEventListener("click", () => setTheme(document.documentElement.dataset.theme !== "dark"));

function setupRecords(map, table, records) {
  const dialog = document.getElementById("detail");
  const buttons = Array.from(map.querySelectorAll(".cell"));
  let tabStop = buttons[0];
  const alerts = new Map(Array.from(table?.tBodies[0].rows || [], row => [row.dataset.record, row]));
  const hint = document.querySelector("#map-hint span");
  const defaultHint = hint.textContent;

  function highlight(event, active) {
    const target = event.target.closest("[data-record]");
    if (!target || (event.relatedTarget instanceof Node && target.contains(event.relatedTarget))) return;
    const id = target.dataset.record;
    const record = records.get(Number(id));
    const isCell = target.classList.contains("cell");
    const linked = isCell ? alerts.get(id) : buttons[Number(id) - 1];
    linked?.classList.toggle("linked", active);
    if (isCell) {
      const port = record.port === undefined ? "" : " · Port " + record.port;
      hint.textContent = active
        ? "#" + id + " · " + (record.prediction ? "Attack" : "Normal") + port
        : defaultHint;
    }
  }

  function inspect(event) {
    const target = event.target.closest("[data-record]");
    if (!target) return;

    const row = records.get(Number(target.dataset.record));
    document.getElementById("detail-title").textContent = "Record #" + row.record_number;
    document.getElementById("class-value").textContent = row.prediction ? "Attack (1)" : "Normal (0)";
    document.getElementById("class-value").classList.toggle("flagged", Boolean(row.prediction));
    if (row.port !== undefined) {
      document.getElementById("port-value").textContent = row.port;
      document.getElementById("duration-value").textContent = row.duration_us.toLocaleString("en-US") + " µs";
      document.getElementById("packets-value").textContent = row.packets.toLocaleString("en-US");
    }
    dialog.showModal();
  }

  for (const group of [map, table].filter(Boolean)) {
    group.addEventListener("click", inspect);
    group.addEventListener("mouseover", event => highlight(event, true));
    group.addEventListener("mouseout", event => highlight(event, false));
    group.addEventListener("focusin", event => highlight(event, true));
    group.addEventListener("focusout", event => highlight(event, false));
  }
  map.addEventListener("focusin", event => {
    if (!event.target.matches(".cell")) return;
    tabStop.tabIndex = -1;
    tabStop = event.target;
    tabStop.tabIndex = 0;
  });
  const columns = map.querySelector(".cells")?.childElementCount;
  map.addEventListener("keydown", event => {
    if (!event.target.matches(".cell")) return;
    const offsets = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -columns, ArrowDown: columns };
    if (!(event.key in offsets)) return;
    event.preventDefault();
    const next = buttons[buttons.indexOf(event.target) + offsets[event.key]];
    next?.focus();
  });
}

function setupAlerts(table, records) {
  const panel = table.closest(".alerts");
  const pageSize = Number(panel.dataset.pageSize);
  const rows = Array.from(table.tBodies[0].rows);
  const search = document.getElementById("search");
  const previous = document.getElementById("previous");
  const next = document.getElementById("next");
  const range = document.getElementById("range");
  const empty = document.getElementById("empty");
  let start = 0;

  table.tHead.addEventListener("click", event => {
    const button = event.target.closest("[data-sort]");
    if (!button) return;
    const header = button.closest("th");
    const key = button.dataset.sort;
    const ascending = header.getAttribute("aria-sort") === "descending" ||
      (!header.hasAttribute("aria-sort") && key === "record_number");
    table.querySelector("[aria-sort]")?.removeAttribute("aria-sort");
    header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    rows.sort((a, b) => {
      const left = records.get(Number(a.dataset.record));
      const right = records.get(Number(b.dataset.record));
      return (ascending ? 1 : -1) * (left[key] - right[key]) || left.record_number - right.record_number;
    });
    const fragment = document.createDocumentFragment();
    for (const row of rows) fragment.append(row);
    table.tBodies[0].append(fragment);
    start = 0;
    render();
  });

  function render() {
    // Reveal the first result after sorting or paging from the sticky toolbar.
    if (panel.getBoundingClientRect().top < 0) panel.scrollIntoView({ block: "start" });
    const query = search.value.trim().replace(/^#/, "");
    const matches = rows.filter(row => row.dataset.record.includes(query));
    const visible = new Set(matches.slice(start, start + pageSize));
    for (const row of rows) row.hidden = !visible.has(row);
    table.hidden = matches.length === 0;
    empty.hidden = matches.length > 0;
    previous.disabled = start === 0;
    next.disabled = start + pageSize >= matches.length;
    range.textContent = matches.length
      ? (start + 1) + "–" + (start + visible.size) + " of " + matches.length
      : "0 matches";
  }

  search.addEventListener("input", () => {
    start = 0;
    render();
  });
  previous.addEventListener("click", () => {
    start -= pageSize;
    render();
  });
  next.addEventListener("click", () => {
    start += pageSize;
    render();
  });
}

function setupResults() {
  const recordMap = document.getElementById("record-map");
  if (!recordMap) return;
  const rows = JSON.parse(document.getElementById("record-data").textContent);
  const records = new Map(rows.map(row => [row.record_number, row]));
  const alertsTable = document.getElementById("alerts-table");
  setupRecords(recordMap, alertsTable, records);
  if (alertsTable) setupAlerts(alertsTable, records);
}

function setupAnalysisForm(form) {
  const submit = document.getElementById("analyze");
  const file = document.getElementById("analysis-csv");
  const model = document.getElementById("analysis-model");
  const status = document.getElementById("analysis-status");
  const demo = document.getElementById("use-demo");
  const filename = document.getElementById("csv-filename");
  const submitLabel = document.getElementById("analyze-label");
  let appliedFile = null;
  let appliedModel = model.value;

  function showSelection() {
    const selection = file.files[0] || null;
    const name = selection?.name || filename.dataset.demoName;
    filename.textContent = name;
    filename.title = name;
    const failed = Boolean(document.querySelector(".error-panel"));
    demo.hidden = !selection && !failed;
    document.getElementById("analysis-source").classList.toggle(
      "pending", !failed && (selection !== appliedFile || model.value !== appliedModel)
    );
  }

  file.addEventListener("change", showSelection);
  model.addEventListener("change", showSelection);
  showSelection();

  demo.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (submit.disabled) return;
    file.value = "";
    showSelection();
    form.requestSubmit();
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (submit.disabled) return;
    const data = new FormData(form);
    if (!file.files.length) data.delete("csv");
    file.disabled = model.disabled = submit.disabled = true;
    form.setAttribute("aria-busy", "true");
    submitLabel.textContent = "Analyzing…";
    status.classList.remove("has-error");
    status.textContent = "";

    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: data,
        headers: { Accept: "text/html" }
      });
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const source = page.getElementById("analysis-source");
      const results = page.getElementById("analysis-results");
      if (!source || !results) throw new Error("Missing dashboard response");
      document.getElementById("analysis-source").replaceWith(source);
      document.getElementById("analysis-results").replaceWith(results);
      appliedFile = file.files[0] || null;
      appliedModel = model.value;
      showSelection();
      setupResults();
      status.textContent = response.ok ? "Analysis complete." : "Analysis failed. See the error below.";
    } catch {
      status.classList.add("has-error");
      status.textContent = "Could not load the analysis. Check the local dashboard and try again.";
    } finally {
      file.disabled = model.disabled = submit.disabled = false;
      form.removeAttribute("aria-busy");
      submitLabel.textContent = "Analyze";
    }
  });
}

setupResults();
if (window.fetch && window.FormData && HTMLFormElement.prototype.requestSubmit) {
  setupAnalysisForm(document.getElementById("analysis-form"));
}
