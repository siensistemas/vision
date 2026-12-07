from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.utils import filtrar_por_sede, sede_activa

from .forms import DevolucionForm
from .models import Devolucion


@login_required
def lista(request):
    qs = Devolucion.objects.select_related("sede", "orden", "paciente")
    qs = filtrar_por_sede(qs, request)
    if request.GET.get("estado"):
        qs = qs.filter(estado=request.GET["estado"])
    if request.GET.get("q"):
        q = request.GET["q"].strip()
        qs = qs.filter(
            Q(numero__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(paciente__cedula__icontains=q)
        )
    paginator = Paginator(qs, 20)
    return render(
        request,
        "devoluciones/devolucion_list.html",
        {
            "devoluciones": paginator.get_page(request.GET.get("page")),
            "filtros": request.GET,
        },
    )


@login_required
def crear(request):
    if request.method == "POST":
        form = DevolucionForm(request.POST)
        form.instance.creado_por = request.user
        if form.is_valid():
            devolucion = form.save()
            messages.success(request, f"Devolución {devolucion.numero} registrada.")
            return redirect("devoluciones:detalle", pk=devolucion.pk)
    else:
        sede = sede_activa(request)
        initial = {"sede": sede.pk} if sede else {}
        if request.GET.get("orden"):
            initial["orden"] = request.GET["orden"]
        if request.GET.get("paciente"):
            initial["paciente"] = request.GET["paciente"]
        form = DevolucionForm(initial=initial)
    return render(
        request, "devoluciones/devolucion_form.html", {"form": form, "accion": "Nueva"}
    )


@login_required
def editar(request, pk):
    devolucion = get_object_or_404(Devolucion, pk=pk)
    if request.method == "POST":
        form = DevolucionForm(request.POST, instance=devolucion)
        if form.is_valid():
            form.save()
            messages.success(request, "Devolución actualizada.")
            return redirect("devoluciones:detalle", pk=devolucion.pk)
    else:
        form = DevolucionForm(instance=devolucion)
    return render(
        request,
        "devoluciones/devolucion_form.html",
        {"form": form, "devolucion": devolucion, "accion": "Editar"},
    )


@login_required
def detalle(request, pk):
    devolucion = get_object_or_404(
        Devolucion.objects.select_related("sede", "orden", "paciente"), pk=pk
    )
    return render(request, "devoluciones/devolucion_detail.html", {"devolucion": devolucion})
