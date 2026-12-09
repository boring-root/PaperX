# PaperX — Project Documentation

> **Last Updated:** 2026-05-08
> **Stack:** Django 5.x · Django REST Framework · SQLite · yFinance · HuggingFace Transformers · Chart.js · Twelve Data (optional)
> **Dev Server:** `python manage.py runserver` → http://127.0.0.1:8000

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Directory Structure](#2-directory-structure)
3. [Tech Stack & Dependencies](#3-tech-stack--dependencies)
4. [Apps & Responsibilities](#4-apps--responsibilities)
5. [Data Models (Database Schema)](#5-data-models-database-schema)
6. [URL Routes Reference](#6-url-routes-reference)
   - [Page Routes (Browser)](#61-page-routes-browser)
   - [API Routes](#62-api-routes)
7. [API Endpoint Details](#7-api-endpoint-details)
8. [Templates Reference](#8-templates-reference)
9. [User Roles & Access Control](#9-user-roles--access-control)
10. [Trading Bot](#10-trading-bot)
11. [Analysis Engine](#11-analysis-engine)
12. [Stock Screener](#12-stock-screener)
13. [IPO Market](#13-ipo-market)
14. [Feature Changelog](#14-feature-changelog)

---

## 1. Project Overview

**PaperX** is a paper (simulated) stock trading platform that lets users practice trading stocks (NSE/BSE) and crypto without real money. It features:

- Trader accounts with a separate ₹10,000 stock balance and $100,000 crypto balance
- Real-time price fetching via yFinance
- Market/limit orders with portfolio tracking
- Watchlists, trade history, and P&L reporting
- A split post-login market chooser for Stocks vs Crypto
- NSE/BSE IPO market page with company details
- AI-powered price prediction and news sentiment analysis
- An automated trading bot with multiple strategies
- A full-featured admin panel to manage users, trades, and view reports

---

## 2. Directory Structure

```
PaperX/
├── manage.py
├── requirements.txt
├── db.sqlite3
├── PROJECT-DOCUMENTATION.md       ← this file
│
├── papertrading/                  ← main Django project (settings + root URL conf)
│   ├── settings.py
│   ├── urls.py                    ← ROOT URL router
│   ├── views.py                   ← all render() views for pages
│   └── screener.py                ← stock screener logic
│
├── users/                         ← auth, registration, roles, feedback
├── trades/                        ← trade execution, bot, history
├── portfolio/                     ← positions + dashboard summary + portfolio snapshot history
├── watchlist/                     ← watchlist CRUD
├── analysis/                      ← charts, fundamentals, prediction, sentiment
├── admin_panel/                   ← admin-only APIs (report, analytics, etc.)
│
├── templates/
│   ├── base.html                  ← shared layout
│   ├── landing.html
│   ├── market-chooser.html        ← post-login stock/crypto chooser
│   ├── dashboard.html             ← stock dashboard
│   ├── crypto-dashboard.html      ← crypto dashboard with metrics, holdings, recent trades
│   ├── analysis.html
│   ├── ipo.html                   ← NSE/BSE IPO list + company details
│   ├── crypto-news-analysis.html  ← dedicated crypto news analysis page
│   ├── includes/
│   │   └── crypto-sidebar.html    ← shared crypto-side left watchlist rail
│   ├── watchlist.html
│   ├── bot.html
│   ├── screener.html
│   ├── holdings.html              ← holdings table + portfolio value + sector charts
│   ├── trade.html                 ← trade execution form
│   ├── orders.html
│   ├── history.html
│   ├── news-analysis.html
│   ├── registration/
│   │   ├── login.html
│   │   └── register.html
│   └── admin/
│       ├── users.html
│       ├── trades.html
│       ├── leaderboard.html
│       ├── user_profile.html
│       ├── report.html            ← 3 clickable cards
│       ├── user_analytics.html    ← user growth chart
│       ├── trade_analytics.html   ← trending/bought/sold
│       └── feedback_list.html     ← all user feedback
│
└── static/
    ├── css/site.css
    └── js/
        ├── ipo.js                 ← IPO filters + company detail panel
        ├── crypto-dashboard.js    ← crypto dashboard metrics / holdings / recent trades
        └── crypto-sidebar.js      ← shared crypto-side watchlist rail behavior
```

---

## 3. Tech Stack & Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `Django` | >=5.0 | Web framework |
| `djangorestframework` | >=3.15.0 | REST API layer |
| `yfinance` | >=0.2.40 | Live & historical stock prices |
| `pandas` | >=2.2.0 | Data manipulation for analysis |
| `numpy` | >=2.0.0 | Numerical operations |
| `transformers` | >=4.44.0 | HuggingFace NLP (sentiment analysis) |
| `torch` | >=2.4.0 | PyTorch backend for transformers |
| `feedparser` | >=6.0.11 | Parsing RSS news feeds |
| `beautifulsoup4` | >=4.12.0 | HTML scraping for news/fundamentals |
| `requests` | >=2.31.0 | HTTP requests |

**Database:** SQLite (`db.sqlite3`) — can be swapped for PostgreSQL in `settings.py`.

**Frontend:** Plain HTML + Vanilla JS + Bootstrap 5 + Chart.js (CDN). No Node/npm build step.

---

## 4. Apps & Responsibilities

| App | Responsibility |
|-----|---------------|
| `papertrading` | Root URL config, all page-render views, screener logic, IPO listing API |
| `users` | Custom `User` model, auth (login/register/logout), `UserFeedback` model, `SubmitFeedbackAPI` |
| `trades` | `Trade` model, order execution, price fetching, trade history, trading bot (`TradingBotConfig`, `TradingBotLog`) |
| `portfolio` | `PortfolioPosition` model, portfolio view, dashboard summary, `PortfolioSnapshot` model, portfolio history API |
| `watchlist` | `Watchlist` + `WatchlistItem` models, full watchlist CRUD |
| `analysis` | Chart data, fundamentals, ML price prediction, news sentiment |
| `admin_panel` | Admin-only APIs: user management, platform report, analytics, feedback viewer |

---

## 5. Data Models (Database Schema)

### `users` app

#### `User` (extends `AbstractUser`)
| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField (PK) | |
| `username` | CharField | inherited |
| `email` | EmailField | inherited |
| `password` | CharField | hashed, inherited |
| `role` | CharField | `'trader'` or `'admin'` (default: `'trader'`) |
| `balance` | DecimalField(14,2) | Virtual balance, default ₹10,000 |
| `crypto_balance` | DecimalField(14,2) | Virtual crypto balance, default $100,000 |
| `created_at` | DateTimeField | auto on create |
| `is_active` | BooleanField | inherited — used to suspend traders |

#### `UserFeedback`
| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField (PK) | |
| `user` | FK → `User` | related_name=`feedbacks` |
| `message` | TextField | |
| `created_at` | DateTimeField | auto on create |

---

### `trades` app

#### `Trade`
| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField (PK) | |
| `user` | FK → `User` | related_name=`trades` |
| `symbol` | CharField(24) | e.g. `RELIANCE.NS` |
| `exchange` | CharField | `NSE`, `BSE`, `CRYPTO` |
| `order_type` | CharField | `market`, `limit` |
| `action` | CharField | `buy`, `sell` |
| `quantity` | PositiveIntegerField | |
| `price` | DecimalField(14,2) | executed price |
| `limit_price` | DecimalField(14,2) | nullable, for limit orders |
| `stop_loss` | DecimalField(14,2) | nullable |
| `status` | CharField | `executed`, `pending`, `cancelled`, `triggered` |
| `pnl` | DecimalField(14,2) | profit/loss on sell, default 0 |
| `timestamp` | DateTimeField | auto on create |

#### `TradingBotConfig` (OneToOne with `User`)
| Field | Type | Notes |
|-------|------|-------|
| `user` | OneToOne → `User` | related_name=`bot_config` |
| `is_enabled` | BooleanField | whether bot is active |
| `strategy` | CharField | `ema_cross`, `trend_pullback`, `ai_custom` |
| `symbols` | TextField | comma-separated, e.g. `RELIANCE.NS,TCS.NS` |
| `order_quantity` | PositiveIntegerField | shares per order |
| `poll_seconds` | PositiveIntegerField | bot tick interval |
| `max_daily_loss` | DecimalField(14,2) | loss limit before bot stops |
| `max_open_positions` | PositiveIntegerField | max concurrent positions |
| `strategy_prompt` | TextField | prompt for AI custom strategy |
| `last_run_at` | DateTimeField | nullable |
| `last_status` | CharField(255) | last tick status message |

#### `TradingBotLog`
| Field | Type | Notes |
|-------|------|-------|
| `user` | FK → `User` | related_name=`bot_logs` |
| `level` | CharField | `info`, `warn`, `error` |
| `message` | TextField | log message |
| `symbol` | CharField(24) | optional |
| `action` | CharField(8) | optional, `buy`/`sell` |
| `timestamp` | DateTimeField | auto on create |

---

### `portfolio` app

#### `PortfolioPosition`
| Field | Type | Notes |
|-------|------|-------|
| `user` | FK → `User` | related_name=`positions` |
| `symbol` | CharField(24) | |
| `quantity` | PositiveIntegerField | 0 = position closed |
| `avg_buy_price` | DecimalField(14,2) | weighted average |
| `current_value` | DecimalField(14,2) | last refreshed market value |
| **Unique** | `(user, symbol)` | one row per user per symbol |

#### `PortfolioSnapshot`
| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField (PK) | |
| `user` | FK → `User` | related_name=`portfolio_snapshots` |
| `portfolio_value` | DecimalField(14,2) | total holdings value at snapshot time |
| `balance` | DecimalField(14,2) | available balance at snapshot time |
| `created_at` | DateTimeField | auto on create |

---

### `watchlist` app

#### `Watchlist`
| Field | Type | Notes |
|-------|------|-------|
| `user` | FK → `User` | related_name=`watchlists` |
| `name` | CharField(80) | |
| `created_at` | DateTimeField | |
| `updated_at` | DateTimeField | |
| **Unique** | `(user, name)` | |

#### `WatchlistItem`
| Field | Type | Notes |
|-------|------|-------|
| `watchlist` | FK → `Watchlist` | related_name=`items` |
| `symbol` | CharField(24) | |
| `added_at` | DateTimeField | |
| **Unique** | `(watchlist, symbol)` | |

---

### `analysis` app

#### `Prediction`
| Field | Type | Notes |
|-------|------|-------|
| `symbol` | CharField(24) | |
| `predicted_price` | DecimalField(14,2) | |
| `prediction_date` | DateField | |
| `model_used` | CharField(50) | default `'prophet'` |
| `created_at` | DateTimeField | |

#### `NewsSentiment`
| Field | Type | Notes |
|-------|------|-------|
| `symbol` | CharField(24) | |
| `headline` | CharField(400) | |
| `sentiment_label` | CharField | `Positive`, `Neutral`, `Negative` |
| `sentiment_score` | FloatField | |
| `fetched_at` | DateTimeField | |

---

## 6. URL Routes Reference

### 6.1 Page Routes (Browser)

| URL | View Function | Name | Access |
|-----|---------------|------|--------|
| `/` | `landing` | `landing` | Public |
| `/auth/login/` | `login_page` | `login` | Public |
| `/auth/register/` | `register_page` | `register` | Public |
| `/auth/logout/` | `logout_page` | `logout` | Authenticated |
| `/dashboard/` | `dashboard` | `dashboard` | Trader |
| `/dashboard/stocks/` | `stock_dashboard_page` | `stock_dashboard_page` | Trader |
| `/dashboard/crypto/` | `crypto_dashboard_page` | `crypto_dashboard_page` | Trader |
| `/markets/` | `analysis_page` | `markets_page` | Trader |
| `/analysis/` | `analysis_page` | `analysis_page` | Trader |
| `/news/` | `news_analysis_page` | `news_analysis_page` | Trader |
| `/crypto/news/` | `crypto_news_analysis_page` | `crypto_news_analysis_page` | Trader |
| `/bot/` | `bot_page` | `bot_page` | Trader |
| `/ipo/` | `ipo_page` | `ipo_page` | Trader |
| `/portfolio/` | `portfolio_page` | `portfolio_page` | Trader |
| `/holdings/` | `holdings_page` | `holdings_page` | Trader |
| `/trades/` | `trades_page` | `trades_page` | Trader |
| `/orders/` | `orders_page` | `orders_page` | Trader |
| `/history/` | `history_page` | `history_page` | Trader |
| `/admin-panel/users/` | `admin_users_page` | `admin_users_page` | Admin |
| `/admin-panel/users/<id>/` | `admin_user_profile_page` | `admin_user_profile_page` | Admin |
| `/admin-panel/trades/` | `admin_trades_page` | `admin_trades_page` | Admin |
| `/admin-panel/leaderboard/` | `admin_leaderboard_page` | `admin_leaderboard_page` | Admin |
| `/admin-panel/report/` | `admin_report_page` | `admin_report_page` | Admin |
| `/admin-panel/report/users/` | `admin_user_analytics_page` | `admin_user_analytics_page` | Admin |
| `/admin-panel/report/trades/` | `admin_trade_analytics_page` | `admin_trade_analytics_page` | Admin |
| `/admin-panel/report/feedbacks/` | `admin_feedback_page` | `admin_feedback_page` | Admin |

---

### 6.2 API Routes

#### Auth — `/api/auth/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| POST | `/api/auth/register/` | `api_register` | No |
| POST | `/api/auth/login/` | `api_login` | No |
| POST | `/api/auth/feedback/` | `api_submit_feedback` | Trader |

#### Trades — `/api/trade/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| POST | `/api/trade/execute/` | `api_trade_execute` | Trader |
| GET | `/api/trade/history/` | `api_trade_history` | Trader |
| DELETE | `/api/trade/pending/<id>/` | `api_pending_order_delete` | Trader |
| GET | `/api/trade/live-price/<symbol>/` | `api_live_price` | Trader |
| GET | `/api/trade/symbol-search/` | `api_symbol_search` | Trader |
| GET | `/api/trade/chart/<symbol>/` | `api_trade_chart` | Trader |
| GET/PATCH | `/api/trade/bot/config/` | `api_bot_config` | Trader |
| POST | `/api/trade/bot/toggle/` | `api_bot_toggle` | Trader |
| POST | `/api/trade/bot/tick/` | `api_bot_tick` | Trader |
| GET | `/api/trade/bot/logs/` | `api_bot_logs` | Trader |
| POST | `/api/trade/bot/assistant/` | `api_bot_assistant` | Trader |
| GET | `/api/trade/bot/assistant-health/` | `api_bot_assistant_health` | Trader |

#### Portfolio — `/api/portfolio/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| GET | `/api/portfolio/` | `api_portfolio` | Trader |
| GET | `/api/portfolio/summary/` | `api_dashboard_summary` | Trader |
| GET | `/api/portfolio/history/` | `api_portfolio_history` | Trader |

#### Watchlist — `/api/watchlist/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| GET | `/api/watchlist/` | `api_watchlist` | Trader |
| POST | `/api/watchlist/create/` | `api_watchlist_create` | Trader |
| PATCH | `/api/watchlist/rename/<id>/` | `api_watchlist_rename` | Trader |
| DELETE | `/api/watchlist/delete/<id>/` | `api_watchlist_delete` | Trader |
| POST | `/api/watchlist/add/` | `api_watchlist_add` | Trader |
| DELETE | `/api/watchlist/remove/<id>/` | `api_watchlist_remove` | Trader |

#### Analysis — `/api/analysis/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| GET | `/api/analysis/chart/<symbol>/` | `api_analysis_chart` | Trader |
| GET | `/api/analysis/fundamentals/<symbol>/` | `api_analysis_fundamentals` | Trader |
| GET | `/api/analysis/sentiment/<symbol>/` | `api_analysis_sentiment` | Trader |
| GET | `/api/analysis/sentiment-advanced/<symbol>/` | `api_analysis_sentiment_advanced` | Trader |
| GET | `/api/analysis/prediction/<symbol>/` | `api_analysis_prediction` | Trader |

#### Screener
| Method | URL | Name | Auth |
|--------|-----|------|------|
| POST | `/api/screener/run/` | `api_screener_run` | Trader |
| GET | `/api/screener/sectors/` | `api_screener_sectors` | Trader |

`/api/screener/run/` returns `rows` and a `meta` object with scan diagnostics:

```json
{
  "meta": {
    "scanned": 16,
    "total": 16,
    "failures": 0,
    "fallback_rows": 16,
    "cache_hit": true
  }
}
```

#### IPO — `/api/ipo/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| GET | `/api/ipo/list/` | `api_ipo_list` | Trader |

#### Admin Panel — `/api/admin/`
| Method | URL | Name | Auth |
|--------|-----|------|------|
| GET | `/api/admin/users/` | `api_admin_users` | Admin |
| PATCH | `/api/admin/users/<id>/action/` | `api_admin_user_action` | Admin |
| DELETE | `/api/admin/users/<id>/action/` | `api_admin_user_action` | Admin |
| GET | `/api/admin/users/<id>/profile/` | `api_admin_user_profile` | Admin |
| GET | `/api/admin/trades/` | `api_admin_trades` | Admin |
| GET | `/api/admin/leaderboard/` | `api_admin_leaderboard` | Admin |
| GET | `/api/admin/report/` | `api_admin_report` | Admin |
| GET | `/api/admin/user-analytics/` | `api_admin_user_analytics` | Admin |
| GET | `/api/admin/trade-analytics/` | `api_admin_trade_analytics` | Admin |
| GET | `/api/admin/feedbacks/` | `api_admin_feedbacks` | Admin |

---

## 7. API Endpoint Details

### `POST /api/trade/execute/`
Execute a buy or sell order.

**Request Body:**
```json
{
  "symbol": "RELIANCE.NS",
  "exchange": "NSE",
  "action": "buy",
  "order_type": "market",
  "quantity": 5,
  "limit_price": null,
  "stop_loss": null
}
```
**Response:** `201 Created` with trade details, or `400`/`403` on failure.

---

### `GET /api/admin/report/`
Returns summary counts for the 3 dashboard cards.

**Response:**
```json
{
  "total_users": 42,
  "total_trades": 1350,
  "total_feedbacks": 8
}
```

---

### `GET /api/admin/user-analytics/`
Returns daily user registration counts for the growth chart.

**Response:**
```json
[
  { "date": "2026-01-01", "count": 3 },
  { "date": "2026-01-02", "count": 7 }
]
```

---

### `GET /api/admin/trade-analytics/`
Returns top traded stocks in 3 categories.

**Response:**
```json
{
  "trending": [{ "symbol": "RELIANCE.NS", "count": 200 }],
  "most_bought": [{ "symbol": "TCS.NS", "volume": 1500 }],
  "most_sold": [{ "symbol": "INFY.NS", "volume": 900 }]
}
```

---

### `GET /api/admin/feedbacks/`
Returns all user feedback messages.

**Response:**
```json
[
  {
    "id": 1,
    "user_id": 7,
    "username": "trader_abc",
    "message": "The analysis page is slow.",
    "created_at": "2026-03-10T12:00:00Z"
  }
]
```

---

### `GET /api/portfolio/history/`
Returns historical portfolio value snapshots for the current user. If `PortfolioSnapshot` records exist, uses those; otherwise reconstructs the timeline from executed trade records.

**Response:**
```json
{
  "labels": ["2026-05-06 14:30", "2026-05-06 15:00"],
  "portfolio_values": [42100.00, 43850.50],
  "balances": [10000.00, 8000.00],
  "total_values": [52100.00, 51850.50]
}
```

---

### `POST /api/auth/feedback/`
Submit feedback as a trader.

**Request Body:**
```json
{ "message": "I'd love a dark mode." }
```
**Response:** `201 Created`

---

### `PATCH /api/admin/users/<id>/action/`
Suspend or resume a trader account.

**Request Body:**
```json
{ "action": "pause" }
```
`action` must be `"pause"` or `"resume"`.

---

### `GET /api/ipo/list/`
Returns IPO rows for the NSE/BSE IPO page. Supports optional query parameters: `exchange=NSE|BSE|all`, `status=open|upcoming|closed|listed|all`, and `q=<search>`.

**Data source:** currently uses a seeded server-side snapshot in `papertrading/views.py` (`IPO_LISTINGS`). It is not yet a live NSE/BSE feed.

**Response:**
```json
{
  "count": 1,
  "rows": [
    {
      "company_name": "Bagmane Prime Office REIT",
      "symbol": "BAGMANE",
      "exchange": "NSE, BSE",
      "status": "open",
      "sector": "Real Estate Investment Trust",
      "price_band": "₹95 - ₹100",
      "lot_size": 150,
      "issue_size_cr": 3405.0
    }
  ]
}
```

---

## 8. Templates Reference

| Template | Served at | Description |
|----------|-----------|-------------|
| `base.html` | — | Shared layout: navbar, sidebar, block structure |
| `landing.html` | `/` | Public landing/login prompt |
| `market-chooser.html` | `/dashboard/` | Post-login market chooser with Stocks on the left and Crypto on the right |
| `dashboard.html` | `/dashboard/stocks/` | Stock-side dashboard/workspace |
| `crypto-dashboard.html` | `/dashboard/crypto/` | Crypto-side dashboard with separate crypto metrics, holdings table, recent trades table, and crypto quick links |
| `analysis.html` | `/markets/`, `/analysis/` | Shared stock/crypto analysis surface; `market=stock` and `market=crypto` change search, labels, and navbar context |
| `crypto-news-analysis.html` | `/crypto/news/` | Dedicated crypto news analysis page |
| `ipo.html` | `/ipo/` | NSE/BSE IPO list with exchange/status/search filters and company detail panel |
| `holdings.html` | `/holdings/` | Holdings table with summary cards; includes Portfolio Value Over Time line graph (Chart.js with gradient fill and all-time % label), sector distribution, and portfolio value by stock charts |
| `trade.html` | — | Trade execution form with live price and chart |
| `watchlist.html` | `/watchlist/` | Market-aware watchlists; supports stock mode and crypto mode via `?market=` |
| `orders.html` | `/orders/` | Pending/open limit orders |
| `history.html` | `/history/` | All completed trades |
| `bot.html` | — | Bot config UI + live logs |
| `screener.html` | — | NL-query stock screener |
| `news-analysis.html` | `/news/` | News feed with sentiment labels per stock |
| `registration/login.html` | `/auth/login/` | Modern login page with animated gradient background, frosted-glass card, Inter typography, rounded inputs with purple focus rings, and gradient CTA button |
| `registration/register.html` | `/auth/register/` | Modern registration page matching the login design; dynamic form field rendering with context-aware icons |
| `admin/users.html` | `/admin-panel/users/` | User management table |
| `admin/user_profile.html` | `/admin-panel/users/<id>/` | Detailed user profile, holdings, trade history |
| `admin/trades.html` | `/admin-panel/trades/` | All platform trades |
| `admin/leaderboard.html` | `/admin-panel/leaderboard/` | Sorted P&L leaderboard |
| `admin/report.html` | `/admin-panel/report/` | 3 clickable stat cards |
| `admin/user_analytics.html` | `/admin-panel/report/users/` | User growth line chart (Chart.js) |
| `admin/trade_analytics.html` | `/admin-panel/report/trades/` | Trending/bought/sold stock lists |
| `admin/feedback_list.html` | `/admin-panel/report/feedbacks/` | All submitted user feedback |

---

## 9. User Roles & Access Control

### Roles
| Role | Value | Description |
|------|-------|-------------|
| Trader | `'trader'` | Default role for all registered users |
| Admin | `'admin'` or `is_staff=True` | Full admin panel access |

### Enforcement

- **`@trader_required`** decorator (in `users/decorators.py`): redirects unauthenticated users to login, and non-traders to an error page.
- **`_require_admin(request)`** helper (in `papertrading/views.py`): used in all admin page views.
- **`IsRoleAdmin`** permission class (in `admin_panel/views.py`): guards all admin REST APIs (checks `role == 'admin'` or `is_staff`).
- Suspended traders (`is_active=False`) can log in but are prevented from executing trades via the API.

### Creating an Admin
Run `python manage.py createsuperuser` and follow the prompts. Django grants the account staff access to the PaperX admin panel.

---

## 10. Trading Bot

The bot lives in `trades/bot.py` and `trades/assistant.py`.

### Strategies

| Strategy Key | Name | Description |
|---|---|---|
| `ema_cross` | EMA Cross (15m) | Crosses of short vs long EMA on 15-min candles |
| `trend_pullback` | Trend Pullback (Swing) | Swing trade mean-reversion pullbacks |
| `ai_custom` | AI Custom Strategy | User-defined prompt, evaluated by LLM |

### Bot Config Fields (via `/api/trade/bot/config/`)
- `symbols` — comma-separated ticker list (e.g. `RELIANCE.NS,TCS.NS`)
- `order_quantity` — shares per order
- `poll_seconds` — how often the bot ticks
- `max_daily_loss` — auto-stops if daily loss exceeds limit
- `max_open_positions` — max concurrent open positions
- `strategy_prompt` — used only for `ai_custom`

### Trading Bot Page Walkthrough
The Trading Bot page now includes an attached setup guide inside `templates/bot.html`. It walks the user through the normal flow:

1. Create or select a bot profile.
2. Choose a strategy.
3. Add symbols if the strategy needs them.
4. Set quantity, polling interval, max daily loss, and max open positions.
5. For `ai_custom`, paste the full strategy prompt.
6. Save the config.
7. Start the bot.
8. Watch `Bot Activity` for decisions and paper trades.

### Example Starter Setup
A simple first run is an `ema_cross` configuration on two liquid NSE symbols:

1. Create or select a profile, for example `EMA Starter`.
2. Choose `EMA Cross (15m)`.
3. Add `TCS` and `INFY` from symbol search. They resolve to exchange symbols such as `TCS.NS` and `INFY.NS`.
4. Set `order_quantity = 1`.
5. Set `poll_seconds = 60`.
6. Set `max_daily_loss = 500`.
7. Set `max_open_positions = 2`.
8. Save the config.
9. Start the bot.
10. Check `Bot Activity` after at least one poll cycle to confirm evaluation logs or paper trades.

### Example AI Custom Setup
A simple first run for `ai_custom` is a manual-symbol setup on two liquid NSE symbols:

1. Create or select a profile, for example `AI Custom Starter`.
2. Choose `AI Custom Strategy`.
3. Add `RELIANCE` and `HDFCBANK` from symbol search. They resolve to exchange symbols such as `RELIANCE.NS` and `HDFCBANK.NS`.
4. Set `order_quantity = 1`.
5. Set `poll_seconds = 60`.
6. Set `max_daily_loss = 500`.
7. Set `max_open_positions = 2`.
8. Paste a prompt such as: `You are a paper trading assistant for NSE stocks. Review only the provided symbols. Buy only when the trend is bullish, price is above the short-term moving average, and momentum is improving. Reject weak or unclear setups. Avoid chasing extended candles. Prefer one clean setup at a time. Use conservative decisions and return BUY, WAIT, or REJECT.`
9. Save the config.
10. Start the bot.
11. Check `Bot Activity` after one or two poll cycles to confirm AI-driven decisions on the selected symbols.

### Symbol Selection Behavior
- `ema_cross` and `trend_pullback` expect the user to choose symbols manually.
- `ai_custom` also supports manual symbol selection and will use those symbols if provided.
- Automatic symbol picking happens only for `ai_custom` when:
  - the symbols field is empty, and
  - the prompt text does not already specify symbols.

In that case the assistant can choose eligible NSE/BSE cash-market symbols automatically.

### What the Bot Assistant Does
The Bot Assistant is the chat control layer for the Trading Bot. It does not replace the trading engine itself. Instead, it helps the user configure and operate the bot faster from the page.

Typical Bot Assistant actions:

- add or remove symbols
- set `order_quantity`
- set `poll_seconds`
- set `max_daily_loss`
- set `max_open_positions`
- select a strategy
- save the current bot config
- start, pause, resume, or stop the bot
- show the current config with `show config`

Example commands:

- `add symbol tcs`
- `remove symbol infy.ns`
- `set qty 2`
- `set poll 60`
- `set loss 500`
- `set max positions 2`
- `select strategy ema`
- `select strategy ai custom`
- `set strategy prompt <your prompt>`
- `save`
- `start bot`
- `show config`

When Ollama is available, the Bot Assistant can also improve prompt interpretation for `ai_custom`, but predefined strategies such as `ema_cross` and `trend_pullback` still use their own fixed trading logic.

### How to Know Which Strategy Is Running
The active strategy can be identified in a few simple ways:

1. Look at the `Strategy` dropdown on the Trading Bot page. The selected value is the current configured strategy.
2. Use the Bot Assistant command `show config` to print the current bot configuration, including the selected strategy.
3. Check the currently selected profile if you are organizing multiple setups with profiles.

The bot runs the strategy that is currently saved in bot config, so the reliable sequence is:

1. choose a strategy
2. save the config
3. start the bot

### Assistant Models
The Bot Assistant uses local Ollama through `trades/assistant.py`. The UI exposes a model selector with three default model slots:

- `qwen2.5:3b`
- `llama3.2:3b`
- `mistral:7b`

Override the list with `BOT_ASSISTANT_MODELS` as a comma-separated environment variable, and override the default selected model with `BOT_ASSISTANT_MODEL`. The Ollama endpoint defaults to `http://localhost:11434/api/generate` and can be changed with `BOT_ASSISTANT_URL`.

### Bot Endpoints
| Endpoint | Purpose |
|---------|---------|
| `GET/PATCH /api/trade/bot/config/` | Read or update bot configuration |
| `POST /api/trade/bot/toggle/` | Enable or disable the bot |
| `POST /api/trade/bot/tick/` | Manually trigger one bot tick |
| `GET /api/trade/bot/logs/` | Retrieve recent bot activity logs |
| `POST /api/trade/bot/assistant/` | Chat with the AI trading assistant; accepts optional `model` |
| `GET /api/trade/bot/assistant-health/` | Check Ollama and selected model availability; accepts optional `model` query parameter |

---

## 11. Analysis Engine

The analysis module `analysis/services.py` provides:

| Feature | How it works |
|---------|-------------|
| **Chart Data** | Fetches OHLCV data via yFinance, returns candles + volume |
| **Fundamentals** | Scrapes/fetches company info (market cap, P/E, sector etc.) |
| **Price Prediction** | ML model (Prophet or similar) forecasts next-day price, stores in `Prediction` model |
| **Sentiment (Basic)** | RSS feed parse via `feedparser`, classifies headlines |
| **Sentiment (Advanced)** | HuggingFace `transformers` pipeline, returns per-headline sentiment with confidence score, stored in `NewsSentiment` |

### Stock and Crypto Modes
The analysis surface is shared between stock and crypto:

- Stock mode: `/analysis/?market=stock`
- Crypto mode: `/analysis/?market=crypto`

Behavior differences:

- stock mode uses NSE/BSE-oriented symbol search and stock-oriented navbar links
- crypto mode uses a curated crypto symbol list such as `BTC-USD`, `ETH-USD`, `SOL-USD`
- crypto prices render with `$` while stock prices render with `₹`
- crypto news/sentiment, chart, and fundamentals are shown inside the same analysis page in crypto mode

### Post-Login Market Chooser
After trader login, `/dashboard/` now acts as a market chooser instead of the older analytics dashboard:

- left side: Stocks
- right side: Crypto

The dashboard navbar is intentionally minimal on that chooser page and only shows:

- `PaperX`
- `Logout`

### Stock and Crypto Dashboard Split
After the chooser:

- Stock dashboard: `/dashboard/stocks/`
- Crypto dashboard: `/dashboard/crypto/`

Navigation behavior:

- clicking `PaperX` from either market side returns the user to `/dashboard/`, the chooser page
- clicking `Dashboard` on the stock side returns to `/dashboard/stocks/`
- clicking `Dashboard` on the crypto side returns to `/dashboard/crypto/`

The crypto dashboard is intentionally separate from the stock dashboard and includes:

- crypto-only metrics:
  - crypto balance
  - open positions
  - profit / loss
  - holdings value
- holdings table
- recent trades table
- quick entry points into crypto analysis, crypto news, crypto watchlist, crypto holdings, and crypto orders
- a left-side crypto watchlist rail that is separate from stock watchlists

### Crypto Watchlist Rail
The crypto side now includes a shared dedicated left-side watchlist powered by `static/js/crypto-sidebar.js`.

Capabilities:

- searches curated crypto symbols through `/api/trade/symbol-search/?market=crypto`
- adds symbols to the selected crypto watchlist using `/api/watchlist/add/` with `market=crypto`
- loads crypto-only watchlist rows from `/api/watchlist/?market=crypto`
- links each crypto watchlist symbol directly into `/analysis/?market=crypto&symbol=<symbol>`

The shared sidebar is shown across the crypto-side experience, including:

- `/analysis/?market=crypto`
- `/crypto/news/`
- `/holdings/?market=crypto`
- `/orders/?market=crypto`

### Crypto Orders View
The orders page now supports crypto mode through `?market=crypto`.

In crypto mode:

- the page title changes to `Crypto Orders & Recent Trades`
- symbol placeholders switch to crypto examples such as `BTC-USD`
- the orders table filters to `exchange == 'CRYPTO'`
- symbol links route back into `/analysis/?market=crypto&symbol=<symbol>`

---

## 12. Stock Screener

The stock screener lives in `papertrading/screener.py` and is served by `templates/screener.html` with frontend behavior in `static/js/screener.js`.

### Query Flow
1. The UI builds a text query such as `Sector contains Financial Services AND Current Price > 100 AND From 52W High >= 0.8`.
2. `/api/screener/run/` parses the query into conditions and receives the selected `provider`.
3. The backend scans the active NSE universe using the chosen provider.
4. Matching rows are returned to the table with pagination and sortable columns.

### Provider Behavior
The screener supports two provider paths:

- `yfinance` (default)
- `twelvedata` when `SCREENER_TWELVEDATA_API_KEY` is set

Current behavior:

- `yfinance` may still use local fallback rows when live scan data fails
- `twelvedata` runs in strict live mode for the screener and does **not** silently fall back to cached/local rows
- when `twelvedata` cannot serve the scanned NSE symbols on the current plan, the screener reports failures and can return `0` rows instead of pretending they are live matches

### Environment Variables

| Variable | Purpose |
|---|---|
| `SCREENER_TWELVEDATA_API_KEY` | Twelve Data API key (required to use Twelve Data provider) |
| `SCREENER_TWELVEDATA_URL` | Optional override for the Twelve Data quote endpoint |
| `SCREENER_UNIVERSE_LIMIT` | Number of symbols to scan; defaults to `10`, max `260` |

> **Note:** The free Twelve Data plan does **not** support Indian NSE/BSE stocks. A Grow or Venture plan is required.

### Low-Call Fetching
- Limits the active scan universe to 10 symbols by default.
- Reuses a server-side row cache for **10 minutes** per provider (`SCREENER_ROW_CACHE_TTL_SEC`).
- Cache is keyed on `(universe symbols, provider)` — switching providers busts the cache.
- Falls back to `FALLBACK_MARKET_ROWS` when yfinance live fetches fail.
- Twelve Data does not silently fall back to local rows in strict live mode.

### Screener Table Columns
| Column | yFinance | Twelve Data |
|---|---|---|
| Company | ✅ | ✅ |
| Sector | ✅ (from metadata) | ✅ (from metadata) |
| LTP (Current Price) | ✅ | ✅ |
| Change % | — | ✅ (green/red coloured) |
| Volume | ✅ | ✅ |
| From 52W High | ✅ | ✅ |
| DMA 50 | ✅ | — |

### Supported Filter Fields
| Field Label | Internal Key | Type |
|-------------|--------------|------|
| Sector | `sector` | text |
| Current Price | `current_price` | numeric |
| From 52W High | `from_52w_high` | numeric |
| Volume | `volume` | numeric |
| Market Capitalization | `market_cap` | numeric |
| Price to Earning | `pe` | numeric |
| DMA 50 | `dma50` | numeric |
| Current Price vs DMA 50 | `current_gt_dma50` | relative |

### API Response — `meta` Object
| Meta Field | Meaning |
|------------|---------|
| `scanned` | Number of symbols evaluated |
| `total` | Universe size |
| `failures` | Symbols that could not produce live or fallback rows |
| `fallback_rows` | Rows served from local fallback data |
| `cache_hit` | Whether the scan reused the 2-minute row cache |
| `provider` | Active screener provider (`yfinance` or `twelvedata`) |
| `twelvedata_error` | Non-null string if Twelve Data failed and yfinance was used instead |

### Current Limitation
The fallback data is a static snapshot for the default NSE universe. It keeps the screener usable when live fetches fail, but it should not be treated as real-time market data.

---

## 13. IPO Market

The IPO market feature adds a trader-only NSE/BSE IPO discovery page.

| Component | Purpose |
|-----------|---------|
| `/ipo/` | Browser page rendered by `ipo_page` |
| `/api/ipo/list/` | JSON endpoint for IPO rows |
| `templates/ipo.html` | IPO table, filters, summary cards, and company detail panel |
| `static/js/ipo.js` | Fetches IPO rows, applies filters, renders selected company details |
| `IPO_LISTINGS` | Seeded IPO data in `papertrading/views.py` |

### Supported Filters
- `exchange`: `all`, `NSE`, `BSE`
- `status`: `all`, `open`, `upcoming`, `closed`, `listed`
- `q`: searches company name, symbol, and sector

### Company Details Shown
- Company name, symbol, exchange, sector, and IPO status
- Issue type, price band, lot size, issue size, open/close/listing dates
- Registrar and lead manager
- About text, strengths, and risks

### Current Limitation
IPO rows are static seeded data. For production, replace `IPO_LISTINGS` with a model-backed table, admin-managed records, or a verified IPO data provider/API.

---

## 14. Feature Changelog

Use this section to track what was added/changed across development sessions.

| Date | Feature | Description |
|------|---------|-------------|
| 2026-03-10 | User Feedback | Added `UserFeedback` model, `SubmitFeedbackAPI` for traders to submit messages |
| 2026-03-10 | Admin Platform Report Redesign | Replaced single stats page with 3 clickable cards linking to sub-pages |
| 2026-03-10 | User Analytics Page | New admin sub-page: user growth over time (Chart.js line chart) |
| 2026-03-10 | Trade Analytics Page | New admin sub-page: trending, most bought, most sold stocks |
| 2026-03-10 | Feedback List Page | New admin sub-page: all user feedback with links to user profiles |
| 2026-05-06 | Holdings Page Charts | Added portfolio value over time line graph, sector distribution donut chart, portfolio value by stock bar chart |
| 2026-05-06 | PortfolioSnapshot Model | Added model to track historical portfolio value and balance; snapshots auto-created on every executed trade |
| 2026-05-06 | Portfolio History API | Added `GET /api/portfolio/history/` — derives portfolio value timeline from trade history when no snapshots exist |
| 2026-05-06 | IPO Market Page | Added `/ipo/`, navbar link, `/api/ipo/list/`, and company detail panel for NSE/BSE IPO issues |
| 2026-05-06 | Bot Assistant Model Selector | Restored three-model Ollama selector and model-aware assistant health/chat endpoints |
| 2026-05-06 | Screener Low-Call Fetching | Reduced yFinance calls with bulk chart fetching, 10-minute row cache, local sector metadata, and fallback NSE market rows |
| 2026-05-06 | Navbar Restyled | Changed navbar background to light green `#2394f08f` with `navbar-light` theme; added hamburger toggler and `id="mainNavbar"` for correct Bootstrap collapse |
| 2026-05-06 | Login & Register UI | Replaced base64 background with static `low_poly_bg.png` (low-poly bull/bear); removed inner panel navbar; linked Register/Login via `{% url %}` tags |
| 2026-05-07 | Login & Register Redesign | Complete visual overhaul: animated soft-gradient background, frosted-glass card with gradient top accent, Inter font, rounded inputs with purple focus rings, gradient CTA button with hover lift, staggered fade-up animations |
| 2026-05-06 | News Template Fix | Renamed view template reference from `news_analysis.html` to `news-analysis.html` to match actual file on disk |
| 2026-05-07 | Holdings Page | New dedicated `/holdings/` page: summary cards, table with Symbol, Sector (fetched from fundamentals API), Qty, Avg Buy Price, LTP, Current Value, P&L, Return % |
| 2026-05-07 | Holdings Navbar Link | Added **Holdings** nav item to `base.html` between Trading Bot and Orders |
| 2026-05-07 | Screener Provider Toggle | Added **Data Source** toggle (yFinance / Twelve Data) in the screener UI; selected provider sent as POST param to `screener_run_api` |
| 2026-05-07 | Screener New Columns | Added Change %, Volume, and DMA 50 columns to the screener results table |
| 2026-05-07 | Twelve Data Fallback | When Twelve Data fails (plan restriction or error), screener auto-falls back to yFinance data and shows an amber warning |
| 2026-05-07 | Screener Cache TTL | Reduced `SCREENER_ROW_CACHE_TTL_SEC` from 10 min → 2 min; cache is now keyed per provider |
| 2026-05-07 | `.env` Support | Added automatic `.env` file loader in `settings.py`; `SCREENER_TWELVEDATA_API_KEY` stored in `.env` |
| 2026-05-07 | Screener Dropdown Fix | Fixed sector `<select>` dropdown not updating `cond.value` on change (was firing `change` event, not `input`) |
| 2026-05-07 | Screener Row Navigation | Made entire table rows clickable in `screener.html` by adding `table-hover` and `data-symbol-link` to `<tr>` tags |
| 2026-05-07 | Analysis Page Fix | Removed duplicate `{% extends 'base.html' %}` in `analysis.html` to fix Django TemplateSyntaxError |
| 2026-05-07 | CDN Resiliency | Swapped Bootstrap, Chart.js, and Plotly CDNs to `cdnjs` in `base.html` to prevent adblocker/firewall 404 HTML errors (`Unexpected token '<'`) |
| 2026-05-07 | Prediction API Fix | Fixed `PredictionAPI` by resolving suffixes (`.NS`) and dropping `NaN` values from `yfinance` history to prevent prediction prices flatlining at `0.01` |
| 2026-05-07 | News Page Fix | Fixed missing interactivity on the Advanced News Analysis page by correcting the script src to `news-analysis.js` (matching the file on disk) |
| 2026-05-07 | Quantum Screener Redesign | Overhauled Screener UI with a premium "Midnight Navy" theme, real-time expression building, and institutional workstation aesthetic |
| 2026-05-07 | Twelve Data Batching | Optimized Twelve Data fetcher to use batch requests (up to 8 symbols in 1 call) to stay within free-tier rate limits |
| 2026-05-07 | yFinance Reliability Overhaul | Switched from flaky bulk downloads to robust individual ticker fetching with automatic symbol resolution (`RELIANCE` → `RELIANCE.NS`) |
| 2026-05-07 | Technical Indicator Fixes | Added real-time calculation of Change %, 52W Range, and DMA 50 for the screener by fetching 6 months of historical data |
| 2026-05-07 | Live Market Ticker | Integrated dynamic yfinance-powered ticker on the landing page for Nifty 50, Nifty 100, Sensex, BTC, and ETH |
| 2026-05-07 | Admin Backend Repair | Fixed 'join duplication' bug in admin views using Subqueries; resolved multiple TemplateDoesNotExist errors by correcting file paths |
| 2026-05-07 | Suspension Enforcement | Implemented account suspension check in `trader_required` decorator and standardized UI messaging on the login page |
| 2026-05-08 | Dashboard Route Split | Restored `/dashboard/` as the chooser page, added `/dashboard/stocks/` and `/dashboard/crypto/`, and made `PaperX` always return to the chooser |
| 2026-05-08 | Crypto Dashboard | Added a separate `crypto-dashboard.html` so the crypto navbar `Dashboard` no longer lands on the analysis page |
| 2026-05-08 | Crypto Watchlist Rail | Added a left-side crypto watchlist rail on the crypto dashboard with crypto symbol search, add-to-watchlist flow, and crypto-only watchlist loading |
| 2026-05-08 | Crypto Dashboard Redesign | Redesigned the crypto dashboard to show open positions, profit/loss, holdings value, holdings, and recent trades |
| 2026-05-08 | Crypto Orders View | Added crypto-side `Orders` nav and made `/orders/?market=crypto` filter to crypto exchange activity |
| 2026-05-08 | Shared Crypto Sidebar | Moved the crypto watchlist rail into a shared include so it stays visible across crypto-side pages |

---

*To update this document, edit `PROJECT-DOCUMENTATION.md` in the project root. Add new models to Section 5, new endpoints to Sections 6 and 7, new templates to Section 8, feature notes to the relevant section, and log changes in Section 14.*
