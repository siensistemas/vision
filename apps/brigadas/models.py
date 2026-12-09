from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import Sede
from apps.pacientes.models import Paciente


class EstadoBrigada(models.TextChoices):
    PROGRAMADA = "PROGRAMADA", "Programada"
    EN_CURSO = "EN_CURSO", "En curso"
    FINALIZADA = "FINALIZADA", "Finalizada"
    CANCELADA = "CANCELADA", "Cancelada"


class TipoBrigada(models.TextChoices):
    EMPRESA = "EMPRESA", "Empresa"
    COLEGIO = "COLEGIO", "Colegio"
    COMUNIDAD = "COMUNIDAD", "Comunidad"
    EVENTO = "EVENTO", "Evento"
    OTRO = "OTRO", "Otro"


class Brigada(models.Model):
    nombre = models.CharField(max_length=150)
    tipo = models.CharField(max_length=20, choices=TipoBrigada.choices, default=TipoBrigada.EMPRESA)
    sede = models.ForeignKey(Sede, on_delete=models.PROTECT, related_name="brigadas")
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="brigadas_responsable",
    )
    fecha = models.DateField(default=timezone.localdate)
    hora_inicio = models.TimeField(null=True, blank=True)
    lugar = models.CharField(max_length=200, blank=True, verbose_name="Lugar / empresa")
    direccion = models.CharField(max_length=200, blank=True)
    ciudad = models.CharField(max_length=100, blank=True)
    estado = models.CharField(max_length=15, choices=EstadoBrigada.choices, default=EstadoBrigada.PROGRAMADA)
    meta_ventas = models.DecimalField(max_digits=14, decimal_places=0, default=0)
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="brigadas_creadas",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Brigada"
        verbose_name_plural = "Brigadas"

    def __str__(self):
        return f"{self.nombre} ({self.fecha:%d/%m/%Y})"

    @property
    def total_ventas(self):
        return sum((v.total_general or 0) for v in self.ventas.all())

    @property
    def total_pagado(self):
        return sum((v.total_pagado or 0) for v in self.ventas.all())

    @property
    def total_pendiente(self):
        return sum((v.saldo_pendiente or 0) for v in self.ventas.all())

    @property
    def cantidad_ventas(self):
        return self.ventas.count()


class BrigadaAtencion(models.Model):
    """Registro de paciente atendido en la brigada."""
    brigada = models.ForeignKey(Brigada, on_delete=models.CASCADE, related_name="atenciones")
    paciente = models.ForeignKey(Paciente, on_delete=models.PROTECT, related_name="atenciones_brigada")
    fecha = models.DateTimeField(default=timezone.now)
    observacion = models.CharField(max_length=255, blank=True)
    atendido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Atención en brigada"
        verbose_name_plural = "Atenciones en brigada"
        unique_together = ("brigada", "paciente")

    def __str__(self):
        return f"{self.paciente} en {self.brigada}"
