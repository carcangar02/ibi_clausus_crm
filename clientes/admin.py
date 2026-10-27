from django.contrib import admin
from .models import Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo', 'telefono', 'email', 'get_total_cobrado', 'get_total_pendiente')
    list_filter = ('tipo',)
    search_fields = ('nombre', 'cif_nif', 'telefono', 'email', 'direccion')

    @admin.display(description="Cobrado (€)")
    def get_total_cobrado(self, obj):
        return f"{obj.total_cobrado:.2f} €"

    @admin.display(description="Pendiente (€)")
    def get_total_pendiente(self, obj):
        pendiente = obj.total_pendiente
        if pendiente > 0:
            return f"⚠️ {pendiente:.2f} €"
        return "0.00 €"
