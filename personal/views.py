import re
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from .models import Musico, Instrumento
from eventos.models import Convocatoria, Transporte


def parsear_cluster_whatsapp(texto_raw):
    phone_pattern = re.compile(r'(\+?\d[\d\s\-\.\(\)]{7,}\d)')
    meta_keywords = ['admin. del grupo', 'administrador', 'admin', 'tú', 'tu', 'creó el grupo', 'añadió a', 'cambió el icono', 'mensajes temporales']

    lineas = [l.strip() for l in texto_raw.splitlines() if l.strip()]
    lineas_limpias = []
    for l in lineas:
        l_lower = l.lower()
        if any(kw in l_lower for kw in meta_keywords) and not phone_pattern.search(l):
            continue
        if l.startswith('~') and not phone_pattern.search(l):
            continue
        lineas_limpias.append(l)

    # Expandir líneas con comas si contienen múltiples números
    lineas_finales = []
    for l in lineas_limpias:
        if ',' in l and len(phone_pattern.findall(l)) > 1:
            lineas_finales.extend([t.strip() for t in l.split(',') if t.strip()])
        else:
            lineas_finales.append(l)

    contactos = []
    i = 0
    while i < len(lineas_finales):
        linea = lineas_finales[i]
        match = phone_pattern.search(linea)
        if match:
            raw_phone = match.group(1).strip()
            tel_limpio = re.sub(r'[^\d+]', '', raw_phone)
            rem = linea.replace(raw_phone, '').strip(' :-\t()[]~')

            nombre_encontrado = ''
            if rem and not any(kw in rem.lower() for kw in meta_keywords):
                nombre_encontrado = rem
            elif i > 0:
                prev = lineas_finales[i-1]
                if not phone_pattern.search(prev) and not any(kw in prev.lower() for kw in meta_keywords):
                    nombre_encontrado = prev.strip(' :-\t()[]~')

            contactos.append({'nombre': nombre_encontrado, 'telefono': tel_limpio})
        i += 1

    return contactos


def importar_whatsapp(request):
    if request.method == 'POST':
        cluster = request.POST.get('cluster_whatsapp', '').strip()
        instrumento_id = request.POST.get('instrumento_id')

        if not cluster:
            messages.error(request, "El bloque de texto de WhatsApp no puede estar vacío.")
            return redirect('personal:importar_whatsapp')

        if instrumento_id:
            instrumento_defecto = get_object_or_404(Instrumento, id=instrumento_id)
        else:
            instrumento_defecto, _ = Instrumento.objects.get_or_create(
                nombre="Sin Asignar",
                defaults={'familia': 'otro', 'dieta_sugerida': Decimal('50.00')}
            )

        contactos = parsear_cluster_whatsapp(cluster)
        if not contactos:
            messages.error(request, "No se detectó ningún número de teléfono válido en el texto introducido.")
            return redirect('personal:importar_whatsapp')

        # Obtener teléfonos existentes (comparando últimos 9 dígitos)
        existentes = set()
        for m in Musico.objects.exclude(telefono=''):
            digitos = re.sub(r'\D', '', m.telefono)
            if len(digitos) >= 9:
                existentes.add(digitos[-9:])

        importados = 0
        omitidos = 0
        vistos_en_lote = set()

        for c in contactos:
            tel = c['telefono']
            digitos_tel = re.sub(r'\D', '', tel)
            clave_comp = digitos_tel[-9:] if len(digitos_tel) >= 9 else digitos_tel

            if clave_comp in existentes or clave_comp in vistos_en_lote:
                omitidos += 1
                continue

            vistos_en_lote.add(clave_comp)

            # Nombre y apellidos
            nombre_raw = c['nombre'].strip()
            if nombre_raw:
                partes = nombre_raw.split()
                nombre = partes[0]
                apellidos = " ".join(partes[1:]) if len(partes) > 1 else ""
            else:
                nombre = "Músico"
                apellidos = tel

            Musico.objects.create(
                nombre=nombre,
                apellidos=apellidos,
                telefono=tel,
                instrumento_principal=instrumento_defecto,
                es_superior=False,
                rendimiento=5,
                activo=True,
                notas="Importado en lote desde WhatsApp"
            )
            importados += 1

        if importados > 0:
            msg = f"Se han importado con éxito {importados} músico(s) a la plantilla."
            if omitidos > 0:
                msg += f" ({omitidos} omitido(s) por teléfono ya existente o duplicado)."
            messages.success(request, msg)
        else:
            messages.warning(request, f"No se importó ningún músico nuevo: todos los números ({omitidos}) ya estaban registrados.")

        return redirect('personal:lista')

    instrumentos = Instrumento.objects.all()
    return render(request, 'personal/importar_whatsapp.html', {'instrumentos': instrumentos})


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
