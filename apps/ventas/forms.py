from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.core.forms import BootstrapFormMixin

from .models import PagoVenta, Venta


class VentaForm(BootstrapFormMixin, forms.ModelForm):
    """Datos de la venta.

    El cliente se digita en el mismo formulario. Si ya existe, se busca con F7
    y se oculta su id en ``paciente``; si no, se crea al guardar con los datos
    escritos en ``cliente_*``.
    """

    cliente_cedula = forms.CharField(
        max_length=30, required=False, label="Cédula del cliente"
    )
    cliente_nombre = forms.CharField(max_length=100, required=False, label="Nombre")
    cliente_apellido = forms.CharField(max_length=100, required=False, label="Apellido")
    cliente_celular = forms.CharField(max_length=30, required=False, label="Celular")

    class Meta:
        model = Venta
        fields = [
            "paciente",
            "brigada",
            "asesor",
            "fecha",
            "consulta_monto",
            "consulta_medio",
            "total_venta",
            "estado",
            "observaciones",
        ]
        widgets = {
            "paciente": forms.HiddenInput(),
            "fecha": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "consulta_monto": forms.NumberInput(
                attrs={"min": "0", "step": "1", "placeholder": "0"}
            ),
            "total_venta": forms.NumberInput(
                attrs={"min": "0", "step": "1", "placeholder": "0"}
            ),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "paciente": "Cliente",
            "brigada": "Brigada (opcional)",
            "consulta_monto": "Valor del abono (consulta)",
            "consulta_medio": "Medio de pago de la consulta",
            "total_venta": "Valor Venta",
        }

    def __init__(self, *args, sede=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.brigadas.models import Brigada

        qs = Brigada.objects.exclude(estado="CANCELADA").order_by("-fecha", "nombre")
        if sede:
            qs = qs.filter(sede=sede)
        self.fields["brigada"].queryset = qs
        self.fields["brigada"].required = False
        paciente = self.instance.paciente if self.instance and self.instance.pk else None
        if not self.data and paciente:
            self.fields["cliente_cedula"].initial = paciente.cedula
            self.fields["cliente_nombre"].initial = paciente.nombre
            self.fields["cliente_apellido"].initial = paciente.apellido
            self.fields["cliente_celular"].initial = paciente.celular

        # El input datetime-local exige ISO; Django renderiza el default con formato local.
        valor = self.initial.get("fecha")
        if valor is None:
            valor = self.fields["fecha"].initial
        if valor is None and self.instance.pk:
            valor = self.instance.fecha
        if callable(valor):
            valor = valor()
        if isinstance(valor, str):
            valor = parse_datetime(valor)
        if valor:
            if timezone.is_aware(valor):
                valor = timezone.localtime(valor)
            self.initial["fecha"] = valor.strftime("%Y-%m-%dT%H:%M")

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("paciente"):
            cedula = (cleaned.get("cliente_cedula") or "").strip()
            nombre = (cleaned.get("cliente_nombre") or "").strip()
            if not cedula or not nombre:
                raise ValidationError(
                    "Escribe la cédula y el nombre del cliente, o presiona F7 para buscar uno registrado."
                )
            cleaned["cliente_cedula"] = cedula
            cleaned["cliente_nombre"] = nombre
        return cleaned


class PagoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PagoVenta
        fields = ["medio", "monto"]
        labels = {"medio": "Forma de pago", "monto": "Valor"}
        widgets = {"monto": forms.NumberInput(attrs={"min": "0", "step": "1", "placeholder": "0"})}


PagoFormSet = inlineformset_factory(
    Venta,
    PagoVenta,
    form=PagoForm,
    fields=["medio", "monto"],
    extra=3,
    can_delete=True,
)
