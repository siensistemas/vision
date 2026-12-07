from django import forms

from apps.core.forms import BootstrapFormMixin

from .models import Devolucion


class DevolucionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Devolucion
        fields = [
            "sede",
            "orden",
            "paciente",
            "motivo",
            "descripcion",
            "estado",
            "notas",
        ]
