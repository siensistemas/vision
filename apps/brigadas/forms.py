from django import forms

from apps.core.forms import BootstrapFormMixin

from .models import Brigada, BrigadaAtencion


class BrigadaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Brigada
        fields = [
            "nombre",
            "tipo",
            "sede",
            "responsable",
            "fecha",
            "hora_inicio",
            "lugar",
            "direccion",
            "ciudad",
            "estado",
            "meta_ventas",
            "observaciones",
        ]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
            "meta_ventas": forms.NumberInput(attrs={"min": "0", "step": "1"}),
        }
        labels = {
            "lugar": "Lugar / empresa",
            "meta_ventas": "Meta de ventas ($)",
        }


class BrigadaAtencionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = BrigadaAtencion
        fields = ["paciente", "observacion"]
        labels = {"observacion": "Observación"}
