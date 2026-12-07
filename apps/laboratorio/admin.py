from django.contrib import admin

from .models import EventoOrden, OrdenLaboratorio


class EventoInline(admin.TabularInline):
    model = EventoOrden
    extra = 0
    readonly_fields = ("fecha",)


@admin.register(OrdenLaboratorio)
class OrdenAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "fecha_creacion",
        "sede",
        "paciente",
        "tipo_producto",
        "estado",
        "sede_destino",
    )
    list_filter = ("estado", "sede", "tipo_producto", "sede_destino")
    search_fields = ("numero", "numero_orden_laboratorio", "paciente__cedula", "paciente__nombre")
    date_hierarchy = "fecha_creacion"
    inlines = (EventoInline,)


@admin.register(EventoOrden)
class EventoAdmin(admin.ModelAdmin):
    list_display = ("orden", "estado", "fecha", "usuario", "sede")
    list_filter = ("estado", "sede")
