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
    cobros_todos = CobroCliente.objects.all()
    total_cobrado = sum(c.importe for c in cobros_todos if c.cobrado)
    total_pendiente_cobrar = sum(c.importe for c in cobros_todos if not c.cobrado)

    convocatorias_pendientes = Convocatoria.objects.filter(asistio=True, pagado=False)
    total_dietas_pendientes = sum(c.dieta_asignada for c in convocatorias_pendientes)

    transportes_pendientes = Transporte.objects.filter(pagado=False)
    total_transporte_pendiente = sum(t.importe_total for t in transportes_pendientes)

    total_deuda_musicos = total_dietas_pendientes + total_transporte_pendiente

    # Salidas y Saldo Real de Tesorería (Caja / Banco)
    total_dietas_pagadas = sum(c.dieta_asignada for c in Convocatoria.objects.filter(pagado=True))
    total_transporte_pagado = sum(t.importe_total for t in Transporte.objects.filter(pagado=True))
    total_pagado_musicos = total_dietas_pagadas + total_transporte_pagado

    gastos_todos = GastoMaterial.objects.all()
    total_gastos_material = sum(g.importe for g in gastos_todos)
    total_salidas_reales = total_pagado_musicos + total_gastos_material

    saldo_real_caja = total_cobrado - total_salidas_reales

    # Superávit acumulado de todos los eventos
    superavit_acumulado = sum(e.superavit_neto for e in eventos)

    # Últimos gastos de material
    ultimos_gastos = gastos_todos.order_by('-fecha')[:5]

    context = {
        'total_eventos': total_eventos,
        'proximos_eventos': proximos_eventos,
        'total_musicos': total_musicos,
        'saldo_real_caja': saldo_real_caja,
        'total_cobrado': total_cobrado,
        'superavit_acumulado': superavit_acumulado,
        'total_pendiente_cobrar': total_pendiente_cobrar,
        'total_deuda_musicos': total_deuda_musicos,
        'total_salidas_reales': total_salidas_reales,
        'ultimos_gastos': ultimos_gastos,
    }

    return render(request, 'dashboard.html', context)
