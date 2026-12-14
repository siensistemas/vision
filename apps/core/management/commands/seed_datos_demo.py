import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.brigadas.models import Brigada, EstadoBrigada, TipoBrigada
from apps.core.models import Sede
from apps.laboratorio.models import EstadoOrden, OrdenLaboratorio
from apps.pacientes.models import Paciente
from apps.ventas.models import EstadoVenta, MEDIOS_PAGO, PagoVenta, Venta


NOMBRES = [
    "Ana", "María", "Luisa", "Carolina", "Paula", "Camila", "Valentina", "Sara",
    "Juan", "Carlos", "Andrés", "Jorge", "Luis", "Pedro", "Santiago", "Mateo",
    "Diana", "Laura", "Juliana", "Natalia", "Felipe", "Diego", "Manuel", "David",
]
APELLIDOS = [
    "Gómez", "Rodríguez", "Martínez", "López", "García", "Pérez", "Ramírez",
    "Hernández", "Torres", "Muñoz", "Vargas", "Castro", "Ríos", "Morales",
    "Ortiz", "Jiménez", "Restrepo", "Zuluaga", "Arango", "Mejía",
]

MEDIOS = [m[0] for m in MEDIOS_PAGO]


class Command(BaseCommand):
    help = "Crea datos demo (pacientes, ventas, pagos, brigadas, órdenes) por sede."

    def add_arguments(self, parser):
        parser.add_argument("--por-sede", type=int, default=50, help="Cantidad de ventas por sede (default: 50)")
        parser.add_argument("--limpiar", action="store_true", help="Elimina datos demo previos (cedulas DEMO-*) antes de crear")

    def handle(self, *args, **options):
        por_sede = options["por_sede"]
        rng = random.Random(20261214)

        sedes = list(Sede.objects.filter(activa=True).order_by("id"))
        if not sedes:
            self.stdout.write(self.style.ERROR("No hay sedes. Ejecuta primero: python manage.py seed_demo"))
            return

        usuarios = list(User.objects.filter(is_active=True))
        if not usuarios:
            self.stdout.write(self.style.ERROR("No hay usuarios. Ejecuta primero: python manage.py seed_demo"))
            return

        if options["limpiar"]:
            pacientes_demo = Paciente.objects.filter(cedula__startswith="DEMO-")
            Venta.objects.filter(paciente__in=pacientes_demo).delete()
            OrdenLaboratorio.objects.filter(paciente__in=pacientes_demo).delete()
            Brigada.objects.filter(nombre__startswith="Brigada Demo").delete()
            borrados, _ = pacientes_demo.delete()
            self.stdout.write(self.style.WARNING(f"Datos demo previos eliminados ({borrados} registros relacionados/pacientes)."))

        creados_pacientes = 0
        creadas_ventas = 0
        creadas_ordenes = 0
        creadas_brigadas = 0

        for sede in sedes:
            asesores = [u for u in usuarios if getattr(getattr(u, "profile", None), "sede_id", None) == sede.id or getattr(getattr(u, "profile", None), "todas_sedes", False)]
            if not asesores:
                asesores = usuarios

            # 2 brigadas por sede
            for i in range(1, 3):
                nombre = f"Brigada Demo {sede.nombre} #{i}"
                brigada, creada = Brigada.objects.get_or_create(
                    nombre=nombre,
                    sede=sede,
                    defaults={
                        "tipo": rng.choice([TipoBrigada.EMPRESA, TipoBrigada.COMUNIDAD, TipoBrigada.COLEGIO]),
                        "responsable": rng.choice(asesores),
                        "fecha": timezone.localdate() - timedelta(days=rng.randint(0, 60)),
                        "lugar": f"Empresa {sede.nombre} {i}",
                        "ciudad": sede.nombre,
                        "estado": rng.choice([EstadoBrigada.FINALIZADA, EstadoBrigada.PROGRAMADA, EstadoBrigada.EN_CURSO]),
                        "meta_ventas": Decimal(rng.choice([2000000, 3000000, 5000000])),
                        "observaciones": "Brigada generada para demo.",
                        "creado_por": rng.choice(asesores),
                    },
                )
                if creada:
                    creadas_brigadas += 1

            brigadas_sede = list(Brigada.objects.filter(sede=sede))

            # Pacientes y ventas
            for n in range(1, por_sede + 1):
                cedula = f"DEMO-{sede.codigo.upper()}-{n:04d}"
                paciente, p_creado = Paciente.objects.get_or_create(
                    cedula=cedula,
                    defaults={
                        "nombre": rng.choice(NOMBRES),
                        "apellido": rng.choice(APELLIDOS),
                        "celular": f"3{rng.randint(100000000, 999999999)}",
                        "direccion": f"Calle {rng.randint(1, 120)} # {rng.randint(1, 99)}-{rng.randint(1, 99)}",
                        "sede": sede,
                        "creado_por": rng.choice(asesores),
                    },
                )
                if p_creado:
                    creados_pacientes += 1

                # evitar duplicar ventas demo para el mismo paciente/sede/número lógico
                marca = f"DEMO {sede.codigo} {n:04d}"
                if Venta.objects.filter(observaciones=marca).exists():
                    continue

                dias = rng.randint(0, 90)
                fecha = timezone.now() - timedelta(days=dias, hours=rng.randint(8, 18), minutes=rng.randint(0, 59))
                consulta = Decimal(rng.choice([0, 30000, 40000, 50000, 60000]))
                total_venta = Decimal(rng.choice([120000, 180000, 250000, 320000, 450000, 600000, 850000]))
                total = consulta + total_venta

                # escenario de pago
                escenario = rng.choice(["PAGADA", "PAGADA", "ABONADA", "PENDIENTE"])
                if escenario == "PAGADA":
                    pagos = [(rng.choice(MEDIOS), total)]
                    estado = EstadoVenta.PAGADA
                elif escenario == "ABONADA":
                    abono = (total * Decimal(rng.choice([30, 40, 50, 70])) / Decimal(100)).quantize(Decimal("1"))
                    medio1 = rng.choice(MEDIOS)
                    medio2 = rng.choice([m for m in MEDIOS if m != medio1])
                    pagos = [(medio1, abono), (medio2, Decimal(0))]  # segundo en 0 no se guarda
                    pagos = [(m, v) for m, v in pagos if v > 0]
                    estado = EstadoVenta.ABONADA
                else:
                    pagos = []
                    estado = EstadoVenta.PENDIENTE

                # a veces pago combinado
                if escenario == "PAGADA" and rng.random() < 0.25:
                    parte = (total * Decimal(40) / Decimal(100)).quantize(Decimal("1"))
                    medio1 = rng.choice(MEDIOS)
                    medio2 = rng.choice([m for m in MEDIOS if m != medio1])
                    pagos = [(medio1, parte), (medio2, total - parte)]

                venta = Venta.objects.create(
                    sede=sede,
                    brigada=rng.choice(brigadas_sede) if brigadas_sede and rng.random() < 0.20 else None,
                    paciente=paciente,
                    asesor=rng.choice(asesores),
                    fecha=fecha,
                    consulta_monto=consulta,
                    consulta_medio=rng.choice(MEDIOS),
                    total_venta=total_venta,
                    estado=estado,
                    observaciones=marca,
                    creado_por=rng.choice(asesores),
                )
                for medio, monto in pagos:
                    PagoVenta.objects.create(venta=venta, medio=medio, monto=monto, fecha=fecha)
                # recalcular totales/estado
                venta.abono_monto = sum(p.monto for p in venta.pagos.all())
                if venta.pagos.exists():
                    venta.medio_pago = venta.pagos.first().medio
                if venta.saldo_pendiente <= 0:
                    venta.estado = EstadoVenta.PAGADA
                elif venta.total_pagado > 0:
                    venta.estado = EstadoVenta.ABONADA
                else:
                    venta.estado = EstadoVenta.PENDIENTE
                venta.save(update_fields=["abono_monto", "medio_pago", "estado", "actualizado_en"])
                creadas_ventas += 1

                # algunas órdenes de laboratorio
                if rng.random() < 0.35:
                    estado_orden = rng.choice([
                        EstadoOrden.EN_SEDE,
                        EstadoOrden.EN_LABORATORIO,
                        EstadoOrden.LLEGO_SEDE,
                        EstadoOrden.ENTREGADA,
                    ])
                    orden = OrdenLaboratorio.objects.create(
                        sede=sede,
                        venta=venta,
                        paciente=paciente,
                        asesor=rng.choice(asesores),
                        numero_orden_laboratorio=f"F-{sede.codigo[:3].upper()}-{n:04d}",
                        tipo_producto=rng.choice(["GAFAS", "LENTES_CONTACTO", "OTRO"]),
                        detalle="Orden demo generada automáticamente.",
                        estado=estado_orden,
                        fecha_creacion=fecha,
                        creado_por=rng.choice(asesores),
                    )
                    # fechas coherentes simples
                    if orden.estado in {EstadoOrden.EN_LABORATORIO, EstadoOrden.LLEGO_SEDE, EstadoOrden.ENTREGADA}:
                        orden.fecha_laboratorio = fecha + timedelta(days=1)
                    if orden.estado in {EstadoOrden.LLEGO_SEDE, EstadoOrden.ENTREGADA}:
                        orden.fecha_llegada = fecha + timedelta(days=5)
                    if orden.estado == EstadoOrden.ENTREGADA:
                        orden.fecha_entrega = fecha + timedelta(days=7)
                    orden.save()
                    creadas_ordenes += 1

            self.stdout.write(f"  {sede.nombre}: procesada")

        self.stdout.write(self.style.SUCCESS(
            f"Listo. Pacientes nuevos: {creados_pacientes}. Ventas nuevas: {creadas_ventas}. "
            f"Órdenes nuevas: {creadas_ordenes}. Brigadas nuevas: {creadas_brigadas}."
        ))
