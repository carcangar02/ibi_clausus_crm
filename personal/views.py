from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from .models import Musico, Instrumento
from eventos.models import Convocatoria, Transporte


def lista_musicos(request):
    familia = request.GET.get('familia', 'todas')
    busqueda = request.GET.get('q', '').strip()

    musicos = Musico.objects.filter(activo=True).select_related('instrumento_principal')

    if familia != 'todas':
        musicos = musicos.filter(instrumento_principal__familia=familia)

    if busqueda:
        musicos = musicos.filter(
            nombre__icontains=busqueda
        ) | musicos.filter(
            apellidos__icontains=busqueda
        ) | musicos.filter(
            instrumento_principal__nombre__icontains=busqueda
        )

    context = {
        'musicos': musicos,
        'familia_actual': familia,
        'busqueda': busqueda,
    }
    return render(request, 'personal/lista.html', context)


def crear_musico(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        apellidos = request.POST.get('apellidos')
        instrumento_id = request.POST.get('instrumento_id')
        es_superior = request.POST.get('es_superior') == 'on'
        rendimiento = request.POST.get('rendimiento', '5')
        telefono = request.POST.get('telefono', '')
        notas = request.POST.get('notas', '')

        instrumento = get_object_or_404(Instrumento, id=instrumento_id)

        musico = Musico.objects.create(
            nombre=nombre,
            apellidos=apellidos,
            instrumento_principal=instrumento,
            es_superior=es_superior,
            rendimiento=int(rendimiento),
            telefono=telefono,
            notas=notas,
            activo=True
        )

        messages.success(request, f"Músico '{musico.nombre_completo}' dado de alta exitosamente.")
        return redirect('personal:lista')

    instrumentos = Instrumento.objects.all()
    return render(request, 'personal/crear.html', {'instrumentos': instrumentos})


@require_POST
def liquidar_musico(request, musico_id):
    musico = get_object_or_404(Musico, id=musico_id)
    hoy = date.today()

    justificante_pdf = request.FILES.get('justificante_pdf')
    es_excepcion = request.POST.get('es_excepcion') == '1'

    # Validación: O hay PDF o se ha marcado explícitamente la excepción
    if not justificante_pdf and not es_excepcion:
        messages.error(
            request,
            f"No se ha liquidado a {musico.nombre_completo}: es obligatorio adjuntar el PDF del justificante firmado por el músico, o pulsar 'Liquidar sin justificante (Excepción)'."
        )
        return redirect('personal:lista')

    # Obtener dietas y transportes pendientes
    convocatorias_pendientes = musico.convocatorias.filter(asistio=True, pagado=False)
    transportes_pendientes = musico.transportes_conducidos.filter(pagado=False)

    num_dietas = convocatorias_pendientes.count()
    num_transp = transportes_pendientes.count()

    if num_dietas == 0 and num_transp == 0:
        messages.warning(request, f"{musico.nombre_completo} no tiene saldos pendientes de cobro.")
        return redirect('personal:lista')

    # Liquidar y asignar el archivo si se adjuntó
    for c in convocatorias_pendientes:
        c.pagado = True
        c.fecha_pago = hoy
        if justificante_pdf:
            c.justificante_pago_pdf = justificante_pdf
        c.save()

    for t in transportes_pendientes:
        t.pagado = True
        t.fecha_pago = hoy
        if justificante_pdf:
            t.comprobante_pdf = justificante_pdf
        t.save()

    tipo_liq = "con justificante PDF firmado" if justificante_pdf else "SIN JUSTIFICANTE (Excepción autorizada)"
    messages.success(
        request,
        f"Liquidación completada a {musico.nombre_completo} ({tipo_liq}): {num_dietas} dietas y {num_transp} viajes saldados."
    )
    return redirect('personal:lista')


@require_POST
def subir_justificante_musico(request, musico_id):
    musico = get_object_or_404(Musico, id=musico_id)
    justificante_pdf = request.FILES.get('justificante_pdf')
    convocatoria_id = request.POST.get('convocatoria_id')

    if not justificante_pdf:
        messages.error(request, "No se seleccionó ningún archivo PDF.")
        return redirect('personal:lista')

    if convocatoria_id:
        c = get_object_or_404(Convocatoria, id=convocatoria_id, musico=musico)
        c.justificante_pago_pdf = justificante_pdf
        c.save()
        messages.success(request, f"Justificante asignado a la actuación '{c.evento.nombre}' de {musico.nombre_completo}.")
    else:
        # Asignar a la última convocatoria del músico
        ultima_c = musico.convocatorias.filter(asistio=True).order_by('-evento__fecha').first()
        if ultima_c:
            ultima_c.justificante_pago_pdf = justificante_pdf
            ultima_c.save()
            messages.success(request, f"Justificante guardado y vinculado a '{ultima_c.evento.nombre}' para {musico.nombre_completo}.")
        else:
            messages.warning(request, "El músico no tiene actuaciones finalizadas a las que vincular el justificante.")

    return redirect('personal:lista')


@require_POST
def eliminar_musico(request, musico_id):
    musico = get_object_or_404(Musico, id=musico_id)
    confirmacion = request.POST.get('confirmacion', '').strip().upper()

    if confirmacion != 'ELIMINAR':
        messages.error(request, f"Baja cancelada: Debes escribir exactamente la palabra 'ELIMINAR' para confirmar la baja de {musico.nombre_completo}.")
        return redirect('personal:lista')

    nombre = musico.nombre_completo
    # Si tiene historial de eventos, hacemos baja lógica (activo=False) para no corromper balances pasados
    if musico.convocatorias.exists() or musico.transportes_conducidos.exists():
        musico.activo = False
        musico.save()
        messages.success(request, f"Músico '{nombre}' dado de baja de la plantilla activa (su historial económico se mantiene a salvo).")
    else:
        musico.delete()
        messages.success(request, f"Músico '{nombre}' eliminado definitivamente.")

    return redirect('personal:lista')
