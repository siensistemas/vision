from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import Sede
from apps.pacientes.models import Paciente


MEDIOS_PAGO = [
    ("EFECTIVO", "Efectivo"),
    ("TARJETA_CREDITO", "Tarjeta de crédito"),
    ("TARJETA_DEBITO", "Tarjeta débito"),
    ("TRANSFERENCIA", "Transferencia"),
    ("SISTECREDITO", "Sistecrédito"),
    ("BONO", "Bono"),
    ("ADDI", "AdDI"),
    ("OTRO", "Otro medio de pago"),
]


class EstadoVenta(models.TextChoices):
    PAGADA = "PAGADA", "Pagada"
    ABONADA = "ABONADA", "Abonada"
    PENDIENTE = "PENDIENTE", "Pendiente"


class Venta(models.Model):
    numero = models.CharField(max_length=30, unique=True, editable=False)
    sede = models.ForeignKey(Sede, on_delete=models.PROTECT, related_name="ventas")
    brigada = models.ForeignKey(
        "brigadas.Brigada",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ventas",
        verbose_name="Brigada",
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.SET_NULL, null=True, blank=True, related_name="ventas"
    )
    asesor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ventas",
    )
    fecha = models.DateTimeField(default=timezone.now)

    consulta_monto = models.DecimalField(
        max_digits=14, decimal_places=0, default=0, verbose_name="Valor consulta"
    )
    consulta_medio = models.CharField(
        max_length=25, choices=MEDIOS_PAGO, default="EFECTIVO", verbose_name="Medio de pago consulta"
    )
    total_venta = models.DecimalField(
        max_digits=14, decimal_places=0, default=0, verbose_name="Total venta (sin consulta)"
    )
    medio_pago = models.CharField(
        max_length=25, choices=MEDIOS_PAGO, default="EFECTIVO", verbose_name="Medio de pago de la venta"
    )
    abono_monto = models.DecimalField(
        max_digits=14, decimal_places=0, default=0, verbose_name="Valor abonado"
    )
    estado = models.CharField(
        max_length=15, choices=EstadoVenta.choices, default=EstadoVenta.PAGADA
    )
    observaciones = models.TextField(blank=True)

    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ventas_creadas",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"

    def __str__(self):
        return f"{self.numero} · {self.paciente or 'Sin paciente'}"

    def save(self, *args, **kwargs):
        if not self.numero:
            prefijo = f"VT-{timezone.localdate():%Y%m%d}"
            ultimo = Venta.objects.filter(numero__startswith=prefijo).order_by("-numero").first()
            consecutivo = 1
            if ultimo:
                try:
                    consecutivo = int(ultimo.numero.rsplit("-", 1)[-1]) + 1
                except ValueError:
                    consecutivo = Venta.objects.count() + 1
            self.numero = f"{prefijo}-{consecutivo:04d}"
        super().save(*args, **kwargs)

    @property
    def total_general(self):
        return (self.consulta_monto or 0) + (self.total_venta or 0)

    @property
    def total_pagado(self):
        return self.abono_monto or 0

    @property
    def saldo_pendiente(self):
        return max(self.total_general - self.total_pagado, 0)

    @property
    def sobrante(self):
        """Diferencia a favor cuando las formas de pago superan el total a cobrar."""
        return max(self.total_pagado - self.total_general, 0)

    @property
    def esta_pendiente(self):
        return self.saldo_pendiente > 0

    @property
    def consulta_medio_display(self):
        return dict(MEDIOS_PAGO).get(self.consulta_medio, self.consulta_medio)

    @property
    def pago_display(self):
        medios = list(dict.fromkeys(p.medio for p in self.pagos.all()))
        if not medios:
            return dict(MEDIOS_PAGO).get(self.medio_pago, self.medio_pago)
        if len(medios) == 1:
            return dict(MEDIOS_PAGO).get(medios[0], medios[0])
        return f"Múltiple ({len(medios)} formas)"


class PagoVenta(models.Model):
    TIPO_CHOICES = [("CONTADO", "Contado"), ("ABONO", "Abono")]

    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name="pagos")
    medio = models.CharField(max_length=25, choices=MEDIOS_PAGO, default="EFECTIVO")
    monto = models.DecimalField(max_digits=14, decimal_places=0, default=0, verbose_name="Valor")
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default="CONTADO")
    fecha = models.DateTimeField(default=timezone.now)
    nota = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"

    def __str__(self):
        return f"{self.get_tipo_display()} {self.monto} · {self.get_medio_display()}"
