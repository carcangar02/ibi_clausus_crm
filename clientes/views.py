from django.shortcuts import render, redirect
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
        return redirect('clientes:lista')

    return render(request, 'clientes/crear.html')
