from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from decimal import Decimal
from .models import Evento, Convocatoria, Transporte, ConfiguracionGeneral
from personal.models import Musico, Instrumento
from clientes.models import Cliente


def limpiar_decimal(valor, defecto='0.00'):
    if valor is None:
        return Decimal(defecto) if defecto is not None else None
    if isinstance(valor, str):
        valor = valor.strip().replace(',', '.')
        if not valor:
            return Decimal(defecto) if defecto is not None else None
    try:
        return Decimal(valor)
    except Exception:
        return Decimal(defecto) if defecto is not None else None


def editar_evento(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)

    if request.method == 'POST':
        evento.nombre = request.POST.get('nombre')
        cliente_id = request.POST.get('cliente_id')
        evento.cliente = get_object_or_404(Cliente, id=cliente_id)
        evento.fecha = request.POST.get('fecha')
        evento.hora_citacion = request.POST.get('hora_citacion') or None
        evento.hora_inicio = request.POST.get('hora_inicio')
        evento.lugar = request.POST.get('lugar', '')
        evento.tiempo_estimado_horas = limpiar_decimal(request.POST.get('tiempo_estimado'), '2.00')
        
        tiempo_real = request.POST.get('tiempo_real')
        evento.tiempo_real_horas = limpiar_decimal(tiempo_real, None) if (tiempo_real and tiempo_real.strip()) else None
        
        evento.precio_base_servicio = limpiar_decimal(request.POST.get('precio_base'), '0.00')
        evento.precio_por_tiempo_extra = limpiar_decimal(request.POST.get('precio_hora_extra'), '0.00')
        evento.dieta_media = limpiar_decimal(request.POST.get('dieta_media'), '50.00')
        evento.notas = request.POST.get('notas', '')

        if 'contrato_pdf' in request.FILES:
            evento.contrato_pdf = request.FILES['contrato_pdf']

        evento.clean()
        evento.save()

        # Recalcular automáticamente dietas pendientes con la nueva media del bolo
        for c in evento.convocatorias.filter(pagado=False):
            c.dieta_asignada = evento.calcular_dieta_musico(c.musico, c.instrumento_asignado)
            c.save()

        # Sincronizar el cobro del cliente asociado
        cobro = evento.cobros.first()
        if cobro:
            cobro.importe = evento.total_a_cobrar_cliente
            cobro.save()

        messages.success(request, f"¡Bolo '{evento.nombre}' actualizado correctamente!")
        return redirect('eventos:detalle', evento_id=evento.id)

    clientes = Cliente.objects.all()
    return render(request, 'eventos/editar.html', {'evento': evento, 'clientes': clientes})


