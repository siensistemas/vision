import csv
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.utils import filtrar_por_sede, sede_activa
from apps.pacientes.models import Paciente

from .forms import PagoFormSet, VentaForm
from .models import EstadoVenta, MEDIOS_PAGO, PagoVenta, Venta


# Icono y color de Bootstrap para cada tarjeta de método de pago.
MEDIOS_META = {
    "EFECTIVO": ("bi-cash-coin", "success"),
    "TARJETA_CREDITO": ("bi-credit-card-2-front", "primary"),
    "TARJETA_DEBITO": ("bi-credit-card", "info"),
    "TRANSFERENCIA": ("bi-arrow-left-right", "warning"),
    "SISTECREDITO": ("bi-bank", "secondary"),
    "BONO": ("bi-ticket-perforated", "danger"),
    "ADDI": ("bi-wallet2", "dark"),
    "OTRO": ("bi-three-dots", "secondary"),
}


def valor_cero():
    return Value(0, output_field=DecimalField(max_digits=14, decimal_places=0))


def _filtrar(request):
    qs = Venta.objects.select_related("paciente", "sede", "asesor", "brigada")
    qs = filtrar_por_sede(qs, request)
    params = request.GET
    if params.get("q"):
        q = params["q"].strip()
        qs = qs.filter(
            Q(numero__icontains=q)
            | Q(paciente__cedula__icontains=q)
            | Q(paciente__nombre__icontains=q)
            | Q(observaciones__icontains=q)
        )
    if params.get("medio"):
        medio = params["medio"]
        # Incluye ventas donde el método aparece en cualquier fila de pago,
        # sin dejar fuera los pagos combinados. El respaldo a ``medio_pago``
        # mantiene las ventas antiguas que no tenían filas detalladas.
        qs = qs.filter(
            Q(pk__in=PagoVenta.objects.filter(medio=medio).values("venta_id"))
            | Q(medio_pago=medio)
        )
    if params.get("estado"):
        qs = qs.filter(estado=params["estado"])
    if params.get("desde"):
        qs = qs.filter(fecha__date__gte=params["desde"])
    if params.get("hasta"):
        qs = qs.filter(fecha__date__lte=params["hasta"])
    if params.get("brigada"):
        qs = qs.filter(brigada_id=params["brigada"])
    return qs


@login_required
def lista(request):
    qs = _filtrar(request)
    totales = qs.aggregate(
        venta=Coalesce(Sum("total_venta"), valor_cero()),
        consulta=Coalesce(Sum("consulta_monto"), valor_cero()),
        abono=Coalesce(Sum("abono_monto"), valor_cero()),
        cantidad=Count("id"),
    )
    totales["general"] = totales["venta"] + totales["consulta"]

    # Totales por método de pago calculados sobre las mismas ventas filtradas.
    pagos_agg = (
        PagoVenta.objects.filter(venta_id__in=qs.values("pk"))
        .values("medio")
        .annotate(total=Coalesce(Sum("monto"), valor_cero()), cantidad=Count("id"))
    )
    pagos_por_medio = {fila["medio"]: fila for fila in pagos_agg}
    medios_totales = []
    for value, label in MEDIOS_PAGO:
        icono, color = MEDIOS_META.get(value, ("bi-cash", "primary"))
        datos = pagos_por_medio.get(value, {"total": Decimal("0"), "cantidad": 0})
        parametros = request.GET.copy()
        parametros.pop("page", None)
        parametros["medio"] = value
        medios_totales.append(
            {
                "value": value,
                "label": label,
                "total": datos["total"],
                "cantidad": datos["cantidad"],
                "icono": icono,
                "color": color,
                "activo": request.GET.get("medio") == value,
                "url_filtro": "?" + parametros.urlencode(),
            }
        )

    paginator = Paginator(qs, 20)
    return render(
        request,
        "ventas/venta_list.html",
        {
            "ventas": paginator.get_page(request.GET.get("page")),
            "totales": totales,
            "medios": MEDIOS_PAGO,
            "medios_totales": medios_totales,
            "medio_activo_label": dict(MEDIOS_PAGO).get(
                request.GET.get("medio"), "Todos los métodos"
            ),
            "filtros": request.GET,
        },
    )


def actualizar_pagos(venta):
    """Sincroniza el total pagado, el medio principal y el estado con los pagos."""
    pagos = list(venta.pagos.all())
    venta.abono_monto = sum(p.monto or 0 for p in pagos)
    if pagos:
        venta.medio_pago = pagos[0].medio
    if venta.saldo_pendiente <= 0:
        venta.estado = EstadoVenta.PAGADA
    elif venta.total_pagado > 0:
        venta.estado = EstadoVenta.ABONADA
    else:
        venta.estado = EstadoVenta.PENDIENTE
    venta.save(update_fields=["abono_monto", "medio_pago", "estado", "actualizado_en"])
    return venta


