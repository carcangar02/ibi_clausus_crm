from django.contrib import admin
from .models import Instrumento, Musico


@admin.register(Instrumento)
class InstrumentoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'familia', 'dieta_sugerida', 'es_percusion')
    list_filter = ('familia',)
    search_fields = ('nombre',)


@admin.register(Musico)
class MusicoAdmin(admin.ModelAdmin):
    list_display = (
        'apellidos',
        'nombre',
        'instrumento_principal',
        'es_superior',
        'rendimiento',
        'total_asistencias',
        'get_balance_pendiente',
        'activo'
    )
    list_filter = ('instrumento_principal__familia', 'es_superior', 'activo')
    search_fields = ('nombre', 'apellidos', 'telefono', 'instrumento_principal__nombre')

    @admin.display(description="Pendiente Cobro (€)")
    def get_balance_pendiente(self, obj):
        pendiente = obj.balance_total_pendiente
        if pendiente > 0:
            return f"💰 {pendiente:.2f} €"
        return "0.00 €"
