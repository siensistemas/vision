from django.contrib import admin

from .models import Brigada, BrigadaAtencion


class BrigadaAtencionInline(admin.TabularInline):
    model = BrigadaAtencion
    extra = 0


@admin.register(Brigada)
class BrigadaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "fecha", "sede", "responsable", "estado")
    list_filter = ("sede", "estado", "tipo")
    search_fields = ("nombre", "lugar", "ciudad")
    date_hierarchy = "fecha"
    inlines = [BrigadaAtencionInline]
