from django.contrib import admin

from .models import Devolucion


@admin.register(Devolucion)
class DevolucionAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "fecha_reporte",
        "sede",
        "paciente",
        "orden",
        "motivo",
        "estado",
    )
    list_filter = ("sede", "estado", "motivo")
    search_fields = ("numero", "descripcion", "paciente__cedula")
    date_hierarchy = "fecha_reporte"
