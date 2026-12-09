from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.utils import filtrar_por_sede, sede_activa
from apps.ventas.models import Venta

from .forms import BrigadaAtencionForm, BrigadaForm
from .models import Brigada


def valor_cero():
    return Value(0, output_field=DecimalField(max_digits=14, decimal_places=0))


@login_required
def lista(request):
    qs = Brigada.objects.select_related("sede", "responsable").annotate(
        n_ventas=Count("ventas", distinct=True),
        n_atenciones=Count("atenciones", distinct=True),
        total=Coalesce(Sum("ventas__total_venta"), valor_cero())
        + Coalesce(Sum("ventas__consulta_monto"), valor_cero()),
        pagado=Coalesce(Sum("ventas__abono_monto"), valor_cero()),
    ).order_by("-fecha", "-id")
    qs = filtrar_por_sede(qs, request)
    if request.GET.get("q"):
        q = request.GET["q"].strip()
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(lugar__icontains=q)
            | Q(ciudad__icontains=q)
            | Q(responsable__username__icontains=q)
        )
    if request.GET.get("estado"):
        qs = qs.filter(estado=request.GET["estado"])
    if request.GET.get("desde"):
        qs = qs.filter(fecha__gte=request.GET["desde"])
    if request.GET.get("hasta"):
        qs = qs.filter(fecha__lte=request.GET["hasta"])

    totales = qs.aggregate(
        brigadas=Count("id"),
        ventas=Coalesce(Sum("n_ventas"), Value(0)),
        atendidos=Coalesce(Sum("n_atenciones"), Value(0)),
    )
    paginator = Paginator(qs, 20)
    return render(
        request,
        "brigadas/brigada_list.html",
        {
            "brigadas": paginator.get_page(request.GET.get("page")),
            "totales": totales,
            "filtros": request.GET,
        },
    )


@login_required
def crear(request):
    sede = sede_activa(request)
    if request.method == "POST":
        form = BrigadaForm(request.POST)
        if form.is_valid():
            brigada = form.save(commit=False)
            brigada.creado_por = request.user
            if not brigada.responsable_id:
                brigada.responsable = request.user
            brigada.save()
            messages.success(request, f"Brigada '{brigada.nombre}' creada.")
            return redirect("brigadas:detalle", pk=brigada.pk)
    else:
        initial = {"responsable": request.user.pk}
        if sede:
            initial["sede"] = sede.pk
        form = BrigadaForm(initial=initial)
    return render(request, "brigadas/brigada_form.html", {"form": form, "accion": "Nueva"})


@login_required
def editar(request, pk):
    brigada = get_object_or_404(Brigada, pk=pk)
    if request.method == "POST":
        form = BrigadaForm(request.POST, instance=brigada)
        if form.is_valid():
            form.save()
            messages.success(request, "Brigada actualizada.")
            return redirect("brigadas:detalle", pk=brigada.pk)
    else:
        form = BrigadaForm(instance=brigada)
    return render(
        request,
        "brigadas/brigada_form.html",
        {"form": form, "brigada": brigada, "accion": "Editar"},
    )


@login_required
def detalle(request, pk):
    brigada = get_object_or_404(
        Brigada.objects.select_related("sede", "responsable"), pk=pk
    )
    ventas = (
        Venta.objects.filter(brigada=brigada)
        .select_related("paciente", "asesor")
        .order_by("-fecha")
    )
    totales = ventas.aggregate(
        venta=Coalesce(Sum("total_venta"), valor_cero()),
        consulta=Coalesce(Sum("consulta_monto"), valor_cero()),
        pagado=Coalesce(Sum("abono_monto"), valor_cero()),
        cantidad=Count("id"),
    )
    totales["general"] = totales["venta"] + totales["consulta"]
    totales["pendiente"] = max(totales["general"] - totales["pagado"], 0)

    atenciones = brigada.atenciones.select_related("paciente", "atendido_por")
    form_atencion = BrigadaAtencionForm()
    return render(
        request,
        "brigadas/brigada_detail.html",
        {
            "brigada": brigada,
            "ventas": ventas[:20],
            "totales": totales,
            "atenciones": atenciones[:30],
            "form_atencion": form_atencion,
        },
    )


@login_required
def agregar_atencion(request, pk):
    brigada = get_object_or_404(Brigada, pk=pk)
    if request.method != "POST":
        return redirect("brigadas:detalle", pk=pk)
    form = BrigadaAtencionForm(request.POST)
    if form.is_valid():
        atencion = form.save(commit=False)
        atencion.brigada = brigada
        atencion.atendido_por = request.user
        try:
            atencion.save()
            messages.success(request, "Paciente agregado a la brigada.")
        except Exception:
            messages.warning(request, "Ese paciente ya está registrado en esta brigada.")
    else:
        messages.error(request, "Selecciona un paciente válido.")
    return redirect("brigadas:detalle", pk=pk)


@login_required
def eliminar(request, pk):
    brigada = get_object_or_404(Brigada, pk=pk)
    if request.method == "POST":
        nombre = brigada.nombre
        brigada.delete()
        messages.warning(request, f"Brigada '{nombre}' eliminada.")
        return redirect("brigadas:lista")
    return render(request, "brigadas/brigada_confirm_delete.html", {"brigada": brigada})
