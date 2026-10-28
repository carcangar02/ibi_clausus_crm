from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Cliente


def lista_clientes(request):
    tipo = request.GET.get('tipo', 'todos')
    clientes = Cliente.objects.prefetch_related('eventos__cobros').all()

    if tipo != 'todos':
        clientes = clientes.filter(tipo=tipo)

    context = {
        'clientes': clientes,
        'tipo_actual': tipo,
    }
    return render(request, 'clientes/lista.html', context)


def detalle_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente.objects.prefetch_related('eventos__cobros'), id=cliente_id)
    eventos = cliente.eventos.all().order_by('-fecha')

    context = {
        'cliente': cliente,
        'eventos': eventos,
    }
    return render(request, 'clientes/detalle.html', context)


def crear_cliente(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        cif_nif = request.POST.get('cif_nif', '')
        tipo = request.POST.get('tipo', 'asociacion')
        telefono = request.POST.get('telefono', '')
        email = request.POST.get('email', '')
        direccion = request.POST.get('direccion', '')
        notas = request.POST.get('notas', '')

        cliente = Cliente.objects.create(
            nombre=nombre,
            cif_nif=cif_nif,
            tipo=tipo,
            telefono=telefono,
            email=email,
            direccion=direccion,
            notas=notas
        )

        messages.success(request, f"Cliente/Entidad '{cliente.nombre}' registrado correctamente.")
        return redirect('clientes:detalle', cliente_id=cliente.id)

    return render(request, 'clientes/crear.html')
