from django.core.management.base import BaseCommand
from datetime import date, time, timedelta
from decimal import Decimal
from clientes.models import Cliente
from personal.models import Instrumento, Musico
from eventos.models import Evento, Convocatoria, Transporte, ConfiguracionGeneral
from tesoreria.models import CobroCliente, GastoMaterial


class Command(BaseCommand):
    help = 'Genera datos de demostración coherentes con el ciclo de vida de los bolos'

    def handle(self, *args, **options):
        self.stdout.write("Limpiando y regenerando datos de prueba coherentes...")

        # Limpiar datos previos de prueba para evitar inconsistencias
        GastoMaterial.objects.all().delete()
        CobroCliente.objects.all().delete()
        Transporte.objects.all().delete()
        Convocatoria.objects.all().delete()
        Evento.objects.all().delete()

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

        hoy = date.today()

        # =========================================================================
        # BOLO 1: FUTURO / PLANIFICADO (Convocatoria Abierta)
        # =========================================================================
        fecha_futura = hoy + timedelta(days=5)
        evento_abierto = Evento.objects.create(
            nombre="Procesión Magna y Pasacalles Patronal",
            cliente=ayto,
            fecha=fecha_futura,
            hora_citacion=time(17, 30),
            hora_inicio=time(18, 0),
            lugar='Plaza Mayor y Calles del Casco Antiguo',
            tiempo_estimado_horas=Decimal('2.50'),
            tiempo_real_horas=None,
            tiempo_extra_horas=Decimal('0.00'),
            precio_base_servicio=Decimal('1500.00'),
            precio_por_tiempo_extra=Decimal('200.00'),
            estado='planificado',
            notas='Uniforme oficial de gala. Convocatoria en marcha para confirmar plantilla.'
        )

        # Músicos convocados (en fase de confirmación, NINGUNO ha asistido aún ni cobrado)
        Convocatoria.objects.create(evento=evento_abierto, musico=m1, instrumento_asignado=clarinete, confirmado=True, asistio=False, pagado=False)
        Convocatoria.objects.create(evento=evento_abierto, musico=m2, instrumento_asignado=trompeta, confirmado=True, asistio=False, pagado=False)
        Convocatoria.objects.create(evento=evento_abierto, musico=m3, instrumento_asignado=tuba, confirmado=True, asistio=False, pagado=False)
        Convocatoria.objects.create(evento=evento_abierto, musico=m4, instrumento_asignado=caja, confirmado=True, asistio=False, pagado=False)
        Convocatoria.objects.create(evento=evento_abierto, musico=m5, instrumento_asignado=bombo, confirmado=False, asistio=False, pagado=False)

        # Coche designado (pendiente de realizar viaje)
        Transporte.objects.create(
            evento=evento_abierto,
            conductor=m3,
            kilometros=Decimal('45.00'),
            precio_km=Decimal('0.250'),
            pagado=False,
            notas='Llevará la tuba y recogerá a 3 músicos'
        )

        # =========================================================================
        # BOLO 2: PASADO / FINALIZADO (Completado, Asistencias Validadas y Pagado)
        # =========================================================================
        fecha_pasada = hoy - timedelta(days=20)
        evento_finalizado = Evento.objects.create(
            nombre="Concierto de Cuaresma",
            cliente=cofradia,
            fecha=fecha_pasada,
            hora_citacion=time(19, 30),
            hora_inicio=time(20, 0),
            lugar='Teatro Principal de la Ciudad',
            tiempo_estimado_horas=Decimal('2.00'),
            tiempo_real_horas=Decimal('2.50'),
            tiempo_extra_horas=Decimal('0.50'),
            precio_base_servicio=Decimal('1200.00'),
            precio_por_tiempo_extra=Decimal('200.00'),
            estado='finalizado',
            notas='La actuación se alargó 30 minutos por bises pedidos por el público.'
        )

        # Convocados que asistieron y ya fueron liquidados
        Convocatoria.objects.create(evento=evento_finalizado, musico=m1, instrumento_asignado=clarinete, confirmado=True, asistio=True, pagado=True, fecha_pago=fecha_pasada)
        Convocatoria.objects.create(evento=evento_finalizado, musico=m2, instrumento_asignado=trompeta, confirmado=True, asistio=True, pagado=True, fecha_pago=fecha_pasada)
        Convocatoria.objects.create(evento=evento_finalizado, musico=m3, instrumento_asignado=tuba, confirmado=True, asistio=True, pagado=True, fecha_pago=fecha_pasada)
        Convocatoria.objects.create(evento=evento_finalizado, musico=m4, instrumento_asignado=caja, confirmado=True, asistio=True, pagado=True, fecha_pago=fecha_pasada)

        # Transporte liquidado
        Transporte.objects.create(
            evento=evento_finalizado,
            conductor=m3,
            kilometros=Decimal('30.00'),
            precio_km=Decimal('0.250'),
            pagado=True,
            fecha_pago=fecha_pasada,
            notas='Desplazamiento con instrumental pesado'
        )

        # Gasto de material imputado al concierto
        GastoMaterial.objects.create(
            concepto="Juego de parches para bombo y fieltros de platillos",
            proveedor='Instrumentos Musicales Madrid S.L.',
            fecha=fecha_pasada,
            importe=Decimal('85.50'),
            evento=evento_finalizado,
            pagado=True,
            notas='Adquirido para la percusión del concierto'
        )

        # Marcar cobro del evento finalizado como completado
        cobro_finalizado = evento_finalizado.cobros.first()
        if cobro_finalizado:
            cobro_finalizado.cobrado = True
            cobro_finalizado.fecha_cobro = fecha_pasada
            cobro_finalizado.save()

        self.stdout.write(self.style.SUCCESS("¡Datos de prueba coherentes generados exitosamente!"))
