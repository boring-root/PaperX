from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from functools import wraps

def trader_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        # Check for suspension
        if not request.user.is_active:
            logout(request)
            messages.error(request, 'Your account has been suspended. Please contact support.')
            return redirect('login')
            
        if request.user.role != 'trader':
            messages.error(request, 'Trader access required. Admins do not have trading features.')
            return redirect('admin_users_page')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
