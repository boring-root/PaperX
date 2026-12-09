// ──────────────────────────────────────────────────────────────────────────────
// Crypto Sidebar — Watchlist + Quick Trade
// ──────────────────────────────────────────────────────────────────────────────

let cryptoWatchSearchTimer = null;
let cryptoSelectedWatchlistId = null;
let cryptoTradeSymbol = '';

// ── Helpers ────────────────────────────────────────────────────────────────────

function csrfToken() {
  return document.cookie.split('; ').find(r => r.startsWith('csrftoken='))?.split('=')[1] || '';
}

function cryptoFmtMoney(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return '-';
  return `$${Number(v).toLocaleString('en-US', { maximumFractionDigits: 2 })}`;
}

function cryptoChangeClass(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return '';
  return Number(v) >= 0 ? 'pos' : 'neg';
}

function clearCryptoSearchResults() {
  const box = document.getElementById('crypto-watch-search-results');
  if (!box) return;
  box.innerHTML = '';
  box.classList.add('d-none');
}

// ── Search Results (with Add button) ──────────────────────────────────────────

function renderCryptoSearchResults(items) {
  const box = document.getElementById('crypto-watch-search-results');
  if (!box) return;
  if (!items.length) {
    box.innerHTML = '<div class="p-3 text-muted small">No matching crypto symbols.</div>';
    box.classList.remove('d-none');
    return;
  }
  box.innerHTML = items.map(it => `
    <div class="crypto-search-result d-flex align-items-center justify-content-between gap-2" style="padding:8px 12px; border-bottom:1px solid #f1f5f9;">
      <div>
        <div class="fw-semibold" style="font-size:0.88rem;">${it.symbol}</div>
        <div class="text-muted" style="font-size:0.75rem;">${it.name || ''}</div>
      </div>
      <button type="button"
        class="btn btn-sm btn-outline-primary"
        style="font-size:0.72rem; padding:2px 8px; white-space:nowrap;"
        data-crypto-add-symbol="${it.symbol}">
        + Add
      </button>
    </div>
  `).join('');
  box.classList.remove('d-none');
}

async function runCryptoSymbolSearch(query) {
  const q = String(query || '').trim();
  if (q.length < 2) { clearCryptoSearchResults(); return; }
  try {
    const res = await fetch(`/api/trade/symbol-search/?q=${encodeURIComponent(q)}&market=crypto`);
    const data = await res.json();
    if (!res.ok) { clearCryptoSearchResults(); return; }
    renderCryptoSearchResults(data.results || []);
  } catch (_) { clearCryptoSearchResults(); }
}

// ── Add Symbol ─────────────────────────────────────────────────────────────────

async function addCryptoSymbol(symbol) {
  if (!cryptoSelectedWatchlistId) return;
  const res = await fetch('/api/watchlist/add/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
    body: JSON.stringify({ symbol, watchlist_id: cryptoSelectedWatchlistId, market: 'crypto' }),
  });
  const data = await res.json();
  if (!res.ok) { alert(data.error || 'Unable to add crypto symbol.'); return; }
  const input = document.getElementById('crypto-watch-search');
  if (input) input.value = '';
  clearCryptoSearchResults();
  await loadCryptoWatchlist();
}

// ── Remove Symbol ──────────────────────────────────────────────────────────────

async function removeCryptoSymbol(itemId) {
  if (!confirm('Remove this symbol from the watchlist?')) return;
  const res = await fetch(`/api/watchlist/remove/${itemId}/`, {
    method: 'DELETE',
    headers: { 'X-CSRFToken': csrfToken() },
  });
  if (!res.ok) { alert('Unable to remove symbol.'); return; }
  await loadCryptoWatchlist();
}

// ── Render Watchlist Rows ──────────────────────────────────────────────────────

