from django.core.management.base import BaseCommand
from datetime import date, time
from decimal import Decimal
from clientes.models import Cliente
from personal.models import Instrumento, Musico
from eventos.models import Evento, Convocatoria, Transporte, ConfiguracionGeneral
from tesoreria.models import GastoMaterial


class Command(BaseCommand):
    help = 'Genera datos de demostración realistas para pruebas locales'

    def handle(self, *args, **options):
        self.stdout.write("Generando datos de prueba...")

        # 1. Clientes
        ayto, _ = Cliente.objects.get_or_create(
            nombre="Ayuntamiento de Villamúsica",
            defaults={
                'tipo': 'ayuntamiento',
                'cif_nif': 'P-2800001A',
                'telefono': '912345678',
                'email': 'festejos@villamusica.es',
                'direccion': 'Plaza Mayor 1, Villamúsica'
            }
        )

        cofradia, _ = Cliente.objects.get_or_create(
            nombre="Hermandad del Santo Sepulcro",
            defaults={
                'tipo': 'cofradia',
                'cif_nif': 'G-12345678',
                'telefono': '600112233',
                'email': 'secretaria@santosepulcro.org',
                'direccion': 'Calle Mayor 12'
            }
        )

        # 2. Músicos
        clarinete = Instrumento.objects.filter(nombre__icontains='Clarinete').first()
        trompeta = Instrumento.objects.filter(nombre__icontains='Trompeta').first()
        tuba = Instrumento.objects.filter(nombre__icontains='Tuba').first()
        caja = Instrumento.objects.filter(nombre__icontains='Caja').first()
        bombo = Instrumento.objects.filter(nombre__icontains='Bombo').first()

        m1, _ = Musico.objects.get_or_create(
            nombre="Carlos", apellidos="Cantos",
            defaults={'instrumento_principal': clarinete, 'es_superior': True, 'rendimiento': 10, 'telefono': '611000111'}
        )
        m2, _ = Musico.objects.get_or_create(
            nombre="Alejandro", apellidos="García",
            defaults={'instrumento_principal': trompeta, 'es_superior': False, 'rendimiento': 8, 'telefono': '622000222'}
        )
        m3, _ = Musico.objects.get_or_create(
            nombre="Marcos", apellidos="López",
            defaults={'instrumento_principal': tuba, 'es_superior': True, 'rendimiento': 9, 'telefono': '633000333'}
        )
        m4, _ = Musico.objects.get_or_create(
            nombre="David", apellidos="Martínez",
            defaults={'instrumento_principal': caja, 'es_superior': False, 'rendimiento': 7, 'telefono': '644000444'}
        )
        m5, _ = Musico.objects.get_or_create(
            nombre="Lucía", apellidos="Navarro",
            defaults={'instrumento_principal': bombo, 'es_superior': False, 'rendimiento': 8, 'telefono': '655000555'}
        )

        # 3. Evento
        evento, _ = Evento.objects.get_or_create(
            nombre="Procesión Magna y Pasacalles Patronal",
            defaults={
                'cliente': ayto,
                'fecha': date.today(),
                'hora_citacion': time(17, 30),
                'hora_inicio': time(18, 0),
                'lugar': 'Plaza Mayor y Calles del Casco Antiguo',
                'tiempo_estimado_horas': Decimal('2.50'),
                'tiempo_real_horas': Decimal('3.00'),
                'tiempo_extra_horas': Decimal('0.50'),
                'precio_base_servicio': Decimal('1500.00'),
                'precio_por_tiempo_extra': Decimal('200.00'),
                'estado': 'planificado',
                'notas': 'Uniforme oficial de gala. Quedada en el local para afinación previa.'
            }
        )

        # 4. Convocatorias
        Convocatoria.objects.get_or_create(
            evento=evento, musico=m1,
            defaults={'instrumento_asignado': clarinete, 'asistio': True, 'dieta_asignada': Decimal('50.00'), 'pagado': False}
        )
        Convocatoria.objects.get_or_create(
            evento=evento, musico=m2,
            defaults={'instrumento_asignado': trompeta, 'asistio': True, 'dieta_asignada': Decimal('50.00'), 'pagado': True, 'fecha_pago': date.today()}
        )
        Convocatoria.objects.get_or_create(
            evento=evento, musico=m3,
            defaults={'instrumento_asignado': tuba, 'asistio': True, 'dieta_asignada': Decimal('55.00'), 'pagado': False}
        )
        Convocatoria.objects.get_or_create(
            evento=evento, musico=m4,
            defaults={'instrumento_asignado': caja, 'asistio': True, 'dieta_asignada': Decimal('60.00'), 'pagado': False}
        )
        Convocatoria.objects.get_or_create(
            evento=evento, musico=m5,
            defaults={'instrumento_asignado': bombo, 'asistio': True, 'dieta_asignada': Decimal('60.00'), 'pagado': False}
        )

        # 5. Transporte (Vehículo aportado por Marcos López)
        Transporte.objects.get_or_create(
            evento=evento, conductor=m3,
            defaults={'kilometros': Decimal('45.00'), 'precio_km': Decimal('0.250'), 'pagado': False, 'notas': 'Transporta la tuba y a 3 músicos'}
        )

        # 6. Gasto de Material
        GastoMaterial.objects.get_or_create(
            concepto="Juego de parches para bombo y fieltros de platillos",
            defaults={
                'proveedor': 'Instrumentos Musicales Madrid S.L.',
                'fecha': date.today(),
                'importe': Decimal('85.50'),
                'evento': evento,
                'pagado': True,
                'notas': 'Comprado específicamente para la procesión magna'
            }
        )

        self.stdout.write(self.style.SUCCESS("¡Datos de demostración cargados exitosamente!"))
