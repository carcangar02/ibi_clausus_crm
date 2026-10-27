from django.contrib import admin
from django.utils.html import format_html
from .models import CobroCliente, GastoMaterial


@admin.register(CobroCliente)
class CobroClienteAdmin(admin.ModelAdmin):
    list_display = ('evento', 'get_cliente', 'importe', 'metodo', 'cobrado', 'fecha_cobro', 'fecha_vencimiento')
    list_filter = ('cobrado', 'metodo', 'fecha_cobro')
    search_fields = ('evento__nombre', 'evento__cliente__nombre', 'notas')
    list_editable = ('cobrado', 'fecha_cobro')

    @admin.display(description="Cliente / Entidad")
    def get_cliente(self, obj):
        return obj.evento.cliente.nombre


@admin.register(GastoMaterial)
class GastoMaterialAdmin(admin.ModelAdmin):
    list_display = ('concepto', 'proveedor', 'importe', 'fecha', 'evento', 'pagado', 'tiene_factura')
    list_filter = ('pagado', 'fecha', 'proveedor')
    search_fields = ('concepto', 'proveedor', 'evento__nombre')
    list_editable = ('pagado',)

    @admin.display(description="Factura/Ticket")
    def tiene_factura(self, obj):
        if obj.factura_ticket_pdf:
            return format_html('<a href="{}" target="_blank">📄 Ver Archivo</a>', obj.factura_ticket_pdf.url)
        return "❌ Sin factura"
