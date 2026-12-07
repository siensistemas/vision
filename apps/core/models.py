from django.conf import settings
from django.db import models


class Sede(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    codigo = models.SlugField(max_length=30, unique=True)
    direccion = models.CharField(max_length=200, blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Sede"
        verbose_name_plural = "Sedes"

    def __str__(self):
        return self.nombre


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Administrador"
    GERENTE = "GERENTE", "Gerente"
    ASESOR = "ASESOR", "Asesor"
    LABORATORIO = "LABORATORIO", "Laboratorio"


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    sede = models.ForeignKey(
        Sede, on_delete=models.SET_NULL, null=True, blank=True, related_name="usuarios"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ASESOR)
    sedes = models.ManyToManyField(
        Sede, blank=True, related_name="usuarios_autorizados", verbose_name="Sedes autorizadas"
    )
    todas_sedes = models.BooleanField(default=False, verbose_name="Acceso a todas las sedes")
    telefono = models.CharField(max_length=30, blank=True)

    class Meta:
        verbose_name = "Perfil de usuario"
        verbose_name_plural = "Perfiles de usuario"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} · {self.get_role_display()}"

    @property
    def es_admin(self):
        return self.role == Role.ADMIN or self.user.is_superuser

    @property
    def es_gerente(self):
        return self.role in (Role.ADMIN, Role.GERENTE) or self.user.is_superuser

    @property
    def es_laboratorio(self):
        return self.role in (Role.ADMIN, Role.GERENTE, Role.LABORATORIO) or self.user.is_superuser
