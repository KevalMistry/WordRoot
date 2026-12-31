from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def role_required(*roles, login_url='login'):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path(), login_url)
            if user.is_superuser or getattr(user, 'role', None) == 'super_admin':
                role = 'super_admin'
            else:
                role = getattr(user, 'role', None)
            if role in roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied
        return _wrapped
    return decorator


def super_admin_required(view_func=None, login_url='login'):
    decorator = role_required('super_admin', login_url=login_url)
    return decorator(view_func) if view_func else decorator


def branch_admin_required(view_func=None, login_url='login'):
    decorator = role_required('branch_admin', login_url=login_url)
    return decorator(view_func) if view_func else decorator


def marketing_required(view_func=None, login_url='login'):
    decorator = role_required('marketing', 'super_admin', login_url=login_url)
    return decorator(view_func) if view_func else decorator
