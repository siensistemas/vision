from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("sede/cambiar/", views.cambiar_sede, name="cambiar_sede"),
    path("perfil/", views.perfil, name="perfil"),
    path("health/", views.health_json, name="health"),
]
