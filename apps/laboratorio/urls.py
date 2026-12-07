from django.urls import path

from . import views

app_name = "laboratorio"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("orden-rapida/", views.orden_rapida, name="orden_rapida"),
    path("nueva/", views.crear, name="crear"),
    path("<int:pk>/", views.detalle, name="detalle"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/estado/", views.cambiar_estado, name="cambiar_estado"),
]
