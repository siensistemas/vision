from django.contrib import admin

from .models import PagoVenta, Venta


class PagoInline(admin.TabularInline):
    model = PagoVenta
    extra = 0


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "fecha",
        "sede",
        "paciente",
        "consulta_monto",
        "total_venta",
        "medio_pago",
        "estado",
    )
    list_filter = ("sede", "estado", "medio_pago", "consulta_medio")
    search_fields = ("numero", "paciente__cedula", "paciente__nombre")
    date_hierarchy = "fecha"
    inlines = (PagoInline,)


@admin.register(PagoVenta)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("venta", "medio", "monto", "tipo", "fecha")
    list_filter = ("medio", "tipo")
