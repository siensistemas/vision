from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from apps.core.models import Profile, Role, Sede

SEDES = [
    ("Sabaneta", "sabaneta"),
    ("Andes", "andes"),
    ("Yarumal", "yarumal"),
    ("Sede 4", "sede-4"),
    ("Empresarial", "empresarial"),
]

# usuario, clave, nombre, rol, sedes autorizadas, todas las sedes, superusuario
USUARIOS = [
    ("admin", "Admin123!", "Administrador", Role.ADMIN, SEDES, True, True),
    ("gerente", "Gerente123!", "Gerente General", Role.GERENTE, SEDES, True, False),
    ("joha", "Asesor123!", "Joha", Role.ASESOR, [("Andes", "andes")], False, False),
    ("christo", "Asesor123!", "Christo", Role.ASESOR, [("Yarumal", "yarumal")], False, False),
    ("viviana", "Asesor123!", "Viviana", Role.ASESOR, [("Sede 4", "sede-4")], False, False),
    ("laboratorio", "Lab123!", "Laboratorio", Role.LABORATORIO, [("Empresarial", "empresarial")], False, False),
]


class Command(BaseCommand):
    help = "Crea las sedes y los usuarios iniciales del CRM."

    def handle(self, *args, **options):
        sedes = {}
        for nombre, codigo in SEDES:
            sede, _ = Sede.objects.get_or_create(
                codigo=codigo, defaults={"nombre": nombre}
            )
            sedes[nombre] = sede
            self.stdout.write(f"  Sede: {sede.nombre}")

        for username, password, nombre, role, sedes_usuario, todas, superuser in USUARIOS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": nombre,
                    "is_staff": superuser or role in (Role.ADMIN, Role.GERENTE),
                    "is_superuser": superuser,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = role
            profile.todas_sedes = todas
            profile.sede = sedes[sedes_usuario[0][0]]
            profile.save()
            profile.sedes.set([sedes[n] for n, _ in sedes_usuario])
            self.stdout.write(f"  Usuario: {username} / {password} ({role})")

        self.stdout.write(self.style.SUCCESS("Datos iniciales listos."))
