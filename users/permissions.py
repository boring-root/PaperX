from rest_framework import permissions

class IsTrader(permissions.BasePermission):
    """
    Custom permission to only allow traders to access the API.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'trader')
