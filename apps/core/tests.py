from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.core.models import Profile, Role, Sede
from apps.devoluciones.models import Devolucion
from apps.laboratorio.models import EstadoOrden, OrdenLaboratorio
from apps.pacientes.models import Paciente
from apps.ventas.models import Venta


class CrmSmokeTests(TestCase):
    def setUp(self):
        self.sede = Sede.objects.create(nombre="Sabaneta", codigo="sabaneta")
        self.user = User.objects.create_user("tester", "t@example.com", "pass12345")
        perfil, _ = Profile.objects.get_or_create(user=self.user)
        perfil.sede = self.sede
        perfil.role = Role.ADMIN
        perfil.save()
        self.client.force_login(self.user)
        self.paciente = Paciente.objects.create(
            cedula="123456", nombre="Ana", apellido="Pérez", sede=self.sede
        )

    def test_login_requerido(self):
        self.client.logout()
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_paginas_principales(self):
        for nombre in [
            "core:dashboard",
            "pacientes:lista",
            "ventas:lista",
            "laboratorio:lista",
            "devoluciones:lista",
            "reportes:index",
        ]:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_totales_venta(self):
        venta = Venta.objects.create(
            sede=self.sede,
            paciente=self.paciente,
            consulta_monto=50000,
            total_venta=450000,
            abono_monto=100000,
        )
        self.assertTrue(venta.numero.startswith("VT-"))
        self.assertEqual(venta.total_general, 500000)
        self.assertEqual(venta.saldo_pendiente, 400000)

    def test_pipeline_y_garantia(self):
        orden = OrdenLaboratorio.objects.create(
            sede=self.sede, paciente=self.paciente, detalle="Gafas"
        )
        orden.cambiar_estado(EstadoOrden.LLEGO_SEDE, usuario=self.user, nota="Listo")
        self.assertEqual(orden.estado, EstadoOrden.LLEGO_SEDE)
        self.assertEqual(orden.eventos.count(), 1)
        self.assertIsNotNone(orden.fecha_llegada)

        Devolucion.objects.create(
            sede=self.sede,
            orden=orden,
            paciente=self.paciente,
            motivo="GRADUACION",
            descripcion="Graduación incorrecta",
            estado="EN_LABORATORIO",
        )
        orden.refresh_from_db()
        self.assertEqual(orden.estado, EstadoOrden.GARANTIA_LABORATORIO)


