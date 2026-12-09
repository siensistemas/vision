from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
    path("pacientes/", include("apps.pacientes.urls")),
    path("ventas/", include("apps.ventas.urls")),
    path("laboratorio/", include("apps.laboratorio.urls")),
    path("devoluciones/", include("apps.devoluciones.urls")),
    path("reportes/", include("apps.reportes.urls")),
    path("brigadas/", include("apps.brigadas.urls")),
]

admin.site.site_header = "VisionMedical · Administración"
admin.site.site_title = "VisionMedical"
admin.site.index_title = "Panel de administración"
