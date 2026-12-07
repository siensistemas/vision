from datetime import timedelta

from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce, TruncDate, TruncMonth
from django.shortcuts import render
from django.utils import timezone

from apps.core.decorators import gerente_required
from apps.core.utils import filtrar_por_sede
from apps.devoluciones.models import Devolucion, MotivoDevolucion
from apps.laboratorio.models import EstadoOrden, OrdenLaboratorio
from apps.ventas.models import MEDIOS_PAGO, Venta


def valor_cero():
    return Value(0, output_field=DecimalField(max_digits=14, decimal_places=0))


def _rango(request):
    hoy = timezone.localdate()
    desde = request.GET.get("desde") or (hoy - timedelta(days=29)).isoformat()
    hasta = request.GET.get("hasta") or hoy.isoformat()
    return desde, hasta


@gerente_required
def index(request):
    desde, hasta = _rango(request)

    ventas = filtrar_por_sede(Venta.objects.all(), request).filter(
        fecha__date__range=(desde, hasta)
    )
    ordenes = filtrar_por_sede(OrdenLaboratorio.objects.all(), request).filter(
        fecha_creacion__date__range=(desde, hasta)
    )
    devoluciones = filtrar_por_sede(Devolucion.objects.all(), request).filter(
        fecha_reporte__date__range=(desde, hasta)
    )

    totales = ventas.aggregate(
        venta=Coalesce(Sum("total_venta"), valor_cero()),
        consulta=Coalesce(Sum("consulta_monto"), valor_cero()),
        abono=Coalesce(Sum("abono_monto"), valor_cero()),
        n=Count("id"),
    )
    totales["general"] = totales["venta"] + totales["consulta"]

    por_sede = list(
        Venta.objects.filter(fecha__date__range=(desde, hasta))
        .values("sede__nombre")
        .annotate(
            total=Coalesce(Sum("total_venta"), valor_cero()),
            consulta=Coalesce(Sum("consulta_monto"), valor_cero()),
            n=Count("id"),
        )
        .order_by("-total")
    )
    por_medio = [
        {
            "label": dict(MEDIOS_PAGO).get(row["medio_pago"], row["medio_pago"]),
            "total": float(row["total"] or 0),
            "n": row["n"],
        }
        for row in ventas.values("medio_pago")
        .annotate(total=Sum("total_venta"), n=Count("id"))
        .order_by("-total")
    ]
    por_asesor = list(
        ventas.exclude(asesor__isnull=True)
        .values("asesor__username")
        .annotate(total=Sum("total_venta"), n=Count("id"))
        .order_by("-total")[:10]
    )
    por_dia = [
        {
            "dia": row["dia"].isoformat() if row["dia"] else "",
            "total": float(row["total"] or 0),
        }
        for row in ventas.annotate(dia=TruncDate("fecha"))
        .values("dia")
        .annotate(total=Sum("total_venta"))
        .order_by("dia")
    ]
    por_mes = [
        {
            "mes": row["mes"].strftime("%Y-%m") if row["mes"] else "",
            "total": float(row["total"] or 0),
        }
        for row in ventas.annotate(mes=TruncMonth("fecha"))
        .values("mes")
        .annotate(total=Sum("total_venta"))
        .order_by("mes")
    ]
    pipeline = [
        {
            "label": EstadoOrden(row["estado"]).label,
            "n": row["n"],
        }
        for row in ordenes.values("estado").annotate(n=Count("id")).order_by("-n")
    ]
    devoluciones_motivo = [
        {
            "label": dict(MotivoDevolucion.choices).get(row["motivo"], row["motivo"]),
            "n": row["n"],
        }
        for row in devoluciones.values("motivo").annotate(n=Count("id")).order_by("-n")
    ]

    context = {
        "desde": desde,
        "hasta": hasta,
        "totales": totales,
        "por_sede": por_sede,
        "por_medio": por_medio,
        "por_asesor": por_asesor,
        "por_dia": por_dia,
        "por_mes": por_mes,
        "pipeline": pipeline,
        "devoluciones_motivo": devoluciones_motivo,
        "kpi_ordenes": ordenes.count(),
        "kpi_devoluciones": devoluciones.count(),
    }
    return render(request, "reportes/index.html", context)
