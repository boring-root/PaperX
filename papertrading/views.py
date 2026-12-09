from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from papertrading.screener import get_available_sectors, run_screener
from users.decorators import trader_required


def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')


@trader_required
def dashboard(request):
    return render(request, 'market-chooser.html')


@trader_required
def stock_dashboard_page(request):
    return render(request, 'dashboard.html')


@trader_required
def crypto_dashboard_page(request):
    return render(request, 'crypto-dashboard.html', {'market_mode': 'crypto'})


@trader_required
def trade_page(request):
    return redirect('analysis_page')


@trader_required
def analysis_page(request):
    market = (request.GET.get('market') or 'stock').strip().lower()
    if market not in {'stock', 'crypto'}:
        market = 'stock'
    return render(request, 'analysis.html', {'market_mode': market})


@trader_required
def news_analysis_page(request):
    return render(request, 'news-analysis.html', {'market_mode': 'stock'})


@trader_required
def crypto_news_analysis_page(request):
    return render(request, 'crypto-news-analysis.html', {'market_mode': 'crypto'})


@trader_required
def holdings_page(request):
    market = (request.GET.get('market') or 'stock').strip().lower()
    if market not in {'stock', 'crypto'}:
        market = 'stock'
    return render(request, 'holdings.html', {'market_mode': market})


@trader_required
def watchlist_page(request):
    market = (request.GET.get('market') or 'stock').strip().lower()
    if market not in {'stock', 'crypto'}:
        market = 'stock'
    return render(request, 'watchlist.html', {'market_mode': market})


@trader_required
def history_page(request):
    return render(request, 'history.html')


@trader_required
def orders_page(request):
    market = (request.GET.get('market') or 'stock').strip().lower()
    if market not in {'stock', 'crypto'}:
        market = 'stock'
    return render(request, 'orders.html', {'market_mode': market})


@trader_required
def screener_page(request):
    return render(request, 'screener.html')


@trader_required
def bot_page(request):
    return render(request, 'bot.html')


@trader_required
def ipo_page(request):
    return render(request, 'ipo.html')


@trader_required
def portfolio_page(request):
    return render(request, 'portfolio.html')


@trader_required
def trades_page(request):
    return render(request, 'trades.html')


@trader_required
def screener_run_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST allowed.'}, status=405)
    query = request.POST.get('query', '')
    provider = request.POST.get('provider', '').strip().lower() or None
    try:
        result = run_screener(query, provider=provider)
    except Exception as exc:
        return JsonResponse({'error': str(exc)}, status=400)
    return JsonResponse(result)


def market_summary_api(request):
    """
    Public API for the landing page scrolling ticker.
    Fetches live data for Nifty 50, Nifty 100, Sensex, BTC, and ETH.
    """
    import yfinance as yf
    # Map of yfinance symbols to display labels
    symbols_map = {
        "^NSEI": "NIFTY 50",
        "^CNX100": "NIFTY 100",
        "^BSESN": "SENSEX",
        "BTC-USD": "BITCOIN",
        "ETH-USD": "ETHEREUM"
    }
    
    out = []
    try:
        # Fetching 2 days to calculate % change from yesterday's close
        tickers = yf.Tickers(" ".join(symbols_map.keys()))
        for sym, label in symbols_map.items():
            try:
                t = tickers.tickers[sym]
                hist = t.history(period="2d")
                if hist.empty or len(hist) < 1:
                    continue
                
                last_price = float(hist["Close"].iloc[-1])
                change_pct = 0.0
                if len(hist) >= 2:
                    prev_close = float(hist["Close"].iloc[-2])
                    if prev_close > 0:
                        change_pct = round(((last_price - prev_close) / prev_close) * 100, 2)
                
                out.append({
                    "label": label,
                    "price": round(last_price, 2),
                    "change": change_pct
                })
            except Exception:
                continue
    except Exception:
        pass

    if not out:
        # Fallback in case yfinance is down or rate-limited
        out = [
            {"label": "NIFTY 50", "price": 22450.15, "change": 0.45},
            {"label": "SENSEX", "price": 73850.30, "change": 0.32},
            {"label": "BITCOIN", "price": 64230.10, "change": -1.25}
        ]

    return JsonResponse({"items": out})