function renderCryptoWatchlistRows(items) {
  const body = document.getElementById('crypto-watchlist-body');
  if (!body) return;
  if (!items.length) {
    body.innerHTML = '<div class="crypto-watch-empty">No crypto symbols yet. Search above to add one.</div>';
    return;
  }
  body.innerHTML = items.map(item => {
    const ltp = item.ltp == null ? '-' : cryptoFmtMoney(item.ltp);
    const pct = item.change_pct == null
      ? '-'
      : `${Number(item.change_pct) >= 0 ? '+' : ''}${Number(item.change_pct).toFixed(2)}%`;
    return `
      <div class="crypto-watch-row" style="gap:4px;">
        <div style="min-width:0; flex:1;">
          <div class="crypto-watch-symbol">
            <a href="/analysis/?market=crypto&symbol=${encodeURIComponent(item.symbol)}" class="text-decoration-none">${item.symbol}</a>
          </div>
          <div class="crypto-watch-exchange">CRYPTO</div>
        </div>
        <div style="text-align:right; min-width:60px;">
          <div class="crypto-watch-price">${ltp}</div>
          <div class="crypto-watch-change ${cryptoChangeClass(item.change_pct)}">${pct}</div>
        </div>
        <div class="d-flex flex-column gap-1" style="min-width:52px;">
          <button class="btn btn-success btn-sm" style="font-size:0.65rem;padding:2px 5px;"
            data-crypto-trade-symbol="${item.symbol}" data-crypto-trade-action="buy">B</button>
          <button class="btn btn-danger btn-sm" style="font-size:0.65rem;padding:2px 5px;"
            data-crypto-trade-symbol="${item.symbol}" data-crypto-trade-action="sell">S</button>
        </div>
        <button class="btn btn-link btn-sm text-muted p-0" style="font-size:0.75rem; line-height:1;"
          data-crypto-remove-item="${item.id}" title="Remove">✕</button>
      </div>
    `;
  }).join('');
}

// ── Load Watchlist ─────────────────────────────────────────────────────────────

async function loadCryptoWatchlist() {
  try {
    const qs = cryptoSelectedWatchlistId ? `?watchlist_id=${cryptoSelectedWatchlistId}&market=crypto` : '?market=crypto';
    const res = await fetch(`/api/watchlist/${qs}`);
    const data = await res.json();
    if (!res.ok) return;
    cryptoSelectedWatchlistId = data.selected_watchlist_id;
    const selected = data.selected_watchlist || {};
    const nameEl = document.getElementById('crypto-watchlist-name');
    if (nameEl) {
      const count = Array.isArray(selected.items) ? selected.items.length : 0;
      nameEl.textContent = `${selected.name || 'Crypto Watchlist'} (${count})`;
    }
    renderCryptoWatchlistRows(selected.items || []);
  } catch (_) {
    const body = document.getElementById('crypto-watchlist-body');
    if (body) body.innerHTML = '<div class="crypto-watch-empty">Unable to load crypto watchlist right now.</div>';
  }
}

// ── Quick Trade Modal ──────────────────────────────────────────────────────────

function openCryptoTradeModal(symbol) {
  cryptoTradeSymbol = symbol;
  const modal = document.getElementById('crypto-trade-modal');
  const titleEl = document.getElementById('crypto-trade-modal-title');
  const statusEl = document.getElementById('crypto-trade-status');
  if (titleEl) titleEl.textContent = `Trade ${symbol}`;
  if (statusEl) statusEl.textContent = '';
  document.getElementById('crypto-trade-qty').value = 1;
  document.getElementById('crypto-trade-order-type').value = 'market';
  document.getElementById('crypto-trade-limit-wrap').style.display = 'none';
  if (modal) modal.style.display = 'flex';
}

function closeCryptoTradeModal() {
  const modal = document.getElementById('crypto-trade-modal');
  if (modal) modal.style.display = 'none';
  cryptoTradeSymbol = '';
}

async function executeCryptoTrade(action) {
  const symbol = cryptoTradeSymbol;
  if (!symbol) return;
  const qty = parseInt(document.getElementById('crypto-trade-qty').value) || 1;
  const orderType = document.getElementById('crypto-trade-order-type').value;
  const limitPrice = document.getElementById('crypto-trade-limit-price').value;
  const statusEl = document.getElementById('crypto-trade-status');
  statusEl.textContent = 'Executing...';
  statusEl.className = 'small mt-2 text-center text-muted';

  const formData = new FormData();
  formData.append('symbol', symbol);
  formData.append('exchange', 'CRYPTO');
  formData.append('order_type', orderType);
  formData.append('action', action);
  formData.append('quantity', qty);
  if (orderType === 'limit' && limitPrice) formData.append('limit_price', limitPrice);
  formData.append('csrfmiddlewaretoken', csrfToken());

  try {
    const res = await fetch('/trade/execute/', { method: 'POST', body: formData });
    const data = await res.json();
    if (res.ok && data.ok) {
      statusEl.textContent = `✅ ${action.toUpperCase()} order placed for ${symbol}.`;
      statusEl.className = 'small mt-2 text-center text-success';
      setTimeout(closeCryptoTradeModal, 1500);
    } else {
      const msg = data.error ? (typeof data.error === 'string' ? data.error : JSON.stringify(data.error)) : 'Trade failed.';
      statusEl.textContent = `❌ ${msg}`;
      statusEl.className = 'small mt-2 text-center text-danger';
    }
  } catch (e) {
    statusEl.textContent = '❌ Network error. Please try again.';
    statusEl.className = 'small mt-2 text-center text-danger';
  }
}

