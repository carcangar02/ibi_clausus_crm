from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from decimal import Decimal
from .models import Evento, Convocatoria, Transporte, ConfiguracionGeneral
from personal.models import Musico, Instrumento
from clientes.models import Cliente


def lista_eventos(request):
    estado = request.GET.get('estado', 'todos')
    eventos = Evento.objects.select_related('cliente').all()

    if estado == 'planificados':
        eventos = eventos.filter(estado='planificado')
    elif estado == 'finalizados':
        eventos = eventos.filter(estado='finalizado')

    context = {
        'eventos': eventos,
        'estado_actual': estado,
    }
    return render(request, 'eventos/lista.html', context)


def detalle_evento(request, evento_id):
    evento = get_object_or_404(Evento.objects.select_related('cliente'), id=evento_id)
    convocatorias = evento.convocatorias.select_related('musico', 'instrumento_asignado').order_by(
        'instrumento_asignado__familia',
        'instrumento_asignado__nombre',
        'musico__apellidos'
    )
    transportes = evento.transportes.select_related('conductor').all()
    gastos_material = evento.gastos_material.all()
    
    # Músicos disponibles para añadir a la convocatoria
    musicos_ya_convocados = convocatorias.values_list('musico_id', flat=True)
    musicos_disponibles = Musico.objects.filter(activo=True).exclude(id__in=musicos_ya_convocados)
    instrumentos = Instrumento.objects.all()

    config = ConfiguracionGeneral.get_solo()

    context = {
        'evento': evento,
        'convocatorias': convocatorias,
        'transportes': transportes,
        'gastos_material': gastos_material,
        'musicos_disponibles': musicos_disponibles,
        'instrumentos': instrumentos,
        'config': config,
    }
    return render(request, 'eventos/detalle.html', context)


def crear_evento(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        cliente_id = request.POST.get('cliente_id')
        fecha = request.POST.get('fecha')
        hora_citacion = request.POST.get('hora_citacion') or None
        hora_inicio = request.POST.get('hora_inicio')
        lugar = request.POST.get('lugar', '')
        tiempo_estimado = request.POST.get('tiempo_estimado', '2.00')
        precio_base = request.POST.get('precio_base', '0.00')
        precio_hora_extra = request.POST.get('precio_hora_extra', '0.00')
        notas = request.POST.get('notas', '')
        contrato_pdf = request.FILES.get('contrato_pdf')

        cliente = get_object_or_404(Cliente, id=cliente_id)

        evento = Evento.objects.create(
            nombre=nombre,
            cliente=cliente,
            fecha=fecha,
            hora_citacion=hora_citacion,
            hora_inicio=hora_inicio,
            lugar=lugar,
            tiempo_estimado_horas=Decimal(tiempo_estimado),
            precio_base_servicio=Decimal(precio_base),
            precio_por_tiempo_extra=Decimal(precio_hora_extra),
            notas=notas,
            contrato_pdf=contrato_pdf,
            estado='planificado'
        )

        messages.success(request, f"¡Evento '{evento.nombre}' creado con éxito! Ahora añade los músicos convocados.")
        return redirect('eventos:detalle', evento_id=evento.id)

    clientes = Cliente.objects.all()
    return render(request, 'eventos/crear.html', {'clientes': clientes})


@require_POST
def toggle_asistencia(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    convocatoria.asistio = not convocatoria.asistio
    convocatoria.save()
    estado_str = "ASISTIÓ" if convocatoria.asistio else "NO ASISTIÓ"
    messages.success(request, f"Asistencia de {convocatoria.musico.nombre_completo} marcada como: {estado_str}")
    return redirect('eventos:detalle', evento_id=convocatoria.evento.id)


@require_POST
def toggle_pago_dieta(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    convocatoria.pagado = not convocatoria.pagado
    if convocatoria.pagado:
        convocatoria.fecha_pago = date.today()
    else:
        convocatoria.fecha_pago = None
    convocatoria.save()
    estado_str = "PAGADA" if convocatoria.pagado else "PENDIENTE DE PAGO"
    messages.success(request, f"Dieta de {convocatoria.musico.nombre_completo} marcada como {estado_str}")
    return redirect('eventos:detalle', evento_id=convocatoria.evento.id)


@require_POST
def toggle_pago_transporte(request, transporte_id):
    transporte = get_object_or_404(Transporte, id=transporte_id)
    transporte.pagado = not transporte.pagado
    if transporte.pagado:
        transporte.fecha_pago = date.today()
    else:
        transporte.fecha_pago = None
    transporte.save()
    estado_str = "PAGADO" if transporte.pagado else "PENDIENTE"
    messages.success(request, f"Transporte de {transporte.conductor.nombre_completo} marcado como {estado_str}")
    return redirect('eventos:detalle', evento_id=transporte.evento.id)


@require_POST
def agregar_musico(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    musico_id = request.POST.get('musico_id')
    instrumento_id = request.POST.get('instrumento_id')
    dieta_manual = request.POST.get('dieta_asignada')

    musico = get_object_or_404(Musico, id=musico_id)
    
    # Si no se selecciona instrumento, usar el principal del músico
    if instrumento_id:
        instrumento = get_object_or_404(Instrumento, id=instrumento_id)
    else:
        instrumento = musico.instrumento_principal

    dieta = Decimal(dieta_manual) if dieta_manual else Decimal('0.00')

    Convocatoria.objects.create(
        evento=evento,
        musico=musico,
        instrumento_asignado=instrumento,
        dieta_asignada=dieta,
        confirmado=True,
        asistio=False
    )

    messages.success(request, f"{musico.nombre_completo} añadido a la convocatoria.")
    return redirect('eventos:detalle', evento_id=evento.id)


@require_POST
def agregar_transporte(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    conductor_id = request.POST.get('conductor_id')
    kilometros = request.POST.get('kilometros', '0.00')
    precio_km = request.POST.get('precio_km')
    notas = request.POST.get('notas', '')

    conductor = get_object_or_404(Musico, id=conductor_id)
    
    tarifa = Decimal(precio_km) if precio_km else ConfiguracionGeneral.get_solo().precio_km_defecto

    Transporte.objects.create(
        evento=evento,
        conductor=conductor,
        kilometros=Decimal(kilometros),
        precio_km=tarifa,
        notas=notas,
        pagado=False
    )

    messages.success(request, f"Transporte añadido para {conductor.nombre_completo}.")
    return redirect('eventos:detalle', evento_id=evento.id)


@require_POST
def finalizar_evento(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    tiempo_real = request.POST.get('tiempo_real_horas')
    if tiempo_real:
        evento.tiempo_real_horas = Decimal(tiempo_real)
        evento.clean()
    evento.estado = 'finalizado'
    evento.save()
    messages.success(request, f"Evento '{evento.nombre}' marcado como FINALIZADO.")
    return redirect('eventos:detalle', evento_id=evento.id)
