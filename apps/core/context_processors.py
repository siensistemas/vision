from .models import Role
from .utils import sede_activa, sedes_permitidas


def global_context(request):
    return {
        "sedes": sedes_permitidas(request),
        "sedes_permitidas": sedes_permitidas(request),
        "sede_activa": sede_activa(request),
        "roles": Role.choices,
        "puede_ver_todas": (
            request.user.is_authenticated
            and (
                request.user.is_superuser
                or getattr(getattr(request.user, "profile", None), "todas_sedes", False)
            )
        ),
    }
