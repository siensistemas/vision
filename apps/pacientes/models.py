from django.conf import settings
from django.db import models

from apps.core.models import Sede


class TipoDocumento(models.TextChoices):
    CC = "CC", "Cédula de ciudadanía"
    TI = "TI", "Tarjeta de identidad"
    CE = "CE", "Cédula de extranjería"
    PAS = "PAS", "Pasaporte"
    NIT = "NIT", "NIT"


class Paciente(models.Model):
    tipo_documento = models.CharField(
        max_length=5, choices=TipoDocumento.choices, default=TipoDocumento.CC
    )
    cedula = models.CharField(max_length=30, unique=True, verbose_name="Cédula / documento")
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100, blank=True)
    celular = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    observaciones = models.TextField(blank=True)
    sede = models.ForeignKey(
        Sede, on_delete=models.SET_NULL, null=True, blank=True, related_name="pacientes"
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre", "apellido"]
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"

    def __str__(self):
        return f"{self.nombre_completo} · {self.cedula}"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}".strip()

    @property
    def edad(self):
        if not self.fecha_nacimiento:
            return None
        from django.utils import timezone

        hoy = timezone.localdate()
        return (
            hoy.year
            - self.fecha_nacimiento.year
            - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
        )
