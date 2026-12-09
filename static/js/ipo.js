let ipoRows = [];
let selectedIpoId = null;

function moneyCr(value) {
  if (value === null || value === undefined || value === "") return "-";
  return `₹${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })} Cr`;
}

function textOrDash(value) {
  return value === null || value === undefined || value === "" ? "-" : value;
}

function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  const cls = s === "open" ? "text-bg-primary" : s === "upcoming" ? "text-bg-info" : s === "closed" ? "text-bg-warning" : "text-bg-success";
  return `<span class="badge ${cls}">${s ? s[0].toUpperCase() + s.slice(1) : "-"}</span>`;
}

function listItems(items) {
  if (!items || !items.length) return "<li>-</li>";
  return items.map((item) => `<li>${item}</li>`).join("");
}

function dateRange(row) {
  const open = textOrDash(row.open_date);
  const close = textOrDash(row.close_date);
  if (open === close) return open;
  return `${open} to ${close}`;
}

function updateSummary(rows) {
  document.getElementById("ipo-total").textContent = rows.length;
  document.getElementById("ipo-open").textContent = rows.filter((r) => r.status === "open").length;
  document.getElementById("ipo-upcoming").textContent = rows.filter((r) => r.status === "upcoming").length;
  document.getElementById("ipo-closed").textContent = rows.filter((r) => r.status === "closed").length;
}

function selectIpo(id) {
  const row = ipoRows.find((item) => Number(item.id) === Number(id)) || ipoRows[0];
  if (!row) return;
  selectedIpoId = row.id;

  document.querySelectorAll("[data-ipo-row]").forEach((tr) => {
    tr.classList.toggle("table-primary", Number(tr.dataset.ipoRow) === Number(row.id));
  });

  document.getElementById("ipo-detail-company").textContent = row.company_name;
  document.getElementById("ipo-detail-symbol").textContent = `${row.symbol} | ${row.exchange}`;
  document.getElementById("ipo-detail-badge").outerHTML = statusBadge(row.status).replace("<span", '<span id="ipo-detail-badge"');
  document.getElementById("ipo-detail-sector").textContent = textOrDash(row.sector);
  document.getElementById("ipo-detail-type").textContent = textOrDash(row.issue_type);
  document.getElementById("ipo-detail-price").textContent = textOrDash(row.price_band);
  document.getElementById("ipo-detail-lot").textContent = textOrDash(row.lot_size);
  document.getElementById("ipo-detail-size").textContent = moneyCr(row.issue_size_cr);
  document.getElementById("ipo-detail-listing").textContent = textOrDash(row.listing_date);
  document.getElementById("ipo-detail-about").textContent = textOrDash(row.about);
  document.getElementById("ipo-detail-strengths").innerHTML = listItems(row.strengths);
  document.getElementById("ipo-detail-risks").innerHTML = listItems(row.risks);
  document.getElementById("ipo-detail-registrar").textContent = textOrDash(row.registrar);
  document.getElementById("ipo-detail-manager").textContent = textOrDash(row.lead_manager);
}

function renderTable(rows) {
  const tbody = document.querySelector("#ipo-table tbody");
  tbody.innerHTML = "";

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="text-muted">No IPOs matched these filters.</td></tr>';
    return;
  }

  rows.forEach((row) => {
    tbody.innerHTML += `
      <tr data-ipo-row="${row.id}" role="button">
        <td>
          <div class="fw-semibold">${row.company_name}</div>
          <div class="text-muted small">${row.symbol} | ${row.sector}</div>
        </td>
        <td>${row.exchange}</td>
        <td>${statusBadge(row.status)}</td>
        <td>${textOrDash(row.price_band)}</td>
        <td>${textOrDash(row.lot_size)}</td>
        <td>${moneyCr(row.issue_size_cr)}</td>
        <td>
          <div>${dateRange(row)}</div>
          <div class="text-muted small">Listing: ${textOrDash(row.listing_date)}</div>
        </td>
      </tr>
    `;
  });

  tbody.querySelectorAll("[data-ipo-row]").forEach((tr) => {
    tr.addEventListener("click", () => selectIpo(tr.dataset.ipoRow));
  });

  if (selectedIpoId && rows.some((row) => Number(row.id) === Number(selectedIpoId))) {
    selectIpo(selectedIpoId);
  } else {
    selectIpo(rows[0].id);
  }
}

async function loadIpos() {
  const exchange = document.getElementById("ipo-exchange").value;
  const status = document.getElementById("ipo-status").value;
  const q = document.getElementById("ipo-search").value.trim();
  const params = new URLSearchParams({ exchange, status, q });
  const statusText = document.getElementById("ipo-status-text");
  statusText.textContent = "Loading...";

  try {
    const res = await fetch(`/api/ipo/list/?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Unable to load IPOs.");
    ipoRows = data.rows || [];
    updateSummary(ipoRows);
    renderTable(ipoRows);
    statusText.textContent = `${data.count || 0} issues`;
  } catch (err) {
    statusText.textContent = err.message;
    document.querySelector("#ipo-table tbody").innerHTML = `<tr><td colspan="7" class="text-danger">${err.message}</td></tr>`;
  }
}

let ipoSearchTimer;
document.getElementById("ipo-exchange").addEventListener("change", loadIpos);
document.getElementById("ipo-status").addEventListener("change", loadIpos);
document.getElementById("ipo-search").addEventListener("input", () => {
  clearTimeout(ipoSearchTimer);
  ipoSearchTimer = setTimeout(loadIpos, 250);
});

loadIpos();