class AccesoPorSedeTests(TestCase):
    def setUp(self):
        self.sabaneta = Sede.objects.create(nombre="Sabaneta", codigo="sabaneta")
        self.andes = Sede.objects.create(nombre="Andes", codigo="andes")
        self.user = User.objects.create_user("joha", "j@example.com", "Clave12345!")
        perfil, _ = Profile.objects.get_or_create(user=self.user)
        perfil.sede = self.andes
        perfil.sedes.add(self.andes)
        perfil.save()

    def test_login_rechaza_sede_no_autorizada(self):
        response = self.client.post(
            reverse("core:login"),
            {
                "username": "joha",
                "password": "Clave12345!",
                "sede": self.sabaneta.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no está registrado en la sede seleccionada")
        self.assertEqual(self.client.get(reverse("core:dashboard")).status_code, 302)

    def test_login_con_sede_autorizada(self):
        response = self.client.post(
            reverse("core:login"),
            {"username": "joha", "password": "Clave12345!", "sede": self.andes.pk},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session["sede_activa"], str(self.andes.pk))
        self.assertEqual(self.client.get(reverse("core:dashboard")).status_code, 200)


class VentasMultiPagoTests(TestCase):
    def setUp(self):
        self.sede = Sede.objects.create(nombre="Sabaneta", codigo="sabaneta")
        self.user = User.objects.create_user("asesor", "a@example.com", "Clave12345!")
        perfil, _ = Profile.objects.get_or_create(user=self.user)
        perfil.sede = self.sede
        perfil.role = Role.ADMIN
        perfil.todas_sedes = True
        perfil.save()
        self.client.force_login(self.user)

    def datos(self, **cambios):
        datos = {
            "cliente_cedula": "999001",
            "cliente_nombre": "Nuevo",
            "cliente_apellido": "Cliente",
            "cliente_celular": "3001234567",
            "asesor": self.user.pk,
            "fecha": "2026-11-28 10:00",
            "consulta_monto": "50000",
            "consulta_medio": "TRANSFERENCIA",
            "total_venta": "450000",
            "estado": "PAGADA",
            "observaciones": "",
            "pagos-TOTAL_FORMS": "2",
            "pagos-INITIAL_FORMS": "0",
            "pagos-MIN_NUM_FORMS": "0",
            "pagos-MAX_NUM_FORMS": "1000",
            "pagos-0-medio": "EFECTIVO",
            "pagos-0-monto": "100000",
            "pagos-1-medio": "TARJETA_CREDITO",
            "pagos-1-monto": "150000",
        }
        datos.update(cambios)
        return datos

    def test_formulario_nuevo_diseno(self):
        response = self.client.get(reverse("ventas:crear"))
        self.assertNotContains(response, "id_sede")
        self.assertNotContains(response, "consulta_es_abono")
        self.assertNotContains(response, "consulta_abono_medio")
        self.assertContains(response, "id_cliente_cedula")
        self.assertContains(response, "btn-buscar-cliente")
        self.assertContains(response, "id_pagos-TOTAL_FORMS")
        self.assertContains(response, self.sede.nombre)

    def test_campo_valor_venta_antes_de_formas_de_pago(self):
        response = self.client.get(reverse("ventas:crear"))
        contenido = response.content.decode()
        self.assertContains(response, "Valor Venta")
        self.assertIn("id_total_venta", contenido)
        self.assertLess(contenido.index("id_total_venta"), contenido.index("id_pagos-TOTAL_FORMS"))

    def test_abono_mas_venta_concuerda_con_formas_de_pago(self):
        self.client.post(reverse("ventas:crear"), self.datos())
        venta = Venta.objects.get()
        self.assertEqual(venta.consulta_monto, 50000)
        self.assertEqual(venta.total_venta, 450000)
        self.assertEqual(venta.total_general, 500000)
        self.assertEqual(venta.total_pagado, 250000)
        self.assertEqual(venta.saldo_pendiente, 250000)
        self.assertEqual(venta.sobrante, 0)
        detalle = self.client.get(reverse("ventas:detalle", args=[venta.pk]))
        self.assertContains(detalle, "Valor Venta")
        self.assertContains(detalle, "Abono + Venta")
        self.assertContains(detalle, "Faltan $ 250.000")

    def test_pago_mayor_al_total_muestra_sobrante(self):
        self.client.post(
            reverse("ventas:crear"), self.datos(**{"pagos-1-monto": "600000"})
        )
        venta = Venta.objects.get()
        self.assertEqual(venta.total_general, 500000)
        self.assertEqual(venta.total_pagado, 700000)
        self.assertEqual(venta.saldo_pendiente, 0)
        self.assertEqual(venta.sobrante, 200000)
        detalle = self.client.get(reverse("ventas:detalle", args=[venta.pk]))
        self.assertContains(detalle, "$ 200.000")

    def test_cliente_inline_y_pago_parcial_muestra_pendiente(self):
        response = self.client.post(reverse("ventas:crear"), self.datos())
        self.assertEqual(response.status_code, 302)
        venta = Venta.objects.get()
        self.assertEqual(venta.sede, self.sede)
        self.assertEqual(venta.paciente.cedula, "999001")
        self.assertEqual(venta.total_pagado, 250000)
        self.assertEqual(venta.saldo_pendiente, 250000)
        self.assertEqual(venta.estado, "ABONADA")
        self.assertEqual(venta.pago_display, "Múltiple (2 formas)")
        detalle = self.client.get(reverse("ventas:detalle", args=[venta.pk]))
        self.assertContains(detalle, "Saldo pendiente")
        self.assertContains(detalle, "Múltiple (2 formas)")
        csv = self.client.get(reverse("ventas:exportar"))
        self.assertContains(csv, "Pendiente")
        self.assertNotContains(csv, "Consulta abono medio")

    def test_pago_total_cierra_la_venta(self):
        response = self.client.post(
            reverse("ventas:crear"), self.datos(**{"pagos-1-monto": "400000"})
        )
        self.assertEqual(response.status_code, 302)
        venta = Venta.objects.get()
        self.assertEqual(venta.total_pagado, 500000)
        self.assertEqual(venta.saldo_pendiente, 0)
        self.assertEqual(venta.estado, "PAGADA")

    def test_busqueda_f7_y_creacion_rapida(self):
        Paciente.objects.create(cedula="123456", nombre="Ana", apellido="Pérez")
        busqueda = self.client.get(reverse("pacientes:buscar"), {"q": "123456"})
        self.assertEqual(busqueda.status_code, 200)
        self.assertEqual(busqueda.json()["results"][0]["cedula"], "123456")

        creacion = self.client.post(
            reverse("pacientes:crear_rapido"),
            {"cedula": "777888", "nombre": "Luis", "apellido": "Gómez"},
        )
        self.assertEqual(creacion.status_code, 200)
        self.assertTrue(Paciente.objects.filter(cedula="777888").exists())
        self.assertEqual(creacion.json()["nombre"], "Luis Gómez")

    def test_totales_por_metodo_respetan_filtros(self):
        self.client.post(reverse("ventas:crear"), self.datos())
        self.client.post(
            reverse("ventas:crear"),
            self.datos(
                **{
                    "cliente_cedula": "999002",
                    "cliente_nombre": "Segundo",
                    "pagos-TOTAL_FORMS": "1",
                    "pagos-0-medio": "TRANSFERENCIA",
                    "pagos-0-monto": "300000",
                }
            ),
        )

        lista = self.client.get(reverse("ventas:lista"))
        self.assertContains(lista, "Totales por método de pago")
        self.assertContains(lista, "$ 100.000")
        self.assertContains(lista, "$ 150.000")
        self.assertContains(lista, "$ 300.000")

        filtrada = self.client.get(reverse("ventas:lista"), {"medio": "TRANSFERENCIA"})
        self.assertContains(filtrada, "$ 300.000")
        self.assertContains(filtrada, "Transferencia")
        self.assertNotContains(filtrada, "$ 150.000")
        self.assertNotContains(filtrada, "$ 100.000")

    def test_filtro_metodo_incluye_pago_secundario(self):
        self.client.post(
            reverse("ventas:crear"),
            self.datos(
                **{
                    "cliente_cedula": "999003",
                    "cliente_nombre": "Mixto",
                    "pagos-1-medio": "TRANSFERENCIA",
                    "pagos-1-monto": "50000",
                }
            ),
        )
        filtrada = self.client.get(reverse("ventas:lista"), {"medio": "TRANSFERENCIA"})
        self.assertContains(filtrada, "Mixto Cliente")
        self.assertContains(filtrada, "$ 50.000")
