from .models import Sede


def sedes_permitidas(request):
    """Sedes en las que el usuario está autorizado (session/login)."""
    if not getattr(request.user, "is_authenticated", False):
        return Sede.objects.none()
    profile = getattr(request.user, "profile", None)
    if request.user.is_superuser or (profile and profile.todas_sedes):
        return Sede.objects.filter(activa=True)
    if profile:
        ids = set(profile.sedes.values_list("id", flat=True))
        if profile.sede_id:
            ids.add(profile.sede_id)
        return Sede.objects.filter(activa=True, id__in=ids)
    return Sede.objects.none()


def sede_activa(request):
    """Sede seleccionada en la sesión, validada contra las sedes permitidas."""
    permitidas = sedes_permitidas(request)
    sede_id = request.session.get("sede_activa")
    sede = permitidas.filter(pk=sede_id).first() if sede_id else None
    if sede is None:
        sede = permitidas.first()
        if sede:
            request.session["sede_activa"] = str(sede.pk)
    return sede


def filtrar_por_sede(queryset, request, campo="sede"):
    """Aplica el filtro de sede activa. Sin sede activa = ver todas (admin)."""
    sede = sede_activa(request)
    if sede:
        return queryset.filter(**{campo: sede})
    return queryset
