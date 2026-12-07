from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import Sede
from apps.core.utils import filtrar_por_sede, sede_activa
from apps.pacientes.models import Paciente

from .forms import CambioEstadoForm, OrdenForm, OrdenRapidaForm
from .models import EstadoOrden, OrdenLaboratorio, PIPELINE


@login_required
def lista(request):
    qs = OrdenLaboratorio.objects.select_related("paciente", "sede", "sede_destino")
    qs = filtrar_por_sede(qs, request)
    if request.GET.get("estado"):
        qs = qs.filter(estado=request.GET["estado"])
    if request.GET.get("q"):
        q = request.GET["q"].strip()
        qs = qs.filter(
            Q(numero__icontains=q)
            | Q(numero_orden_laboratorio__icontains=q)
            | Q(paciente__cedula__icontains=q)
            | Q(paciente__nombre__icontains=q)
        )
    paginator = Paginator(qs, 20)
    return render(
        request,
        "laboratorio/orden_list.html",
        {
            "ordenes": paginator.get_page(request.GET.get("page")),
            "pipeline": PIPELINE,
            "filtros": request.GET,
        },
    )


@login_required
def crear(request):
    sede = sede_activa(request)
    if request.method == "POST":
        form = OrdenForm(request.POST)
        form.instance.creado_por = request.user
        if form.is_valid():
            orden = form.save()
            messages.success(request, f"Orden {orden.numero} creada.")
            return redirect("laboratorio:detalle", pk=orden.pk)
    else:
        initial = {"sede": sede.pk} if sede else {}
        form = OrdenForm(initial=initial)
    return render(request, "laboratorio/orden_form.html", {"form": form, "accion": "Nueva"})


@login_required
def editar(request, pk):
    orden = get_object_or_404(OrdenLaboratorio, pk=pk)
    if request.method == "POST":
        form = OrdenForm(request.POST, instance=orden)
        if form.is_valid():
            form.save()
            messages.success(request, "Orden actualizada.")
            return redirect("laboratorio:detalle", pk=orden.pk)
    else:
        form = OrdenForm(instance=orden)
    return render(
        request,
        "laboratorio/orden_form.html",
        {"form": form, "orden": orden, "accion": "Editar"},
    )


@login_required
def detalle(request, pk):
    orden = get_object_or_404(
        OrdenLaboratorio.objects.select_related(
            "paciente", "sede", "sede_destino", "venta", "asesor"
        ).prefetch_related("eventos"),
        pk=pk,
    )
    sedes = Sede.objects.filter(activa=True).exclude(pk=orden.sede_id)
    return render(
        request,
        "laboratorio/orden_detail.html",
        {
            "orden": orden,
            "pipeline": PIPELINE,
            "indice_actual": PIPELINE.index(orden.estado) if orden.estado in PIPELINE else -1,
            "form_estado": CambioEstadoForm(sedes=sedes),
        },
    )


@require_POST
@login_required
def cambiar_estado(request, pk):
    orden = get_object_or_404(OrdenLaboratorio, pk=pk)
    form = CambioEstadoForm(request.POST, sedes=Sede.objects.filter(activa=True))
    if not form.is_valid():
        messages.error(request, "Revisa el formulario de cambio de estado.")
        return redirect("laboratorio:detalle", pk=orden.pk)

    datos = form.cleaned_data
    estado = datos["estado"]
    if estado == EstadoOrden.ENVIADA_OTRA_SEDE and not datos["sede_destino"]:
        messages.error(request, "Selecciona la sede destino antes de enviar.")
        return redirect("laboratorio:detalle", pk=orden.pk)
    if estado == EstadoOrden.PACIENTE_INFORMADO and not datos["fecha_llamada_programada"]:
        messages.error(request, "Registra la fecha programada de llamada al paciente.")
        return redirect("laboratorio:detalle", pk=orden.pk)

    campos = {}
    if datos["sede_destino"]:
        campos["sede_destino"] = datos["sede_destino"]
    if datos["fecha_llamada_programada"]:
        campos["fecha_llamada_programada"] = datos["fecha_llamada_programada"]
    if estado == EstadoOrden.PACIENTE_INFORMADO and datos["nota"]:
        campos["nota_llamada"] = datos["nota"]

    orden.cambiar_estado(
        estado,
        usuario=request.user,
        nota=datos["nota"],
        sede=sede_activa(request),
        **campos,
    )
    messages.success(request, f"Pipeline actualizado: {dict(EstadoOrden.choices)[estado]}.")
    return redirect("laboratorio:detalle", pk=orden.pk)


@login_required
def orden_rapida(request):
    """Módulo de digitación: cédula del paciente -> orden de laboratorio de gafas."""
    if request.method == "POST":
        form = OrdenRapidaForm(request.POST, sedes=Sede.objects.filter(activa=True))
        if form.is_valid():
            datos = form.cleaned_data
            paciente = Paciente.objects.filter(cedula=datos["cedula"]).first()
            if paciente is None:
                if not datos["nombre"]:
                    form.add_error("nombre", "Escribe el nombre del paciente nuevo.")
                else:
                    paciente = Paciente.objects.create(
                        cedula=datos["cedula"],
                        nombre=datos["nombre"],
                        apellido=datos["apellido"],
                        celular=datos["celular"],
                        sede=datos["sede"],
                        creado_por=request.user,
                    )
            if paciente is not None:
                orden = OrdenLaboratorio.objects.create(
                    sede=datos["sede"],
                    paciente=paciente,
                    asesor=request.user,
                    tipo_producto=datos["tipo_producto"],
                    detalle=datos["detalle"],
                    numero_orden_laboratorio=datos["numero_orden_laboratorio"],
                    observaciones=datos["observaciones"],
                    creado_por=request.user,
                )
                messages.success(request, f"Orden {orden.numero} creada para {paciente.nombre_completo}.")
                return redirect("laboratorio:detalle", pk=orden.pk)
    else:
        sede = sede_activa(request)
        initial = {"sede": sede.pk} if sede else {"tipo_producto": "GAFAS"}
        form = OrdenRapidaForm(initial=initial, sedes=Sede.objects.filter(activa=True))
    return render(request, "laboratorio/orden_rapida.html", {"form": form})
