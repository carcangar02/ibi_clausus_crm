from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import ConfiguracionGeneral, Evento, Convocatoria, Transporte


@admin.register(ConfiguracionGeneral)
class ConfiguracionGeneralAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'precio_km_defecto', 'dieta_instrumentista_defecto', 'dieta_percusion_defecto')

    def has_add_permission(self, request):
        # Solo permitir 1 registro de configuración
        return not ConfiguracionGeneral.objects.exists()


class ConvocatoriaInline(admin.TabularInline):
    model = Convocatoria
    extra = 1
    autocomplete_fields = ['musico', 'instrumento_asignado']
    fields = ('musico', 'instrumento_asignado', 'confirmado', 'asistio', 'dieta_asignada', 'pagado', 'fecha_pago', 'justificante_pago_pdf')


class TransporteInline(admin.TabularInline):
    model = Transporte
    extra = 1
    autocomplete_fields = ['conductor']
    fields = ('conductor', 'kilometros', 'precio_km', 'pagado', 'fecha_pago', 'comprobante_pdf', 'notas')


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'cliente',
        'fecha',
        'hora_inicio',
        'get_asistentes',
        'get_total_cobrar',
        'get_superavit',
        'estado',
        'acciones_pdf'
    )
    list_filter = ('estado', 'fecha', 'cliente')
    search_fields = ('nombre', 'lugar', 'cliente__nombre')
    inlines = [ConvocatoriaInline, TransporteInline]
    readonly_fields = ('tiempo_extra_horas', 'get_total_cobrar', 'get_costes_evento', 'get_superavit', 'get_sueldo_medio')
    
    fieldsets = (
        ('Datos Principales del Evento', {
            'fields': ('nombre', 'cliente', 'fecha', 'hora_citacion', 'hora_inicio', 'lugar', 'estado')
        }),
        ('Horarios y Tiempos', {
            'fields': ('tiempo_estimado_horas', 'tiempo_real_horas', 'tiempo_extra_horas')
        }),
        ('Tarifas e Importes del Cliente', {
            'fields': ('precio_base_servicio', 'precio_por_tiempo_extra', 'contrato_pdf')
        }),
        ('Balance y Resumen Económico del Bolo', {
            'fields': ('get_total_cobrar', 'get_costes_evento', 'get_superavit', 'get_sueldo_medio'),
            'classes': ('collapse',)
        }),
        ('Observaciones', {
            'fields': ('notas',)
        }),
    )

    @admin.display(description="Asistentes Reales")
    def get_asistentes(self, obj):
        return f"{obj.total_asistentes_reales} músicos"

    @admin.display(description="A Cobrar Cliente")
    def get_total_cobrar(self, obj):
        return f"{obj.total_a_cobrar_cliente:.2f} €"

    @admin.display(description="Costes Totales")
    def get_costes_evento(self, obj):
        return f"{obj.total_costes_evento:.2f} €"

    @admin.display(description="Superávit Fondo Social")
    def get_superavit(self, obj):
        neto = obj.superavit_neto
        color = "green" if neto >= 0 else "red"
        return format_html('<b style="color: {};">{:.2f} €</b>', color, neto)

    @admin.display(description="Sueldo Medio Músico")
    def get_sueldo_medio(self, obj):
        return f"{obj.sueldo_medio:.2f} €"

    @admin.display(description="Documentos PDF")
    def acciones_pdf(self, obj):
        url_convocatoria = reverse('documentos:pdf_convocatoria', args=[obj.id])
        url_memoria = reverse('documentos:pdf_memoria_evento', args=[obj.id])
        return format_html(
            '<a class="button" href="{}" target="_blank" style="padding: 3px 8px; margin-right: 5px; background: #2563eb; color: white; border-radius: 4px; text-decoration: none;">📋 Convocatoria</a>'
            '<a class="button" href="{}" target="_blank" style="padding: 3px 8px; background: #059669; color: white; border-radius: 4px; text-decoration: none;">📊 Memoria</a>',
            url_convocatoria, url_memoria
        )


@admin.register(Convocatoria)
class ConvocatoriaAdmin(admin.ModelAdmin):
    list_display = ('musico', 'evento', 'instrumento_asignado', 'confirmado', 'asistio', 'dieta_asignada', 'pagado', 'fecha_pago')
    list_filter = ('pagado', 'asistio', 'confirmado', 'evento__fecha', 'instrumento_asignado__familia')
    search_fields = ('musico__nombre', 'musico__apellidos', 'evento__nombre')
    list_editable = ('asistio', 'pagado', 'dieta_asignada')


@admin.register(Transporte)
class TransporteAdmin(admin.ModelAdmin):
    list_display = ('conductor', 'evento', 'kilometros', 'precio_km', 'get_total', 'pagado', 'fecha_pago')
    list_filter = ('pagado', 'evento__fecha')
    search_fields = ('conductor__nombre', 'conductor__apellidos', 'evento__nombre')
    list_editable = ('kilometros', 'pagado')

    @admin.display(description="Total a Pagar")
    def get_total(self, obj):
        return f"{obj.importe_total:.2f} €"
