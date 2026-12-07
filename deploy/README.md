# Despliegue de Visión (VisionMedical) en el servidor

Aplicación Django 5 publicada en **https://www.siensistemas.com/vision**

## Arquitectura

```
Internet (HTTPS, Cloudflare)
        │  Cloudflare termina el TLS y habla por HTTP con el origen
        ▼
nginx 1.18 (Ubuntu 22.04)  ·  /etc/nginx/sites-enabled/facturacion_pro
        │  location /vision/  →  socket Unix (quita el prefijo)
        ▼
gunicorn 22 (3 workers)  ·  servicio systemd vision.service
        │  Django con FORCE_SCRIPT_NAME=/vision
        ▼
PostgreSQL 14  ·  base de datos dbvision
```

- Prefijo público: `/vision` (nginx lo quita y Django lo regenera con
  `FORCE_SCRIPT_NAME` para que las URLs, estáticos y cookies conserven el prefijo).
- Los estáticos los sirve nginx desde `staticfiles/`.

## Rutas en el servidor

| Elemento | Ruta |
|---|---|
| Código | `/home/django_siensistemas/vision` |
| Venv | `/home/django_siensistemas/vision/venv` |
| Variables de entorno | `/home/django_siensistemas/vision/.env` (modo 640) |
| Socket gunicorn | `/home/django_siensistemas/vision/vision.sock` |
| Estáticos | `/home/django_siensistemas/vision/staticfiles` |
| Media | `/home/django_siensistemas/vision/media` |
| Snapshot SQLite original | `/home/django_siensistemas/vision/db.sqlite3` |
| Servicio web | `vision.service` |
| Usuario del proceso | `django_siensistemas` (grupo `www-data`) |

## Base de datos

- Motor: PostgreSQL 14 en `127.0.0.1:5432`.
- Base: `dbvision`.
- Usuario: `vision_user` (contraseña solo en `.env`).
- Esquema creado con `manage.py migrate`.
- Datos migrados desde `db.sqlite3` con `dumpdata` / `loaddata`:
  **6 usuarios, 5 sedes, 6 perfiles, 1 paciente, 1 venta y 3 pagos**.
- Los usuarios conservan sus mismas contraseñas (hash de Django migrado tal cual).

### Reescribir los datos desde el snapshot SQLite

En el equipo de desarrollo:

```bash
python manage.py dumpdata --indent 2 \
  --exclude contenttypes --exclude auth.permission \
  --exclude sessions --exclude admin --output vision_fixture.json
```

En el servidor (con la base vacía o tras truncar tablas):

```bash
cd /home/django_siensistemas/vision
./venv/bin/python manage.py migrate --noinput
./venv/bin/python manage.py loaddata vision_fixture.json
```

Después de `loaddata` hay que reiniciar las secuencias (pasos 5 y 6 del
apartado de abajo).

## Comandos útiles

```bash
sudo systemctl status vision
sudo journalctl -u vision -f
sudo systemctl restart vision

# Backup manual de la base
sudo -u postgres pg_dump dbvision > /root/dbvision_$(date +%F).sql
```

## Notas importantes

- **Cookies aisladas**: `vision_sessionid` y `vision_csrftoken` con
  `Path=/vision`, para no interferir con las sesiones de Facturación Pro,
  Control Empresas o CRM (comparten dominio).
- **Cloudflare Flexible**: el origen solo escucha HTTP en el puerto 80; por eso
  se configura `SECURE_PROXY_SSL_HEADER` y los redirects de Django son
  relativos al prefijo.
- Para probar por `http://192.168.88.254/vision` habría que poner
  `SESSION_COOKIE_SECURE=False` y `CSRF_COOKIE_SECURE=False` en `.env` y
  reiniciar; por el dominio público funciona normal.
- El login pide **usuario + contraseña + sede**; un superusuario puede entrar
  por cualquier sede.
