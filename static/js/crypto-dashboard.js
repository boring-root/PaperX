function cryptoMoney(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "-";
  return `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}

function cryptoSigned(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "-";
  const n = Number(v);
  return `${n >= 0 ? "+" : "-"}$${Math.abs(n).toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}

async function loadCryptoDashboard() {
  const [portfolioRes, summaryRes, historyRes] = await Promise.all([
    fetch("/api/portfolio/?market=crypto"),
    fetch("/api/portfolio/summary/?market=crypto"),
    fetch("/api/trade/history/?market=crypto"),
  ]);

  const portfolio = await portfolioRes.json();
  const summary = await summaryRes.json();
  const historyRows = await historyRes.json();

  const positions = Array.isArray(portfolio.positions) ? portfolio.positions.filter((p) => String(p.symbol || "").toUpperCase().endsWith("-USD")) : [];
  const trades = Array.isArray(historyRows) ? historyRows.slice(0, 8) : [];

  const invested = positions.reduce((sum, p) => sum + Number(p.avg_buy_price || 0) * Number(p.quantity || 0), 0);
  const pnl = Number(portfolio.pnl || 0);

  document.getElementById("crypto-balance") && (document.getElementById("crypto-balance").textContent = cryptoMoney(portfolio.balance));
  document.getElementById("crypto-open-positions") && (document.getElementById("crypto-open-positions").textContent = String(summary.open_positions ?? positions.length));
  document.getElementById("crypto-pnl") && (document.getElementById("crypto-pnl").textContent = cryptoSigned(pnl));
  document.getElementById("crypto-holdings-value") && (document.getElementById("crypto-holdings-value").textContent = cryptoMoney(portfolio.portfolio_value));

  const holdingsBody = document.querySelector("#crypto-holdings-table tbody");
  if (holdingsBody) {
    holdingsBody.innerHTML = "";
    if (!positions.length) {
      holdingsBody.innerHTML = '<tr><td colspan="4" class="text-muted">No crypto holdings yet.</td></tr>';
    } else {
      positions.slice(0, 8).forEach((pos) => {
        const currentValue = Number(pos.current_value || 0);
        const cost = Number(pos.avg_buy_price || 0) * Number(pos.quantity || 0);
        const posPnl = currentValue - cost;
        holdingsBody.innerHTML += `
          <tr>
            <td><a href="/analysis/?market=crypto&symbol=${encodeURIComponent(pos.symbol)}" class="text-decoration-none">${pos.symbol}</a></td>
            <td>${pos.quantity}</td>
            <td>${cryptoMoney(pos.avg_buy_price)}</td>
            <td>${cryptoSigned(posPnl)}</td>
          </tr>
        `;
      });
    }
  }

  const tradesBody = document.querySelector("#crypto-recent-trades tbody");
  if (tradesBody) {
    tradesBody.innerHTML = "";
    if (!trades.length) {
      tradesBody.innerHTML = '<tr><td colspan="6" class="text-muted">No crypto trades yet.</td></tr>';
    } else {
      trades.forEach((trade) => {
        tradesBody.innerHTML += `
          <tr>
            <td>${new Date(trade.timestamp).toLocaleString()}</td>
            <td><a href="/analysis/?market=crypto&symbol=${encodeURIComponent(trade.symbol)}" class="text-decoration-none">${trade.symbol}</a></td>
            <td>${String(trade.action || "").toUpperCase()}</td>
            <td>${trade.quantity}</td>
            <td>${cryptoMoney(trade.price)}</td>
            <td>${trade.status || "-"}</td>
          </tr>
        `;
      });
    }
  }

  const investedEl = document.getElementById("crypto-invested");
  if (investedEl) investedEl.textContent = cryptoMoney(invested);
}

loadCryptoDashboard();
