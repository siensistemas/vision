from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import Sede
from apps.pacientes.models import Paciente
from apps.ventas.models import Venta


class EstadoOrden(models.TextChoices):
    EN_SEDE = "EN_SEDE", "En sede / digitada"
    EN_LABORATORIO = "EN_LABORATORIO", "Laboratorio (abanicos)"
    LLEGO_SEDE = "LLEGO_SEDE", "Llegó a sede producto"
    DISTRIBUCION = "DISTRIBUCION", "Distribución"
    ENVIADA_OTRA_SEDE = "ENVIADA_OTRA_SEDE", "Enviada a otra sede"
    GARANTIA_LABORATORIO = "GARANTIA_LABORATORIO", "Devolución a laboratorio"
    PACIENTE_INFORMADO = "PACIENTE_INFORMADO", "Paciente informado"
    ENTREGADA = "ENTREGADA", "Entregada"


PIPELINE = [
    EstadoOrden.EN_SEDE,
    EstadoOrden.EN_LABORATORIO,
    EstadoOrden.LLEGO_SEDE,
    EstadoOrden.DISTRIBUCION,
    EstadoOrden.ENVIADA_OTRA_SEDE,
    EstadoOrden.PACIENTE_INFORMADO,
    EstadoOrden.ENTREGADA,
]

TIPO_PRODUCTO = [
    ("GAFAS", "Gafas"),
    ("LENTES_CONTACTO", "Lentes de contacto"),
    ("OTRO", "Otro producto"),
]


class OrdenLaboratorio(models.Model):
    numero = models.CharField(max_length=30, unique=True, editable=False)
    sede = models.ForeignKey(Sede, on_delete=models.PROTECT, related_name="ordenes")
    paciente = models.ForeignKey(
        Paciente, on_delete=models.PROTECT, related_name="ordenes"
    )
    venta = models.ForeignKey(
        Venta, on_delete=models.SET_NULL, null=True, blank=True, related_name="ordenes"
    )
    asesor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ordenes_laboratorio",
    )
    tipo_producto = models.CharField(max_length=25, choices=TIPO_PRODUCTO, default="GAFAS")
    detalle = models.TextField(verbose_name="Detalle de la orden / graduación")
    numero_orden_laboratorio = models.CharField(
        max_length=50, blank=True, verbose_name="Nº de orden en laboratorio"
    )
    observaciones = models.TextField(blank=True)

    estado = models.CharField(
        max_length=30, choices=EstadoOrden.choices, default=EstadoOrden.EN_SEDE
    )
    fecha_creacion = models.DateTimeField(default=timezone.now)
    fecha_laboratorio = models.DateTimeField(null=True, blank=True)
    fecha_llegada = models.DateTimeField(null=True, blank=True)
    fecha_distribucion = models.DateTimeField(null=True, blank=True)
    fecha_envio = models.DateTimeField(null=True, blank=True)
    sede_destino = models.ForeignKey(
        Sede,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ordenes_recibidas",
    )
    fecha_llamada_programada = models.DateTimeField(null=True, blank=True)
    fecha_llamada_realizada = models.DateTimeField(null=True, blank=True)
    nota_llamada = models.TextField(blank=True)
    fecha_entrega = models.DateTimeField(null=True, blank=True)

    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ordenes_creadas",
    )
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_creacion", "-id"]
        verbose_name = "Orden de laboratorio"
        verbose_name_plural = "Órdenes de laboratorio"

    def __str__(self):
        return f"{self.numero} · {self.paciente.nombre_completo}"

    def save(self, *args, **kwargs):
        if not self.numero:
            prefijo = f"OL-{timezone.localdate():%Y%m%d}"
            ultimo = OrdenLaboratorio.objects.filter(numero__startswith=prefijo).order_by("-numero").first()
            consecutivo = 1
            if ultimo:
                try:
                    consecutivo = int(ultimo.numero.rsplit("-", 1)[-1]) + 1
                except ValueError:
                    consecutivo = OrdenLaboratorio.objects.count() + 1
            self.numero = f"{prefijo}-{consecutivo:04d}"
        super().save(*args, **kwargs)

    def cambiar_estado(self, estado, usuario=None, nota="", sede=None, **campos):
        """Cambia el estado, actualiza la fecha correspondiente y deja evento en el timeline."""
        ahora = timezone.now()
        self.estado = estado
        fechas = {
            EstadoOrden.EN_LABORATORIO: "fecha_laboratorio",
            EstadoOrden.LLEGO_SEDE: "fecha_llegada",
            EstadoOrden.DISTRIBUCION: "fecha_distribucion",
            EstadoOrden.ENVIADA_OTRA_SEDE: "fecha_envio",
            EstadoOrden.ENTREGADA: "fecha_entrega",
            EstadoOrden.PACIENTE_INFORMADO: "fecha_llamada_realizada",
        }
        campo = fechas.get(estado)
        if campo and not getattr(self, campo):
            setattr(self, campo, ahora)
        for clave, valor in campos.items():
            if hasattr(self, clave):
                setattr(self, clave, valor)
        self.save()
        EventoOrden.objects.create(
            orden=self,
            estado=estado,
            nota=nota,
            usuario=usuario,
            sede=sede or self.sede,
        )
        return self


class EventoOrden(models.Model):
    orden = models.ForeignKey(OrdenLaboratorio, on_delete=models.CASCADE, related_name="eventos")
    estado = models.CharField(max_length=30, choices=EstadoOrden.choices)
    fecha = models.DateTimeField(default=timezone.now)
    nota = models.TextField(blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    sede = models.ForeignKey(Sede, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Evento del pipeline"
        verbose_name_plural = "Eventos del pipeline"

    def __str__(self):
        return f"{self.orden.numero} · {self.get_estado_display()}"
