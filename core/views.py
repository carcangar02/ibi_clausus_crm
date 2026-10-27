from django.shortcuts import render
from datetime import date
from decimal import Decimal
from eventos.models import Evento, Convocatoria, Transporte
from personal.models import Musico
from clientes.models import Cliente
from tesoreria.models import CobroCliente, GastoMaterial


def dashboard(request):
    hoy = date.today()

    # Eventos
    eventos = Evento.objects.all()
    proximos_eventos = eventos.filter(fecha__gte=hoy).order_by('fecha', 'hora_inicio')[:5]
    total_eventos = eventos.count()

    # Músicos
    total_musicos = Musico.objects.filter(activo=True).count()

    # Métricas Financieras
    cobros_pendientes = CobroCliente.objects.filter(cobrado=False)
    total_pendiente_cobrar = sum(c.importe for c in cobros_pendientes)

    convocatorias_pendientes = Convocatoria.objects.filter(asistio=True, pagado=False)
    total_dietas_pendientes = sum(c.dieta_asignada for c in convocatorias_pendientes)

    transportes_pendientes = Transporte.objects.filter(pagado=False)
    total_transporte_pendiente = sum(t.importe_total for t in transportes_pendientes)

    total_deuda_musicos = total_dietas_pendientes + total_transporte_pendiente

    # Superávit acumulado de todos los eventos
    superavit_acumulado = sum(e.superavit_neto for e in eventos)

    # Últimos gastos de material
    ultimos_gastos = GastoMaterial.objects.all().order_by('-fecha')[:5]

    context = {
        'total_eventos': total_eventos,
        'proximos_eventos': proximos_eventos,
        'total_musicos': total_musicos,
        'superavit_acumulado': superavit_acumulado,
        'total_pendiente_cobrar': total_pendiente_cobrar,
        'total_deuda_musicos': total_deuda_musicos,
        'ultimos_gastos': ultimos_gastos,
    }

    return render(request, 'dashboard.html', context)
