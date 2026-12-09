from decimal import Decimal

from django.db.models import Sum
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from portfolio.models import PortfolioPosition, PortfolioSnapshot
from portfolio.serializers import PortfolioPositionSerializer
from trades.models import Trade
from trades.services import get_live_price
from users.permissions import IsTrader


def _is_crypto_symbol(symbol: str) -> bool:
    return (symbol or '').upper().endswith('-USD')


class PortfolioAPI(APIView):
    permission_classes = [permissions.IsAuthenticated, IsTrader]

    def get(self, request):
        market = (request.query_params.get('market') or 'stock').strip().lower()
        positions = PortfolioPosition.objects.filter(user=request.user)
        if market == 'crypto':
            positions = [p for p in positions if _is_crypto_symbol(p.symbol)]
            balance = request.user.crypto_balance
            realised_agg = Trade.objects.filter(user=request.user, status='executed', exchange='CRYPTO').aggregate(s=Sum('pnl'))
        else:
            positions = [p for p in positions if not _is_crypto_symbol(p.symbol)]
            balance = request.user.balance
            realised_agg = Trade.objects.filter(user=request.user, status='executed').exclude(exchange='CRYPTO').aggregate(s=Sum('pnl'))
        total_market_value = Decimal('0')
        total_cost = Decimal('0')

        for pos in positions:
            try:
                price = get_live_price(pos.symbol)
            except Exception:
                price = pos.avg_buy_price
            pos.current_value = Decimal(pos.quantity) * price
            pos.save(update_fields=['current_value'])
            total_market_value += pos.current_value
            total_cost += Decimal(pos.quantity) * pos.avg_buy_price

        pnl = total_market_value - total_cost
        realised_pnl = float(realised_agg['s'] or 0)
        return Response(
            {
                'balance': float(balance),
                'portfolio_value': float(total_market_value),
                'pnl': float(pnl),
                'realised_pnl': realised_pnl,
                'positions': PortfolioPositionSerializer(positions, many=True).data,
                'market': market,
            }
        )


class DashboardSummaryAPI(APIView):
    permission_classes = [permissions.IsAuthenticated, IsTrader]

    def get(self, request):
        market = (request.query_params.get('market') or 'stock').strip().lower()
        positions = PortfolioPosition.objects.filter(user=request.user)
        if market == 'crypto':
            open_positions = sum(1 for p in positions if p.quantity > 0 and _is_crypto_symbol(p.symbol))
            balance = request.user.crypto_balance
            recent_trades = Trade.objects.filter(user=request.user, exchange='CRYPTO')[:5]
        else:
            open_positions = sum(1 for p in positions if p.quantity > 0 and not _is_crypto_symbol(p.symbol))
            balance = request.user.balance
            recent_trades = Trade.objects.filter(user=request.user).exclude(exchange='CRYPTO')[:5]
        return Response(
            {
                'balance': float(balance),
                'open_positions': open_positions,
                'recent_trades': [
                    {
                        'symbol': t.symbol,
                        'action': t.action,
                        'quantity': t.quantity,
                        'price': float(t.price),
                        'status': t.status,
                        'timestamp': t.timestamp,
                    }
                    for t in recent_trades
                ],
                'market': market,
            }
        )


class PortfolioHistoryAPI(APIView):
    permission_classes = [permissions.IsAuthenticated, IsTrader]

    def get(self, request):
        market = (request.query_params.get('market') or 'stock').strip().lower()
        is_crypto = (market == 'crypto')

        # For the stock side: use fast snapshots when available.
        # For the crypto side: ALWAYS derive from trades. Existing snapshots store a combined
        # portfolio_value (stock + crypto) and old snapshots have crypto_balance=0 by default,
        # so they produce an inaccurate/empty chart for crypto. Once per-side snapshot columns
        # are added, this can be revisited.
        if not is_crypto:
            snapshots = PortfolioSnapshot.objects.filter(user=request.user).order_by('created_at')
            if snapshots.exists():
                snapshots = list(snapshots[:60])
                return Response(
                    {
                        'labels': [s.created_at.strftime('%Y-%m-%d %H:%M') for s in snapshots],
                        'portfolio_values': [float(s.portfolio_value) for s in snapshots],
                        'balances': [float(s.balance) for s in snapshots],
                        'total_values': [float(s.portfolio_value + s.balance) for s in snapshots],
                    }
                )

        # Derive history from existing trade records
        trades = Trade.objects.filter(user=request.user, status='executed').order_by('timestamp')
        if is_crypto:
            trades = trades.filter(exchange='CRYPTO')
        else:
            trades = trades.exclude(exchange='CRYPTO')

        if not trades.exists():
            return Response(
                {'labels': [], 'portfolio_values': [], 'balances': [], 'total_values': []}
            )

        # Compute initial balance by working backwards
        current_balance = request.user.crypto_balance if is_crypto else request.user.balance
        total_buys = sum(t.quantity * t.price for t in trades if t.action == 'buy')
        total_sells = sum(t.quantity * t.price for t in trades if t.action == 'sell')
        balance = current_balance + total_buys - total_sells

        positions = {}  # symbol -> {'qty': int, 'avg_price': Decimal}
        last_price = {}  # symbol -> last known trade price
        labels = []
        portfolio_values = []
        balances = []
        total_values = []

        for trade in trades:
            if trade.action == 'buy':
                cost = Decimal(trade.quantity) * trade.price
                balance -= cost
                old_qty = positions.get(trade.symbol, {}).get('qty', 0)
                old_avg = positions.get(trade.symbol, {}).get('avg_price', Decimal('0'))
                new_qty = old_qty + trade.quantity
                new_avg = (Decimal(old_qty) * old_avg + Decimal(trade.quantity) * trade.price) / Decimal(new_qty) if new_qty > 0 else Decimal('0')
                positions[trade.symbol] = {'qty': new_qty, 'avg_price': new_avg}
            else:
                proceeds = Decimal(trade.quantity) * trade.price
                balance += proceeds
                old_qty = positions.get(trade.symbol, {}).get('qty', 0)
                new_qty = old_qty - trade.quantity
                if new_qty <= 0:
                    positions.pop(trade.symbol, None)
                else:
                    positions[trade.symbol]['qty'] = new_qty

            last_price[trade.symbol] = trade.price

            # Portfolio value = sum of held positions
            holdings_value = sum(
                Decimal(pos['qty']) * last_price.get(sym, pos['avg_price'])
                for sym, pos in positions.items()
            )

            labels.append(trade.timestamp.strftime('%Y-%m-%d %H:%M'))
            portfolio_values.append(float(holdings_value))
            balances.append(float(balance))
            total_values.append(float(holdings_value + balance))

        return Response(
            {
                'labels': labels,
                'portfolio_values': portfolio_values,
                'balances': balances,
                'total_values': total_values,
            }
        )