@trader_required
def screener_sectors_api(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Only GET allowed.'}, status=405)
    try:
        sectors = get_available_sectors()
    except Exception as exc:
        return JsonResponse({'error': str(exc)}, status=400)
    return JsonResponse({'sectors': sectors})


IPO_LISTINGS = [
    {
        'id': 1,
        'company_name': 'Bagmane Prime Office REIT',
        'symbol': 'BAGMANE',
        'exchange': 'NSE, BSE',
        'status': 'open',
        'sector': 'Real Estate Investment Trust',
        'issue_type': 'Mainboard REIT',
        'price_band': '₹95 - ₹100',
        'lot_size': 150,
        'issue_size_cr': 3405.00,
        'fresh_issue_cr': None,
        'offer_for_sale_cr': None,
        'open_date': '2026-05-05',
        'close_date': '2026-05-07',
        'listing_date': '2026-05-15',
        'registrar': 'To be confirmed from RHP',
        'lead_manager': 'To be confirmed from RHP',
        'about': 'Office REIT issue focused on income-generating commercial real estate assets.',
        'strengths': ['Large mainboard issue', 'Commercial office asset exposure', 'REIT structure for yield-focused investors'],
        'risks': ['Real estate cycle exposure', 'Lease concentration risk', 'Interest-rate sensitivity'],
    },
    {
        'id': 2,
        'company_name': 'Recode Studios Limited',
        'symbol': 'RECODE',
        'exchange': 'BSE',
        'status': 'open',
        'sector': 'SME',
        'issue_type': 'SME IPO',
        'price_band': '₹150 - ₹158',
        'lot_size': 800,
        'issue_size_cr': 44.59,
        'fresh_issue_cr': None,
        'offer_for_sale_cr': None,
        'open_date': '2026-05-05',
        'close_date': '2026-05-07',
        'listing_date': 'To be announced',
        'registrar': 'To be confirmed from offer document',
        'lead_manager': 'To be confirmed from offer document',
        'about': 'SME public issue open during the first week of May 2026.',
        'strengths': ['SME market access', 'Defined price band', 'Short subscription window'],
        'risks': ['SME liquidity risk', 'Higher volatility after listing', 'Limited public operating history'],
    },
    {
        'id': 3,
        'company_name': 'Value 360 Communications Limited',
        'symbol': 'VALUE360',
        'exchange': 'NSE',
        'status': 'open',
        'sector': 'Communications',
        'issue_type': 'SME IPO',
        'price_band': '₹95 - ₹98',
        'lot_size': 1200,
        'issue_size_cr': 41.69,
        'fresh_issue_cr': None,
        'offer_for_sale_cr': None,
        'open_date': '2026-05-04',
        'close_date': '2026-05-06',
        'listing_date': 'To be announced',
        'registrar': 'To be confirmed from offer document',
        'lead_manager': 'To be confirmed from offer document',
        'about': 'Integrated communications company focused on strategic storytelling, brand positioning, and public relations services.',
        'strengths': ['Niche communications services', 'SME public-market access', 'Moderate issue size'],
        'risks': ['Client concentration risk', 'People-led service model', 'SME listing liquidity risk'],
    },
    {
        'id': 4,
        'company_name': 'OnEMI Technology Solutions Limited',
        'symbol': 'KISSHT',
        'exchange': 'NSE, BSE',
        'status': 'closed',
        'sector': 'Financial Technology',
        'issue_type': 'Mainboard IPO',
        'price_band': '₹162 - ₹171',
        'lot_size': 87,
        'issue_size_cr': 925.92,
        'fresh_issue_cr': None,
        'offer_for_sale_cr': None,
        'open_date': '2026-04-30',
        'close_date': '2026-05-05',
        'listing_date': '2026-05-08',
        'registrar': 'To be confirmed from RHP',
        'lead_manager': 'To be confirmed from RHP',
        'about': 'Digital lending and financial technology business associated with consumer credit and EMI-led finance.',
        'strengths': ['Mainboard issue', 'Consumer credit platform', 'Large issue size versus SME offers'],
        'risks': ['Credit risk', 'Regulatory changes in digital lending', 'Funding cost sensitivity'],
    },
    {
        'id': 5,
        'company_name': 'Simca Advertising Limited',
        'symbol': 'SIMCA',
        'exchange': 'BSE',
        'status': 'upcoming',
        'sector': 'Advertising',
        'issue_type': 'SME IPO',
        'price_band': '₹174 - ₹183',
        'lot_size': None,
        'issue_size_cr': 58.00,
        'fresh_issue_cr': None,
        'offer_for_sale_cr': None,
        'open_date': '2026-05-08',
        'close_date': '2026-05-12',
        'listing_date': 'To be announced',
        'registrar': 'To be confirmed from offer document',
        'lead_manager': 'To be confirmed from offer document',
        'about': 'Advertising and marketing services SME issue scheduled after the current open IPO window.',
        'strengths': ['Upcoming subscription window', 'SME growth-market exposure', 'Defined price band'],
        'risks': ['SME liquidity risk', 'Advertising demand cyclicality', 'Competitive agency market'],
    },
]


@trader_required
def ipo_list_api(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Only GET allowed.'}, status=405)

    exchange = request.GET.get('exchange', 'all').strip().upper()
    status_filter = request.GET.get('status', 'all').strip().lower()
    query = request.GET.get('q', '').strip().lower()

    rows = IPO_LISTINGS
    if exchange in {'NSE', 'BSE'}:
        rows = [row for row in rows if exchange in row['exchange']]
    if status_filter in {'open', 'upcoming', 'closed', 'listed'}:
        rows = [row for row in rows if row['status'] == status_filter]
    if query:
        rows = [
            row for row in rows
            if query in row['company_name'].lower()
            or query in row['symbol'].lower()
            or query in row['sector'].lower()
        ]

    return JsonResponse({'rows': rows, 'count': len(rows)})


def _require_admin(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if not (request.user.role == 'admin' or request.user.is_staff):
        messages.error(request, 'Admin access required.')
        return redirect('dashboard')
    return None


def admin_users_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/users.html')


def admin_trades_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/trades.html')


def admin_leaderboard_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/leaderboard.html')

def admin_user_profile_page(request, user_id):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/user-profile.html', {'user_id': user_id})

def admin_report_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/report.html')


def admin_user_analytics_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/user-analytics.html')


def admin_trade_analytics_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/trade-analytics.html')


def admin_feedback_page(request):
    denied = _require_admin(request)
    if denied:
        return denied
    return render(request, 'admin/feedback-list.html')
