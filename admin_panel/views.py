from django.db.models import Count, F, Sum, Subquery, OuterRef, FloatField
from django.db.models.functions import Coalesce
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from trades.models import Trade
from users.models import User, UserFeedback
from portfolio.models import PortfolioPosition
from datetime import date


class IsRoleAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.role == 'admin' or request.user.is_staff))


class AdminUsersAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        # Using Subqueries to avoid the join duplication bug (Cartesian product)
        # which happens when annotating multiple Sums across different relations.
        
        realized_pnl_sub = Trade.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum('pnl')
        ).values('s')

        invested_sub = PortfolioPosition.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum(F('quantity') * F('avg_buy_price'))
        ).values('s')

        current_val_sub = PortfolioPosition.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum('current_value')
        ).values('s')

        base = User.objects.filter(role='trader').annotate(
            realized_pnl_raw=Subquery(realized_pnl_sub, output_field=FloatField()),
            invested_raw=Subquery(invested_sub, output_field=FloatField()),
            current_value_raw=Subquery(current_val_sub, output_field=FloatField()),
        ).order_by('-created_at')

        rows = []
        for u in base:
            realized_pnl = float(u.realized_pnl_raw or 0)
            invested = float(u.invested_raw or 0)
            current_value = float(u.current_value_raw or 0)
            unrealized_pnl = current_value - invested
            
            rows.append({
                'id': u.id,
                'username': u.username,
                'email': u.email,
                'balance': float(u.balance),
                'is_active': u.is_active,
                'created_at': u.created_at,
                'realized_pnl': round(realized_pnl, 2),
                'unrealized_pnl': round(unrealized_pnl, 2),
            })
        return Response(rows)


class AdminTradesAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        trades = Trade.objects.select_related('user').all().order_by('-timestamp')
        payload = [
            {
                'id': t.id,
                'username': t.user.username if t.user else "System",
                'symbol': t.symbol,
                'exchange': t.exchange,
                'action': t.action,
                'order_type': t.order_type,
                'quantity': t.quantity,
                'price': float(t.price),
                'pnl': float(t.pnl or 0),
                'status': t.status,
                'timestamp': t.timestamp,
            }
            for t in trades
        ]
        return Response(payload)


class AdminLeaderboardAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        sort_by = request.query_params.get('sort', 'realized_pnl')
        
        realized_pnl_sub = Trade.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum('pnl')
        ).values('s')
        
        trade_count_sub = Trade.objects.filter(user=OuterRef('pk')).values('user').annotate(
            c=Count('id')
        ).values('c')

        invested_sub = PortfolioPosition.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum(F('quantity') * F('avg_buy_price'))
        ).values('s')

        current_val_sub = PortfolioPosition.objects.filter(user=OuterRef('pk')).values('user').annotate(
            s=Sum('current_value')
        ).values('s')

        base = User.objects.filter(role='trader').annotate(
            realized_pnl_raw=Subquery(realized_pnl_sub, output_field=FloatField()),
            trade_count_raw=Subquery(trade_count_sub),
            invested_raw=Subquery(invested_sub, output_field=FloatField()),
            current_value_raw=Subquery(current_val_sub, output_field=FloatField()),
        )

        rows = []
        for u in base:
            realized_pnl = float(u.realized_pnl_raw or 0)
            invested = float(u.invested_raw or 0)
            current_value = float(u.current_value_raw or 0)
            unrealized_pnl = current_value - invested
            
            rows.append(
                {
                    'username': u.username,
                    'current_balance': float(u.balance),
                    'current_value': round(current_value, 2),
                    'realized_pnl': round(realized_pnl, 2),
                    'unrealized_pnl': round(unrealized_pnl, 2),
                    'trade_count': u.trade_count_raw or 0,
                }
            )

        key_map = {
            'realized_pnl': lambda x: x['realized_pnl'],
            'unrealized_pnl': lambda x: x['unrealized_pnl'],
            'trade_count': lambda x: x['trade_count'],
            'current_balance': lambda x: x['current_balance'],
        }
        actual_sort = sort_by if sort_by in key_map else 'realized_pnl'
        rows.sort(key=key_map.get(actual_sort, key_map['realized_pnl']), reverse=True)
        return Response(rows)


class AdminUserActionAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def patch(self, request, user_id):
        action = request.data.get('action')
        if action not in ['pause', 'resume']:
            return Response({'error': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(id=user_id, role='trader').first()
        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        user.is_active = (action == 'resume')
        user.save(update_fields=['is_active'])
        return Response({'message': f'User {action}d successfully', 'is_active': user.is_active})

    def delete(self, request, user_id):
        user = User.objects.filter(id=user_id, role='trader').first()
        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        user.delete()
        return Response({'message': 'User deleted successfully'})


class AdminUserProfileAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request, user_id):
        user = User.objects.filter(id=user_id, role='trader').first()
        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        positions = PortfolioPosition.objects.filter(user=user)
        holdings = [
            {
                'symbol': p.symbol,
                'quantity': p.quantity,
                'avg_buy_price': float(p.avg_buy_price),
                'current_value': float(p.current_value) if p.current_value else float(p.avg_buy_price * p.quantity)
            }
            for p in positions if p.quantity > 0
        ]

        trades = Trade.objects.filter(user=user).order_by('-timestamp')
        trade_history = [
            {
                'id': t.id,
                'symbol': t.symbol,
                'action': t.action,
                'quantity': t.quantity,
                'price': float(t.price),
                'status': t.status,
                'timestamp': t.timestamp,
            }
            for t in trades
        ]

        realized_pnl = sum(float(t.pnl) for t in trades if t.pnl)
        invested = sum(float(p.quantity * p.avg_buy_price) for p in positions if p.quantity > 0)
        current_val = sum(h['current_value'] for h in holdings)
        unrealized_pnl = current_val - invested

        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'balance': float(user.balance),
                'is_active': user.is_active,
                'created_at': user.created_at,
                'realized_pnl': round(realized_pnl, 2),
                'unrealized_pnl': round(unrealized_pnl, 2),
            },
            'holdings': holdings,
            'trades': trade_history
        })


from django.db.models.functions import TruncDate

class AdminPlatformReportAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        total_users = User.objects.filter(role='trader').count()
        total_trades = Trade.objects.count()
        total_feedbacks = UserFeedback.objects.count()

        realised_agg = Trade.objects.filter(status='executed').aggregate(s=Sum('pnl'))
        realised_pnl = float(realised_agg['s'] or 0)

        unrealised_agg = PortfolioPosition.objects.filter(quantity__gt=0).aggregate(
            s=Sum(F('current_value') - F('quantity') * F('avg_buy_price'))
        )
        unrealised_pnl = float(unrealised_agg['s'] or 0)

        return Response({
            'total_users': total_users,
            'total_trades': total_trades,
            'total_feedbacks': total_feedbacks,
            'realised_pnl': round(realised_pnl, 2),
            'unrealised_pnl': round(unrealised_pnl, 2),
        })

class AdminUserAnalyticsAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        users_over_time = User.objects.filter(role='trader').annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(count=Count('id')).order_by('date')
        
        return Response([
            {'date': item['date'].strftime('%Y-%m-%d') if item['date'] else 'Unknown', 'count': item['count']}
            for item in users_over_time
        ])

class AdminTradeAnalyticsAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        trending = Trade.objects.values('symbol').annotate(count=Count('id')).order_by('-count')[:10]
        
        most_bought = Trade.objects.filter(action='buy').values('symbol').annotate(
            volume=Sum('quantity')
        ).order_by('-volume')[:10]
        
        most_sold = Trade.objects.filter(action='sell').values('symbol').annotate(
            volume=Sum('quantity')
        ).order_by('-volume')[:10]

        return Response({
            'trending': list(trending),
            'most_bought': list(most_bought),
            'most_sold': list(most_sold),
        })

class AdminFeedbackAPI(APIView):
    permission_classes = [IsRoleAdmin]

    def get(self, request):
        feedbacks = UserFeedback.objects.select_related('user').order_by('-created_at')
        return Response([
            {
                'id': f.id,
                'user_id': f.user.id,
                'username': f.user.username,
                'message': f.message,
                'created_at': f.created_at,
            }
            for f in feedbacks
        ])
