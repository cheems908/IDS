const themeButton = document.getElementById("theme");

themeButton.addEventListener("click", () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  themeButton.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
});

function setupRecords(map) {
  const rows = JSON.parse(document.getElementById("record-data").textContent);
  const records = new Map(rows.map(row => [row.record_number, row]));
  const dialog = document.getElementById("detail");
  const buttons = Array.from(map.querySelectorAll(".cell"));

  function inspect(event) {
    const target = event.target.closest("[data-record]");
    if (!target) return;

    const row = records.get(Number(target.dataset.record));
    document.getElementById("detail-title").textContent = "Record #" + row.record_number;
    document.getElementById("class-value").textContent = row.prediction ? "Attack (1)" : "Normal (0)";
    if (row.port !== undefined) {
      document.getElementById("port-value").textContent = row.port;
      document.getElementById("duration-value").textContent = row.duration_us.toLocaleString("en-US") + " µs";
      document.getElementById("packets-value").textContent = row.packets.toLocaleString("en-US");
    }
    dialog.showModal();
  }

  map.addEventListener("click", inspect);
  document.getElementById("alerts-table")?.addEventListener("click", inspect);
  map.addEventListener("keydown", event => {
    const columns = buttons[0].parentElement.children.length;
    const offsets = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -columns, ArrowDown: columns };
    if (!(event.key in offsets)) return;
    event.preventDefault();
    const next = buttons[buttons.indexOf(event.target) + offsets[event.key]];
    if (next) {
      event.target.tabIndex = -1;
      next.tabIndex = 0;
      next.focus();
    }
  });
}

function setupAlerts(table) {
  const pageSize = Number(table.closest(".alerts").dataset.pageSize);
  const rows = Array.from(table.tBodies[0].rows);
  const search = document.getElementById("search");
  const previous = document.getElementById("previous");
  const next = document.getElementById("next");
  const range = document.getElementById("range");
  const empty = document.getElementById("empty");
  let start = 0;

  function render() {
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

const recordMap = document.getElementById("record-map");
const alertsTable = document.getElementById("alerts-table");
if (recordMap) setupRecords(recordMap);
if (alertsTable) setupAlerts(alertsTable);
