from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import Role


def role_required(*roles):
    """Permite el acceso a los roles indicados (superusuario siempre puede)."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            profile = getattr(request.user, "profile", None)
            user_role = profile.role if profile else None
            if request.user.is_superuser or user_role in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, "No tienes permiso para acceder a ese módulo.")
            return redirect("core:dashboard")

        return wrapper

    return decorator


admin_required = role_required(Role.ADMIN)
gerente_required = role_required(Role.ADMIN, Role.GERENTE)
laboratorio_required = role_required(Role.ADMIN, Role.GERENTE, Role.LABORATORIO)