def resolver_cliente(form):
    """Usa el cliente seleccionado (F7) o crea uno con los datos digitados."""
    paciente = form.cleaned_data.get("paciente")
    if paciente:
        return paciente
    cedula = (form.cleaned_data.get("cliente_cedula") or "").strip()
    nombre = (form.cleaned_data.get("cliente_nombre") or "").strip()
    paciente, _ = Paciente.objects.get_or_create(
        cedula=cedula,
        defaults={
            "nombre": nombre,
            "apellido": (form.cleaned_data.get("cliente_apellido") or "").strip(),
            "celular": (form.cleaned_data.get("cliente_celular") or "").strip(),
            "sede": form.instance.sede,
            "creado_por": form.instance.creado_por,
        },
    )
    return paciente


@login_required
def crear(request):
    sede = sede_activa(request)
    if not sede:
        messages.error(request, "No tienes una sede activa. Cierra sesión e ingresa nuevamente.")
        return redirect("core:dashboard")

    initial = {"asesor": request.user.pk}
    cliente = None
    if request.method == "POST":
        form = VentaForm(request.POST, initial=initial, sede=sede)
        formset = PagoFormSet(request.POST)
        form.instance.sede = sede
        form.instance.creado_por = request.user
        if form.is_valid() and formset.is_valid():
            form.instance.paciente = resolver_cliente(form)
            venta = form.save()
            formset.instance = venta
            formset.save()
            actualizar_pagos(venta)
            messages.success(request, f"Venta {venta.numero} registrada.")
            return redirect("ventas:detalle", pk=venta.pk)
        cliente = form.instance.paciente
    else:
        initial_get = dict(initial)
        if request.GET.get("brigada"):
            initial_get["brigada"] = request.GET["brigada"]
        form = VentaForm(initial=initial_get, sede=sede)
        formset = PagoFormSet()
    return render(
        request,
        "ventas/venta_form.html",
        {
            "form": form,
            "formset": formset,
            "accion": "Nueva",
            "sede": sede,
            "cliente": cliente,
        },
    )


@login_required
def editar(request, pk):
    venta = get_object_or_404(Venta, pk=pk)
    if request.method == "POST":
        form = VentaForm(request.POST, instance=venta, sede=venta.sede)
        formset = PagoFormSet(request.POST, instance=venta)
        if form.is_valid() and formset.is_valid():
            form.instance.paciente = resolver_cliente(form)
            form.save()
            formset.save()
            actualizar_pagos(venta)
            messages.success(request, "Venta actualizada.")
            return redirect("ventas:detalle", pk=venta.pk)
        cliente = form.instance.paciente
    else:
        form = VentaForm(instance=venta, sede=venta.sede)
        formset = PagoFormSet(instance=venta)
        cliente = venta.paciente
    return render(
        request,
        "ventas/venta_form.html",
        {
            "form": form,
            "formset": formset,
            "venta": venta,
            "accion": "Editar",
            "sede": venta.sede,
            "cliente": cliente,
        },
    )


@login_required
def detalle(request, pk):
    venta = get_object_or_404(
        Venta.objects.select_related("paciente", "sede", "asesor").prefetch_related("pagos"), pk=pk
    )
    return render(request, "ventas/venta_detail.html", {"venta": venta})


@login_required
def eliminar(request, pk):
    venta = get_object_or_404(Venta, pk=pk)
    if request.method == "POST":
        venta.delete()
        messages.warning(request, "Venta eliminada.")
        return redirect("ventas:lista")
    return render(request, "ventas/venta_confirm_delete.html", {"venta": venta})


@login_required
def exportar_csv(request):
    qs = _filtrar(request).order_by("fecha")
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="ventas_visionmedical.csv"'
    writer = csv.writer(response)
    writer.writerow(
        [
            "Número",
            "Fecha",
            "Sede",
            "Brigada",
            "Paciente",
            "Cédula",
            "Asesor",
            "Abono (consulta)",
            "Medio consulta",
            "Valor venta",
            "Abono + Venta",
            "Formas de pago",
            "Total pagado",
            "Pendiente",
            "Sobrante",
            "Estado",
            "Observaciones",
        ]
    )
    for v in qs:
        writer.writerow(
            [
                v.numero,
                v.fecha.strftime("%Y-%m-%d %H:%M"),
                v.sede.nombre,
                v.brigada.nombre if v.brigada else "",
                v.paciente.nombre_completo if v.paciente else "",
                v.paciente.cedula if v.paciente else "",
                v.asesor.username if v.asesor else "",
                v.consulta_monto,
                v.consulta_medio_display,
                v.total_venta,
                v.total_general,
                v.pago_display,
                v.total_pagado,
                v.saldo_pendiente,
                v.sobrante,
                v.get_estado_display(),
                v.observaciones,
            ]
        )
    return response
