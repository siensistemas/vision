from django import forms

from apps.core.forms import BootstrapFormMixin

from .models import Paciente


class PacienteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Paciente
        fields = [
            "tipo_documento",
            "cedula",
            "nombre",
            "apellido",
            "celular",
            "email",
            "direccion",
            "fecha_nacimiento",
            "sede",
            "observaciones",
        ]
        widgets = {"fecha_nacimiento": forms.DateInput(attrs={"type": "date"})}
