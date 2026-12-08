from rest_framework.permissions import BasePermission
class IsRecruiter(BasePermission):
    message = "Sign in with a staff account to approve or apply changes."
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