// ── Watchlist Management ───────────────────────────────────────────────────────

async function renameWatchlist() {
  if (!cryptoSelectedWatchlistId) return;
  const newName = prompt('Enter new watchlist name:');
  if (!newName || !newName.trim()) return;
  const res = await fetch(`/api/watchlist/rename/${cryptoSelectedWatchlistId}/`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
    body: JSON.stringify({ name: newName.trim() }),
  });
  const data = await res.json();
  if (!res.ok) { alert(data.error || 'Rename failed.'); return; }
  await loadCryptoWatchlist();
}

async function deleteWatchlist() {
  if (!cryptoSelectedWatchlistId) return;
  if (!confirm('Delete this watchlist? All symbols in it will be removed.')) return;
  const res = await fetch(`/api/watchlist/delete/${cryptoSelectedWatchlistId}/`, {
    method: 'DELETE',
    headers: { 'X-CSRFToken': csrfToken() },
  });
  if (!res.ok) { alert('Delete failed.'); return; }
  cryptoSelectedWatchlistId = null;
  await loadCryptoWatchlist();
}

async function createWatchlist() {
  const name = prompt('Enter new watchlist name:');
  if (!name || !name.trim()) return;
  const res = await fetch('/api/watchlist/create/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
    body: JSON.stringify({ name: name.trim() }),
  });
  const data = await res.json();
  if (!res.ok) { alert(data.error || 'Could not create watchlist.'); return; }
  cryptoSelectedWatchlistId = data.id;
  await loadCryptoWatchlist();
}

// ── Init ───────────────────────────────────────────────────────────────────────

function initCryptoSidebar() {
  // Search input
  const input = document.getElementById('crypto-watch-search');
  if (input) {
    input.addEventListener('input', e => {
      clearTimeout(cryptoWatchSearchTimer);
      cryptoWatchSearchTimer = setTimeout(() => runCryptoSymbolSearch(e.target.value), 220);
    });
  }

  // Search results — Add button
  document.getElementById('crypto-watch-search-results')?.addEventListener('click', e => {
    const btn = e.target.closest('[data-crypto-add-symbol]');
    if (!btn) return;
    addCryptoSymbol(btn.dataset.cryptoAddSymbol);
  });

  // Watchlist body — Buy/Sell + Remove
  document.getElementById('crypto-watchlist-body')?.addEventListener('click', e => {
    const tradeBtn = e.target.closest('[data-crypto-trade-symbol]');
    if (tradeBtn) {
      const sym = tradeBtn.dataset.cryptoTradeSymbol;
      const action = tradeBtn.dataset.cryptoTradeAction;
      openCryptoTradeModal(sym);
      // Pre-set action colour hint
      document.getElementById('crypto-trade-status').textContent = '';
      if (action === 'buy') {
        document.getElementById('crypto-trade-buy-btn').focus();
      } else {
        document.getElementById('crypto-trade-sell-btn').focus();
      }
      return;
    }
    const removeBtn = e.target.closest('[data-crypto-remove-item]');
    if (removeBtn) removeCryptoSymbol(removeBtn.dataset.cryptoRemoveItem);
  });

  // Trade modal buttons
  document.getElementById('crypto-trade-buy-btn')?.addEventListener('click', () => executeCryptoTrade('buy'));
  document.getElementById('crypto-trade-sell-btn')?.addEventListener('click', () => executeCryptoTrade('sell'));

  // Order type → toggle limit field
  document.getElementById('crypto-trade-order-type')?.addEventListener('change', e => {
    document.getElementById('crypto-trade-limit-wrap').style.display = e.target.value === 'limit' ? 'block' : 'none';
  });

  // Close modal on backdrop click
  document.getElementById('crypto-trade-modal')?.addEventListener('click', e => {
    if (e.target === document.getElementById('crypto-trade-modal')) closeCryptoTradeModal();
  });

  // Watchlist management buttons
  document.getElementById('crypto-wl-rename-btn')?.addEventListener('click', renameWatchlist);
  document.getElementById('crypto-wl-delete-btn')?.addEventListener('click', deleteWatchlist);
  document.getElementById('crypto-wl-new-btn')?.addEventListener('click', createWatchlist);

  // Close search on outside click
  document.addEventListener('click', e => {
    if (!e.target.closest('#crypto-watch-search') && !e.target.closest('#crypto-watch-search-results')) {
      clearCryptoSearchResults();
    }
  });

  loadCryptoWatchlist();
}

initCryptoSidebar();
