from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import Sede
from apps.laboratorio.models import EstadoOrden, OrdenLaboratorio
from apps.pacientes.models import Paciente


class EstadoDevolucion(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    EN_LABORATORIO = "EN_LABORATORIO", "En laboratorio"
    RESUELTA = "RESUELTA", "Resuelta"
    RECHAZADA = "RECHAZADA", "Rechazada"


class MotivoDevolucion(models.TextChoices):
    FABRICACION = "FABRICACION", "Falla de fabricación"
    GRADUACION = "GRADUACION", "Graduación incorrecta"
    AJUSTE = "AJUSTE", "Talla / ajuste"
    TRANSPORTE = "TRANSPORTE", "Daño en transporte"
    OTRO = "OTRO", "Otro"


class Devolucion(models.Model):
    numero = models.CharField(max_length=30, unique=True, editable=False)
    sede = models.ForeignKey(Sede, on_delete=models.PROTECT, related_name="devoluciones")
    orden = models.ForeignKey(
        OrdenLaboratorio,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="devoluciones",
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.SET_NULL, null=True, blank=True, related_name="devoluciones"
    )
    motivo = models.CharField(max_length=25, choices=MotivoDevolucion.choices)
    descripcion = models.TextField()
    estado = models.CharField(
        max_length=20, choices=EstadoDevolucion.choices, default=EstadoDevolucion.PENDIENTE
    )
    fecha_reporte = models.DateTimeField(default=timezone.now)
    fecha_envio_lab = models.DateTimeField(null=True, blank=True)
    fecha_resolucion = models.DateTimeField(null=True, blank=True)
    notas = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-fecha_reporte", "-id"]
        verbose_name = "Devolución por garantía"
        verbose_name_plural = "Devoluciones por garantía"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._estado_anterior = self.estado if self.pk else EstadoDevolucion.PENDIENTE

    def __str__(self):
        return f"{self.numero} · {self.get_motivo_display()}"

    def save(self, *args, **kwargs):
        if not self.numero:
            prefijo = f"DV-{timezone.localdate():%Y%m%d}"
            ultimo = Devolucion.objects.filter(numero__startswith=prefijo).order_by("-numero").first()
            consecutivo = 1
            if ultimo:
                try:
                    consecutivo = int(ultimo.numero.rsplit("-", 1)[-1]) + 1
                except ValueError:
                    consecutivo = Devolucion.objects.count() + 1
            self.numero = f"{prefijo}-{consecutivo:04d}"

        if self.estado == EstadoDevolucion.EN_LABORATORIO and self._estado_anterior != EstadoDevolucion.EN_LABORATORIO:
            if not self.fecha_envio_lab:
                self.fecha_envio_lab = timezone.now()
            if self.orden_id and self.orden:
                self.orden.cambiar_estado(
                    EstadoOrden.GARANTIA_LABORATORIO,
                    usuario=self.creado_por,
                    nota=f"Garantía {self.numero}: {self.descripcion}",
                    sede=self.sede,
                )
        if self.estado == EstadoDevolucion.RESUELTA and not self.fecha_resolucion:
            self.fecha_resolucion = timezone.now()

        super().save(*args, **kwargs)
        self._estado_anterior = self.estado