@require_POST
def eliminar_convocatoria(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    evento_id = convocatoria.evento.id
    nombre_musico = convocatoria.musico.nombre_completo
    convocatoria.delete()
    messages.success(request, f"Se ha retirado a {nombre_musico} de la convocatoria.")
    return redirect('eventos:detalle', evento_id=evento_id)


@require_POST
def editar_convocatoria(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    instrumento_id = request.POST.get('instrumento_id')
    dieta = request.POST.get('dieta_asignada')

    if instrumento_id:
        convocatoria.instrumento_asignado = get_object_or_404(Instrumento, id=instrumento_id)
    if dieta is not None:
        convocatoria.dieta_asignada = limpiar_decimal(dieta, '0.00')

    convocatoria.save()
    messages.success(request, f"Asignación de {convocatoria.musico.nombre_completo} actualizada.")
    return redirect('eventos:detalle', evento_id=convocatoria.evento.id)


@require_POST
def recalcular_dietas(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    actualizados = 0
    for c in evento.convocatorias.filter(pagado=False):
        c.dieta_asignada = evento.calcular_dieta_musico(c.musico, c.instrumento_asignado)
        c.save()
        actualizados += 1
    messages.success(request, f"Se han recalculado automáticamente las dietas de {actualizados} músico(s) no pagados con la media ({evento.dieta_media} €).")
    return redirect('eventos:detalle', evento_id=evento.id)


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
        dieta_media = request.POST.get('dieta_media', '50.00')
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
            tiempo_estimado_horas=limpiar_decimal(tiempo_estimado, '2.00'),
            tiempo_real_horas=None,
            tiempo_extra_horas=Decimal('0.00'),
            precio_base_servicio=limpiar_decimal(precio_base, '0.00'),
            precio_por_tiempo_extra=limpiar_decimal(precio_hora_extra, '0.00'),
            dieta_media=limpiar_decimal(dieta_media, '50.00'),
            notas=notas,
            contrato_pdf=contrato_pdf,
            estado='planificado'
        )

        messages.success(request, f"¡Evento '{evento.nombre}' creado en fase de convocatoria! Añade ahora los músicos participantes.")
        return redirect('eventos:detalle', evento_id=evento.id)

    clientes = Cliente.objects.all()
    return render(request, 'eventos/crear.html', {'clientes': clientes})


@require_POST
def toggle_confirmacion(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    convocatoria.confirmado = not convocatoria.confirmado
    convocatoria.save()
    estado_str = "CONFIRMÓ ASISTENCIA" if convocatoria.confirmado else "PENDIENTE DE CONFIRMAR"
    messages.success(request, f"{convocatoria.musico.nombre_completo}: {estado_str}")
    return redirect('eventos:detalle', evento_id=convocatoria.evento.id)


@require_POST
def toggle_asistencia(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    if convocatoria.evento.estado != 'finalizado':
        messages.error(request, "La asistencia real solo puede validarse una vez la actuación ha finalizado.")
        return redirect('eventos:detalle', evento_id=convocatoria.evento.id)

    convocatoria.asistio = not convocatoria.asistio
    convocatoria.save()
    estado_str = "ASISTIÓ REALMENTE" if convocatoria.asistio else "FALTA / NO ASISTIÓ"
    messages.success(request, f"{convocatoria.musico.nombre_completo} marcado como: {estado_str}")
    return redirect('eventos:detalle', evento_id=convocatoria.evento.id)


@require_POST
def toggle_pago_dieta(request, convocatoria_id):
    convocatoria = get_object_or_404(Convocatoria, id=convocatoria_id)
    if convocatoria.evento.estado != 'finalizado':
        messages.error(request, "Las dietas solo pueden liquidarse una vez finalizado el evento.")
        return redirect('eventos:detalle', evento_id=convocatoria.evento.id)

    if not convocatoria.asistio:
        messages.error(request, "No se puede pagar la dieta a un músico que no asistió al bolo.")
        return redirect('eventos:detalle', evento_id=convocatoria.evento.id)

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
    if transporte.evento.estado != 'finalizado':
        messages.error(request, "El transporte solo puede liquidarse tras finalizar el evento.")
        return redirect('eventos:detalle', evento_id=transporte.evento.id)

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

    if dieta_manual and dieta_manual.strip():
        dieta = limpiar_decimal(dieta_manual, '0.00')
    else:
        dieta = evento.calcular_dieta_musico(musico, instrumento)

    Convocatoria.objects.create(
        evento=evento,
        musico=musico,
        instrumento_asignado=instrumento,
        dieta_asignada=dieta,
        confirmado=True,
        asistio=False,
        pagado=False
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
    
    tarifa = limpiar_decimal(precio_km, str(ConfiguracionGeneral.get_solo().precio_km_defecto))

    Transporte.objects.create(
        evento=evento,
        conductor=conductor,
        kilometros=limpiar_decimal(kilometros, '0.00'),
        precio_km=tarifa,
        notas=notas,
        pagado=False
    )

    messages.success(request, f"Vehículo asignado a {conductor.nombre_completo}.")
    return redirect('eventos:detalle', evento_id=evento.id)


@require_POST
def finalizar_evento(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    horas_extras_str = request.POST.get('horas_extras')
    tiempo_real_str = request.POST.get('tiempo_real_horas')

    if horas_extras_str is not None and horas_extras_str.strip():
        horas_extras = limpiar_decimal(horas_extras_str, '0.00')
        if horas_extras < Decimal('0.00'):
            horas_extras = Decimal('0.00')
        evento.tiempo_extra_horas = horas_extras
        evento.tiempo_real_horas = evento.tiempo_estimado_horas + horas_extras
    elif tiempo_real_str and tiempo_real_str.strip():
        tiempo_real = limpiar_decimal(tiempo_real_str, str(evento.tiempo_estimado_horas))
        evento.tiempo_real_horas = tiempo_real
        if tiempo_real > evento.tiempo_estimado_horas:
            evento.tiempo_extra_horas = tiempo_real - evento.tiempo_estimado_horas
        else:
            evento.tiempo_extra_horas = Decimal('0.00')
    else:
        evento.tiempo_real_horas = evento.tiempo_estimado_horas
        evento.tiempo_extra_horas = Decimal('0.00')

    evento.estado = 'finalizado'
    evento.save()

    # Al finalizar, marcar por defecto a los que habían confirmado como asistentes reales (la dirección puede ajustar faltas de última hora)
    evento.convocatorias.filter(confirmado=True).update(asistio=True)

    # Actualizar el cobro del cliente sumando las horas extras generadas
    cobro = evento.cobros.first()
    if cobro:
        cobro.importe = evento.total_a_cobrar_cliente
        cobro.save()
    else:
        from tesoreria.models import CobroCliente
        CobroCliente.objects.create(
            evento=evento,
            importe=evento.total_a_cobrar_cliente,
            cobrado=False
        )

    extra_coste = (evento.tiempo_extra_horas * evento.precio_por_tiempo_extra).quantize(Decimal('0.01'))
    extra_msg = f" con {evento.tiempo_extra_horas} h extras (+{extra_coste} €)" if evento.tiempo_extra_horas > 0 else ""
    messages.success(request, f"¡Bolo '{evento.nombre}' FINALIZADO! Duración: {evento.tiempo_real_horas} h{extra_msg}. Total a cobrar: {evento.total_a_cobrar_cliente} €. Asistencias y dietas desbloqueadas.")
    return redirect('eventos:detalle', evento_id=evento.id)
