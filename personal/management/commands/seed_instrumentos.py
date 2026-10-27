from django.core.management.base import BaseCommand
from personal.models import Instrumento
from eventos.models import ConfiguracionGeneral


class Command(BaseCommand):
    help = 'Inicializa los instrumentos estándar de una banda y las tarifas por defecto'

    def handle(self, *args, **options):
        # Configuración de tarifas base
        config = ConfiguracionGeneral.get_solo()
        self.stdout.write(self.style.SUCCESS(f"Configuración cargada: {config}"))

        instrumentos = [
            # Maderas
            ('Flauta Travesera', 'maderas', 50.00),
            ('Oboe', 'maderas', 50.00),
            ('Clarinete', 'maderas', 50.00),
            ('Clarinete Bajo', 'maderas', 55.00),
            ('Saxofón Alto', 'maderas', 50.00),
            ('Saxofón Tenor', 'maderas', 50.00),
            ('Saxofón Barítono', 'maderas', 55.00),
            ('Fagot', 'maderas', 55.00),
            
            # Metales
            ('Trompeta', 'metales', 50.00),
            ('Fliscorno', 'metales', 50.00),
            ('Trompa', 'metales', 50.00),
            ('Trombón', 'metales', 50.00),
            ('Bombardino', 'metales', 50.00),
            ('Tuba', 'metales', 55.00),
            
            # Percusión
            ('Caja / Batería', 'percusion', 60.00),
            ('Bombo y Platos', 'percusion', 60.00),
            ('Timbales', 'percusion', 65.00),
            ('Percusión Accesoria / Mallets', 'percusion', 60.00),
        ]

        creados = 0
        for nombre, familia, dieta in instrumentos:
            obj, created = Instrumento.objects.get_or_create(
                nombre=nombre,
                defaults={'familia': familia, 'dieta_sugerida': dieta}
            )
            if created:
                creados += 1

        self.stdout.write(self.style.SUCCESS(f"Se crearon {creados} instrumentos musicales."))
