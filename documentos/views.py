from django.http import HttpResponse, Http404
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404
from eventos.models import Evento
from .pdf_generator import generar_pdf_convocatoria, generar_pdf_memoria_evento


@staff_member_required
def descargar_pdf_convocatoria(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    pdf_buffer = generar_pdf_convocatoria(evento)
    
    filename = f"Convocatoria_{evento.fecha.strftime('%Y%m%d')}_{evento.id}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


@staff_member_required
def descargar_pdf_memoria(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    pdf_buffer = generar_pdf_memoria_evento(evento)
    
    filename = f"Memoria_Tesoreria_{evento.fecha.strftime('%Y%m%d')}_{evento.id}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response
