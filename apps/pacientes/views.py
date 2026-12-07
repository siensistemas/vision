from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import Sede
from apps.core.utils import filtrar_por_sede, sede_activa

from .forms import PacienteForm
from .models import Paciente


@login_required
def lista(request):
    qs = filtrar_por_sede(Paciente.objects.all(), request)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(cedula__icontains=q)
            | Q(nombre__icontains=q)
            | Q(apellido__icontains=q)
            | Q(celular__icontains=q)
        )
    paginator = Paginator(qs, 20)
    return render(
        request,
        "pacientes/paciente_list.html",
        {"pacientes": paginator.get_page(request.GET.get("page")), "q": q},
    )


@login_required
def crear(request):
    if request.method == "POST":
        form = PacienteForm(request.POST)
        form.instance.creado_por = request.user
        if not form.instance.sede_id:
            form.instance.sede = sede_activa(request)
        if form.is_valid():
            paciente = form.save()
            messages.success(request, f"Paciente {paciente.nombre_completo} creado.")
            return redirect("pacientes:detalle", pk=paciente.pk)
    else:
        initial = {}
        sede = sede_activa(request)
        if sede:
            initial["sede"] = sede.pk
        form = PacienteForm(initial=initial)
    return render(request, "pacientes/paciente_form.html", {"form": form, "accion": "Nuevo"})


@login_required
def editar(request, pk):
    paciente = get_object_or_404(Paciente, pk=pk)
    if request.method == "POST":
        form = PacienteForm(request.POST, instance=paciente)
        if form.is_valid():
            form.save()
            messages.success(request, "Paciente actualizado.")
            return redirect("pacientes:detalle", pk=paciente.pk)
    else:
        form = PacienteForm(instance=paciente)
    return render(
        request,
        "pacientes/paciente_form.html",
        {"form": form, "paciente": paciente, "accion": "Editar"},
    )


@login_required
def detalle(request, pk):
    paciente = get_object_or_404(Paciente, pk=pk)
    return render(
        request,
        "pacientes/paciente_detail.html",
        {
            "paciente": paciente,
            "ventas": paciente.ventas.select_related("sede", "asesor")[:20],
            "ordenes": paciente.ordenes.select_related("sede")[:20],
            "devoluciones": paciente.devoluciones.all()[:20],
        },
    )


@require_POST
@login_required
def crear_rapido(request):
    """Crea un paciente desde el modal del formulario de ventas y lo devuelve en JSON."""
    cedula = request.POST.get("cedula", "").strip()
    nombre = request.POST.get("nombre", "").strip()
    if not cedula or not nombre:
        return JsonResponse({"error": "Cédula y nombre son obligatorios."}, status=400)
    existente = Paciente.objects.filter(cedula=cedula).first()
    if existente:
        return JsonResponse({
            "id": existente.pk,
            "cedula": existente.cedula,
            "nombre": existente.nombre_completo,
            "celular": existente.celular,
            "existente": True,
        })
    sede = sede_activa(request)
    if not sede:
        sede = Sede.objects.filter(activa=True).first()
    paciente = Paciente.objects.create(
        cedula=cedula,
        nombre=nombre,
        apellido=request.POST.get("apellido", "").strip(),
        celular=request.POST.get("celular", "").strip(),
        sede=sede,
        creado_por=request.user,
    )
    return JsonResponse({
        "id": paciente.pk,
        "cedula": paciente.cedula,
        "nombre": paciente.nombre_completo,
        "celular": paciente.celular,
        "existente": False,
    })


@login_required
def buscar(request):
    """Endpoint para autocompletar por cédula en la orden rápida de laboratorio."""
    q = request.GET.get("q", "").strip()
    qs = Paciente.objects.filter(Q(cedula__icontains=q) | Q(nombre__icontains=q))[:8]
    data = [
        {
            "id": p.pk,
            "cedula": p.cedula,
            "nombre": p.nombre_completo,
            "celular": p.celular,
        }
        for p in qs
    ]
    return JsonResponse({"results": data})
