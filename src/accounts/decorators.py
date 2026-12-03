from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or user.role == "admin"):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return login_required(wraps(view_func)(wrapper))
