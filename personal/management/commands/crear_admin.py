from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Crea un usuario administrador inicial para la dirección si no existe'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin', help='Nombre de usuario')
        parser.add_argument('--password', default='admin1234', help='Contraseña del administrador')
        parser.add_argument('--email', default='admin@ibiclausus.local', help='Correo del administrador')

    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']
        password = options['password']
        email = options['email']

        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username=username, email=email, password=password)
            self.stdout.write(self.style.SUCCESS(f"Superusuario '{username}' creado exitosamente."))
        else:
            self.stdout.write(self.style.WARNING(f"El usuario '{username}' ya existe."))
