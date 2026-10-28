from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.contrib.admin.views.decorators import staff_member_required
from eventos.models import Evento, Convocatoria
from tesoreria.models import GastoMaterial, CobroCliente
from .pdf_generator import generar_pdf_convocatoria, generar_pdf_memoria_evento


def descargar_pdf_convocatoria(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    if evento.estado != 'finalizado':
        messages.error(request, "La convocatoria definitiva en PDF solo puede descargarse una vez cerrado el bolo.")
        return redirect('eventos:detalle', evento_id=evento.id)

    pdf_buffer = generar_pdf_convocatoria(evento)
    
    filename = f"Convocatoria_{evento.fecha.strftime('%Y%m%d')}_{evento.id}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


def descargar_pdf_memoria(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    pdf_buffer = generar_pdf_memoria_evento(evento)
    
    filename = f"Memoria_Tesoreria_{evento.fecha.strftime('%Y%m%d')}_{evento.id}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


def archivo_documental(request):
    seccion = request.GET.get('seccion', 'dietas')

    # 1. Justificantes de dietas de músicos
    dietas_con_pdf = Convocatoria.objects.filter(
        justificante_pago_pdf__isnull=False
    ).exclude(
        justificante_pago_pdf=''
    ).select_related('musico', 'evento', 'instrumento_asignado').order_by('-evento__fecha')

    # 2. Contratos firmados con clientes
    contratos_con_pdf = Evento.objects.filter(
        contrato_pdf__isnull=False
    ).exclude(
        contrato_pdf=''
    ).select_related('cliente').order_by('-fecha')

    # 3. Tickets y facturas de material
    facturas_con_pdf = GastoMaterial.objects.filter(
        factura_ticket_pdf__isnull=False
    ).exclude(
        factura_ticket_pdf=''
    ).select_related('evento').order_by('-fecha')

    context = {
        'seccion': seccion,
        'dietas_con_pdf': dietas_con_pdf,
        'contratos_con_pdf': contratos_con_pdf,
        'facturas_con_pdf': facturas_con_pdf,
    }
    return render(request, 'documentos/archivo.html', context)
