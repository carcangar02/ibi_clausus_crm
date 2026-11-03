from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from decimal import Decimal
from .models import CobroCliente, GastoMaterial
from eventos.models import Evento
from eventos.views import limpiar_decimal


def panel_tesoreria(request):
    cobros = CobroCliente.objects.select_related('evento__cliente').order_by('-evento__fecha')
    gastos = GastoMaterial.objects.select_related('evento').order_by('-fecha')

    from eventos.models import Convocatoria, Transporte
    total_cobrado = sum(c.importe for c in cobros if c.cobrado)
    total_pendiente_cobro = sum(c.importe for c in cobros if not c.cobrado)

    total_dietas_pagadas = sum(c.dieta_asignada for c in Convocatoria.objects.filter(pagado=True))
    total_transporte_pagado = sum(t.importe_total for t in Transporte.objects.filter(pagado=True))
    total_pagado_musicos = total_dietas_pagadas + total_transporte_pagado

    total_gastos_material = sum(g.importe for g in gastos)
    total_salidas_reales = total_pagado_musicos + total_gastos_material
    saldo_real_caja = total_cobrado - total_salidas_reales

    context = {
        'cobros': cobros,
        'gastos': gastos,
        'total_cobrado': total_cobrado,
        'total_pendiente_cobro': total_pendiente_cobro,
        'total_pagado_musicos': total_pagado_musicos,
        'total_gastos_material': total_gastos_material,
        'total_salidas_reales': total_salidas_reales,
        'saldo_real_caja': saldo_real_caja,
    }
    return render(request, 'tesoreria/panel.html', context)


def crear_gasto(request):
    if request.method == 'POST':
        concepto = request.POST.get('concepto')
        proveedor = request.POST.get('proveedor', '')
        fecha = request.POST.get('fecha') or date.today()
        importe = request.POST.get('importe')
        evento_id = request.POST.get('evento_id') or None
        pagado = request.POST.get('pagado') == 'on'
        factura_ticket_pdf = request.FILES.get('factura_ticket_pdf')
        notas = request.POST.get('notas', '')

        evento = get_object_or_404(Evento, id=evento_id) if evento_id else None

        gasto = GastoMaterial.objects.create(
            concepto=concepto,
            proveedor=proveedor,
            fecha=fecha,
            importe=limpiar_decimal(importe, '0.00'),
            evento=evento,
            pagado=pagado,
            factura_ticket_pdf=factura_ticket_pdf,
            notas=notas
        )

        messages.success(request, f"Gasto de material '{gasto.concepto}' registrado correctamente.")
        return redirect('tesoreria:panel')

    eventos = Evento.objects.all().order_by('-fecha')
    return render(request, 'tesoreria/crear_gasto.html', {'eventos': eventos})


@require_POST
def toggle_cobro_cliente(request, cobro_id):
    cobro = get_object_or_404(CobroCliente, id=cobro_id)
    cobro.cobrado = not cobro.cobrado
    if cobro.cobrado:
        cobro.fecha_cobro = date.today()
    else:
        cobro.fecha_cobro = None
    cobro.save()
    
    estado_str = "COBRADO" if cobro.cobrado else "PENDIENTE"
    messages.success(request, f"Cobro de {cobro.evento.nombre} marcado como: {estado_str}")
    return redirect('tesoreria:panel')
