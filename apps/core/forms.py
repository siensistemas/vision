from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Profile, Sede


class BootstrapFormMixin:
    """Aplica clases de Bootstrap a todos los campos automáticamente."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs.setdefault("class", css)


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    sede = forms.ModelChoiceField(
        queryset=Sede.objects.filter(activa=True), label="Sede", required=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["placeholder"] = "Usuario"
        self.fields["password"].widget.attrs["placeholder"] = "Contraseña"
        self.fields["sede"].widget.attrs["placeholder"] = "Seleccione su sede"


class PerfilForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["sede", "role", "telefono"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        profile = getattr(user, "profile", None) if user else None
        if user and not (user.is_superuser or (profile and profile.role == "ADMIN")):
            self.fields.pop("role", None)
