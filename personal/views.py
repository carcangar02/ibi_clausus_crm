from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from datetime import date
from .models import Musico, Instrumento


def lista_musicos(request):
    familia = request.GET.get('familia', 'todas')
    busqueda = request.GET.get('q', '').strip()

    musicos = Musico.objects.select_related('instrumento_principal').all()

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

    # Liquidar dietas pendientes
    convocatorias_pendientes = musico.convocatorias.filter(asistio=True, pagado=False)
    dietas_liquidadas = convocatorias_pendientes.count()
    convocatorias_pendientes.update(pagado=True, fecha_pago=hoy)

    # Liquidar transportes pendientes
    transportes_pendientes = musico.transportes_conducidos.filter(pagado=False)
    transportes_liquidados = transportes_pendientes.count()
    transportes_pendientes.update(pagado=True, fecha_pago=hoy)

    messages.success(
        request,
        f"Liquidación completa realizada a {musico.nombre_completo}: {dietas_liquidadas} dietas y {transportes_liquidados} transportes abonados."
    )
    return redirect('personal:lista')
