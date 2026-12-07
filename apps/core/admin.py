from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Profile, Role, Sede


@admin.register(Sede)
class SedeAdmin(admin.ModelAdmin):
    list_display = ("nombre", "codigo", "telefono", "activa")
    list_filter = ("activa",)
    search_fields = ("nombre", "codigo")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "sede", "role", "todas_sedes", "telefono")
    list_filter = ("role", "sede", "todas_sedes", "sedes")
    filter_horizontal = ("sedes",)
    search_fields = ("user__username", "user__first_name", "user__last_name")


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = ("username", "get_full_name", "is_staff", "is_superuser")


from django.contrib.auth.models import User  # noqa: E402

admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

__all__ = ["Role"]
