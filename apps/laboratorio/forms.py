from django import forms

from apps.core.forms import BootstrapFormMixin

from .models import EstadoOrden, OrdenLaboratorio, TIPO_PRODUCTO


class OrdenForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = OrdenLaboratorio
        fields = [
            "sede",
            "paciente",
            "venta",
            "asesor",
            "tipo_producto",
            "detalle",
            "numero_orden_laboratorio",
            "observaciones",
        ]


class OrdenRapidaForm(BootstrapFormMixin, forms.Form):
    """Digita la cédula y genera la orden de laboratorio de gafas."""

    cedula = forms.CharField(max_length=30, label="Cédula del paciente")
    nombre = forms.CharField(max_length=100, required=False, label="Nombre (si es nuevo)")
    apellido = forms.CharField(max_length=100, required=False)
    celular = forms.CharField(max_length=30, required=False)
    sede = forms.ModelChoiceField(queryset=None, label="Sede")
    tipo_producto = forms.ChoiceField(choices=TIPO_PRODUCTO, initial="GAFAS")
    detalle = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Detalle / graduación")
    numero_orden_laboratorio = forms.CharField(max_length=50, required=False)
    observaciones = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)

    def __init__(self, *args, sedes=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.core.models import Sede

        self.fields["sede"].queryset = sedes if sedes is not None else Sede.objects.filter(activa=True)
        self.fields["cedula"].widget.attrs.update(
            {"autocomplete": "off", "placeholder": "Ej. 1037625226"}
        )


class CambioEstadoForm(BootstrapFormMixin, forms.Form):
    estado = forms.ChoiceField(choices=EstadoOrden.choices)
    sede_destino = forms.ModelChoiceField(queryset=None, required=False, label="Sede destino")
    fecha_llamada_programada = forms.DateTimeField(
        required=False,
        label="Fecha programada de llamada",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    nota = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)

    def __init__(self, *args, sedes=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.core.models import Sede

        self.fields["sede_destino"].queryset = (
            sedes if sedes is not None else Sede.objects.filter(activa=True)
        )
