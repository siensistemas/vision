from django.contrib import admin

from .models import Paciente


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ("cedula", "nombre", "apellido", "celular", "sede", "creado_en")
    list_filter = ("sede",)
    search_fields = ("cedula", "nombre", "apellido", "celular")
