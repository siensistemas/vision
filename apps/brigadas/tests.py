from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.core.models import Profile, Role, Sede
from apps.pacientes.models import Paciente

from .models import Brigada


class BrigadaTests(TestCase):
    def setUp(self):
        self.sede = Sede.objects.create(nombre="Sabaneta", codigo="sabaneta")
        self.user = User.objects.create_user("adminb", "a@x.com", "Clave12345!")
        profile, _ = Profile.objects.get_or_create(user=self.user)
        profile.role = Role.ADMIN
        profile.sede = self.sede
        profile.todas_sedes = True
        profile.save()
        self.client.force_login(self.user)
        session = self.client.session
        session["sede_activa"] = str(self.sede.pk)
        session.save()

    def test_crear_y_ver_brigada(self):
        resp = self.client.post(
            reverse("brigadas:crear"),
            {
                "nombre": "Brigada Empresa X",
                "tipo": "EMPRESA",
                "sede": self.sede.pk,
                "responsable": self.user.pk,
                "fecha": "2026-12-08",
                "hora_inicio": "08:00",
                "lugar": "Empresa X",
                "direccion": "Calle 1",
                "ciudad": "Medellín",
                "estado": "PROGRAMADA",
                "meta_ventas": "1000000",
                "observaciones": "Prueba",
            },
        )
        self.assertEqual(resp.status_code, 302)
        brigada = Brigada.objects.get(nombre="Brigada Empresa X")
        detalle = self.client.get(reverse("brigadas:detalle", args=[brigada.pk]))
        self.assertContains(detalle, "Brigada Empresa X")
        self.assertContains(detalle, "Nueva venta en brigada")

    def test_lista_brigadas(self):
        Brigada.objects.create(nombre="Brigada 1", sede=self.sede)
        resp = self.client.get(reverse("brigadas:lista"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Brigada 1")

    def test_venta_asociada_a_brigada(self):
        brigada = Brigada.objects.create(nombre="Brigada Venta", sede=self.sede)
        resp = self.client.post(
            reverse("ventas:crear"),
            {
                "brigada": brigada.pk,
                "cliente_cedula": "9001",
                "cliente_nombre": "Paciente",
                "cliente_apellido": "Brigada",
                "cliente_celular": "3000000",
                "asesor": self.user.pk,
                "fecha": "2026-12-08 10:00",
                "consulta_monto": "0",
                "consulta_medio": "EFECTIVO",
                "total_venta": "200000",
                "estado": "PAGADA",
                "observaciones": "",
                "pagos-TOTAL_FORMS": "1",
                "pagos-INITIAL_FORMS": "0",
                "pagos-MIN_NUM_FORMS": "0",
                "pagos-MAX_NUM_FORMS": "1000",
                "pagos-0-medio": "EFECTIVO",
                "pagos-0-monto": "200000",
            },
        )
        self.assertEqual(resp.status_code, 302)
        from apps.ventas.models import Venta

        venta = Venta.objects.get()
        self.assertEqual(venta.brigada_id, brigada.pk)
        detalle = self.client.get(reverse("brigadas:detalle", args=[brigada.pk]))
        self.assertContains(detalle, "$ 200.000")
