from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce, TruncDate
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.devoluciones.models import Devolucion
from apps.laboratorio.models import EstadoOrden, OrdenLaboratorio
from apps.pacientes.models import Paciente
from apps.ventas.models import MEDIOS_PAGO, Venta

from .forms import LoginForm, PerfilForm
from .models import Role
from .utils import filtrar_por_sede, sede_activa, sedes_permitidas


def valor_cero():
    return Value(0, output_field=DecimalField(max_digits=14, decimal_places=0))


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            sede = form.cleaned_data["sede"]
            if user is None:
                messages.error(request, "Usuario o contraseña incorrectos.")
            else:
                profile = getattr(user, "profile", None)
                autorizado = (
                    user.is_superuser
                    or (profile is not None and profile.todas_sedes)
                    or (
                        profile is not None
                        and (
                            profile.sedes.filter(pk=sede.pk).exists()
                            or profile.sede_id == sede.pk
                        )
                    )
                )
                if not autorizado:
                    form.add_error(
                        "sede", "Este usuario no está registrado en la sede seleccionada."
                    )
                    messages.error(request, "El usuario no está autorizado en esa sede.")
                else:
                    login(request, user)
                    request.session["sede_activa"] = str(sede.pk)
                    return redirect("core:dashboard")
    else:
        form = LoginForm(request)
    return render(request, "registration/login.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Sesión cerrada correctamente.")
    return redirect("core:login")


@require_POST
@login_required
def cambiar_sede(request):
    sede_id = request.POST.get("sede")
    permitidas = sedes_permitidas(request)
    if sede_id == "todas":
        profile = getattr(request.user, "profile", None)
        if request.user.is_superuser or (profile and profile.todas_sedes):
            request.session.pop("sede_activa", None)
            messages.info(request, "Ahora ves todas las sedes.")
        else:
            messages.error(request, "No tienes acceso a todas las sedes.")
    elif permitidas.filter(pk=sede_id).exists():
        request.session["sede_activa"] = sede_id
        messages.success(request, "Sede activa actualizada.")
    else:
        messages.error(request, "Sede no autorizada para tu usuario.")
    return redirect(request.POST.get("next") or "core:dashboard")


@login_required
def perfil(request):
    instance = getattr(request.user, "profile", None)
    if instance is None:
        return redirect("core:dashboard")
    if request.method == "POST":
        form = PerfilForm(request.POST, instance=instance, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado.")
            return redirect("core:perfil")
    else:
        form = PerfilForm(instance=instance, user=request.user)
    return render(request, "core/perfil.html", {"form": form, "profile": instance})


def _rango_fechas(periodo):
    hoy = timezone.localdate()
    if periodo == "hoy":
        return hoy, hoy
    if periodo == "semana":
        return hoy - timedelta(days=6), hoy
    if periodo == "mes":
        return hoy.replace(day=1), hoy
    if periodo == "trimestre":
        return hoy - timedelta(days=89), hoy
    return None, None


@login_required
def dashboard(request):
    periodo = request.GET.get("periodo", "mes")
    desde, hasta = _rango_fechas(periodo)

    ventas = filtrar_por_sede(Venta.objects.all(), request)
    ordenes = filtrar_por_sede(OrdenLaboratorio.objects.all(), request)
    pacientes = filtrar_por_sede(Paciente.objects.all(), request)
    devoluciones = filtrar_por_sede(Devolucion.objects.all(), request)

    if desde:
        ventas = ventas.filter(fecha__date__range=(desde, hasta))
        ordenes = ordenes.filter(fecha_creacion__date__range=(desde, hasta))
        pacientes = pacientes.filter(creado_en__date__range=(desde, hasta))

    totales = ventas.aggregate(
        venta=Coalesce(Sum("total_venta"), valor_cero()),
        consulta=Coalesce(Sum("consulta_monto"), valor_cero()),
        abono=Coalesce(Sum("abono_monto"), valor_cero()),
        cantidad=Count("id"),
    )
    totales["general"] = (totales["venta"] or 0) + (totales["consulta"] or 0)

    por_dia_qs = (
        ventas.annotate(dia=TruncDate("fecha"))
        .values("dia")
        .annotate(total=Sum("total_venta"), consulta=Sum("consulta_monto"))
        .order_by("dia")
    )
    por_dia = [
        {
            "dia": row["dia"].isoformat() if row["dia"] else "",
            "total": float(row["total"] or 0),
            "consulta": float(row["consulta"] or 0),
        }
        for row in por_dia_qs
    ]

    por_medio_qs = (
        ventas.values("medio_pago")
        .annotate(total=Sum("total_venta"), cantidad=Count("id"))
        .order_by("-total")
    )
    por_medio = [
        {
            "label": dict(MEDIOS_PAGO).get(row["medio_pago"], row["medio_pago"]),
            "total": float(row["total"] or 0),
            "cantidad": row["cantidad"],
        }
        for row in por_medio_qs
    ]

    pipeline_qs = ordenes.values("estado").annotate(cantidad=Count("id"))
    pipeline = [
        {
            "estado": row["estado"],
            "label": EstadoOrden(row["estado"]).label,
            "cantidad": row["cantidad"],
        }
        for row in pipeline_qs
    ]

    top_asesores = list(
        ventas.exclude(asesor__isnull=True)
        .values("asesor__username")
        .annotate(total=Sum("total_venta"), cantidad=Count("id"))
        .order_by("-total")[:5]
    )

    context = {
        "periodo": periodo,
        "totales": totales,
        "por_dia": por_dia,
        "por_medio": por_medio,
        "pipeline": pipeline,
        "top_asesores": top_asesores,
        "kpi_ordenes_activas": ordenes.exclude(
            estado__in=[EstadoOrden.ENTREGADA, EstadoOrden.PACIENTE_INFORMADO]
        ).count(),
        "kpi_devoluciones": devoluciones.exclude(estado="RESUELTA").count(),
        "kpi_pacientes": pacientes.count(),
        "ultimas_ventas": ventas.select_related("paciente", "sede", "asesor")[:8],
        "ultimas_ordenes": ordenes.select_related("paciente", "sede")[:8],
        "sede_actual": sede_activa(request),
        "roles": Role.choices,
    }
    return render(request, "core/dashboard.html", context)


@login_required
def health_json(request):
    return JsonResponse({"ok": True, "sede": getattr(sede_activa(request), "nombre", None)})
