# VisionMedical CRM

CRM clínico construido en **Django 5 + Bootstrap 5 + SQLite**. Sin datos importados del Excel: la base inicia vacía (solo sedes y usuarios).

## Opciones de desarrollo (módulos implementados)

1. **Núcleo y acceso**: login con **usuario + contraseña + sede**; el ingreso se rechaza si el usuario no está registrado en esa sede. Perfiles con roles (Administrador, Gerente, Asesor, Laboratorio), varias sedes autorizadas por usuario y selector de sede en la barra superior.
2. **Dashboard admin**: KPIs de ventas, consultas, total pagado y total general; gráficos por día y por medio de pago; pipeline de laboratorio; top asesores; últimas ventas y accesos rápidos. Filtro de periodo (hoy, 7 días, mes, 90 días, todo).
3. **Pacientes**: CRUD con cédula única, búsqueda por cédula/nombre/celular, ficha con historial de ventas, órdenes y garantías. Endpoint JSON de autocompletado.
4. **Ventas y pagos**: el cliente se escribe en el mismo formulario; con **F7** se abre un modal para buscar clientes registrados o crear uno rápidamente. La sede solo se muestra como etiqueta. Registro del **abono (consulta)** (valor y medio) y del **Valor Venta** (campo ubicado justo antes de las formas de pago), con varias **formas de pago** (medio + valor) y cálculo en vivo que compara **Abono + Venta** contra el total de las formas de pago, mostrando **Pendiente** o **Sobrante** según corresponda. Medios: Efectivo, Tarjeta de crédito, Tarjeta débito, Transferencia, Sistecrédito, Bono, AdDI y Otro. El listado muestra tarjetas con el total de cada método de pago, recalculadas con los filtros activos (buscar, medio, estado y fechas); al hacer clic en una tarjeta se filtra por ese método conservando los demás filtros. Filtros y exportación CSV.
5. **Orden rápida por cédula**: módulo donde se digita la cédula; si el paciente existe se precarga, si no se crea, y se genera la orden de laboratorio de gafas.
6. **Laboratorio (pipeline)**: En sede → Laboratorio (abanicos, con fecha y Nº de orden) → Llegó a sede producto → Distribución → Enviada a otra sede (con sede destino) → Paciente informado (con fecha de llamada programada) → Entregada. Cada avance registra fecha y usuario en un historial (timeline).
7. **Devoluciones por garantía**: registro por motivo, orden y paciente. Al pasar a «En laboratorio», la orden vuelve automáticamente al pipeline en el paso «Devolución a laboratorio».
8. **Reportes estadísticos**: ventas por sede, por medio de pago, por asesor, por día, por mes, pipeline de laboratorio y motivos de garantía, con gráficos Chart.js y rango de fechas.
9. **Admin Django**: gestión directa de sedes, usuarios, perfiles, pacientes, ventas, pagos, órdenes, eventos y devoluciones.

## Puesta en marcha

```powershell
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Abrir <http://127.0.0.1:8000/>.

### Usuarios iniciales

| Usuario | Contraseña | Rol | Sede |
|---|---|---|---|
| admin | Admin123! | Administrador (superusuario) | Sabaneta |
| gerente | Gerente123! | Gerente | Sabaneta |
| joha | Asesor123! | Asesor | Andes |
| christo | Asesor123! | Asesor | Yarumal |
| viviana | Asesor123! | Asesor | Sede 4 |
| laboratorio | Lab123! | Laboratorio | Empresarial |

> Cambia estas contraseñas en producción. `SECRET_KEY` y `DEBUG` se pueden configurar con variables de entorno o un archivo `.env`.

### Sedes creadas

Sabaneta, Andes, Yarumal, Sede 4 y Empresarial (editables en Admin → Sedes).

## Estructura

```
config/            # settings, urls, wsgi/asgi
apps/
  core/            # sedes, perfiles, roles, dashboard, login, selector de sede
  pacientes/       # ficha de pacientes y búsqueda por cédula
  ventas/          # ventas, consulta, medios de pago, pagos/abonos, CSV
  laboratorio/     # órdenes de gafas, pipeline y eventos
  devoluciones/    # garantías y retorno a laboratorio
  reportes/        # estadísticas y gráficos
templates/         # Bootstrap 5 (base, sidebar, topbar y vistas)
static/            # CSS y JS propios
```

## Reglas de negocio principales

- `Abono + Venta = consulta_monto + total_venta` (el Valor Venta excluye el abono/consulta).
- `Formas de pago = suma de los valores registrados en las filas de pago`.
- `Saldo pendiente = (Abono + Venta) - Formas de pago`; si es mayor a cero la venta queda como **Abonada/Pendiente**, si llega a cero como **Pagada**.
- `Sobrante = Formas de pago - (Abono + Venta)` cuando el pago supera el total a cobrar; se muestra en el detalle y en el CSV.
- El acceso a una sede se valida contra las sedes autorizadas del perfil al iniciar sesión y al cambiar de sede.
- El pipeline guarda fecha automática en cada etapa y un evento con usuario, sede y nota.
- Una garantía en laboratorio cambia el estado de la orden a «Devolución a laboratorio».

## Posibles ampliaciones

- Importación programada del Excel a SQLite (`management/command`).
- Facturación electrónica y PDF de órdenes.
- Notificaciones por correo/SMS de llamadas programadas.
- Permisos por sede más finos (objetos por sede) y auditoría de accesos.
- Filtros de reportes guardados y exportación a Excel real (xlsx).
