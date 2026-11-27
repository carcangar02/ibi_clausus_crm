from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.urls import reverse
from clientes.models import Cliente
from eventos.models import Evento
from tesoreria.models import CobroCliente


class ClienteModelAndViewsTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create_user(username="director_cli", password="secret", is_staff=True))
        self.cliente1 = Cliente.objects.create(
            nombre="Ayuntamiento de Alicante",
            tipo="ayuntamiento",
            cif_nif="P0301400J"
        )
        self.cliente2 = Cliente.objects.create(
            nombre="Cofradía de San Juan",
            tipo="cofradia",
            cif_nif="G03999999"
        )

        # Crear evento: la señal post_save genera automáticamente el cobro base de 1500.00
        self.evento1 = Evento.objects.create(
            nombre="Cabalgata de Reyes",
            cliente=self.cliente1,
            fecha=date.today(),
            hora_inicio="17:00",
            precio_base_servicio=Decimal('1500.00'),
            estado="finalizado"
        )
        
        # Ajustamos el cobro autogenerado como primer pago cobrado (1000€)
        cobro_auto = self.evento1.cobros.first()
        cobro_auto.importe = Decimal('1000.00')
        cobro_auto.cobrado = True
        cobro_auto.fecha_cobro = date.today()
        cobro_auto.save()

        # Segundo plazo pendiente (500€)
        CobroCliente.objects.create(
            evento=self.evento1,
            importe=Decimal('500.00'),
            cobrado=False
        )

    def test_cliente_propiedades_financieras(self):
        self.assertEqual(self.cliente1.total_facturado, Decimal('1500.00'))
        self.assertEqual(self.cliente1.total_cobrado, Decimal('1000.00'))
        self.assertEqual(self.cliente1.total_pendiente, Decimal('500.00'))

        # Cliente 2 sin bolos
        self.assertEqual(self.cliente2.total_facturado, Decimal('0.00'))
        self.assertEqual(self.cliente2.total_pendiente, Decimal('0.00'))

    def test_lista_clientes_y_filtro_tipo(self):
        # Listado completo
        response = self.client.get(reverse('clientes:lista'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ayuntamiento de Alicante")
        self.assertContains(response, "Cofradía de San Juan")

        # Filtro por tipo ayuntamiento
        response_ayto = self.client.get(reverse('clientes:lista'), {'tipo': 'ayuntamiento'})
        self.assertContains(response_ayto, "Ayuntamiento de Alicante")
        self.assertNotContains(response_ayto, "Cofradía de San Juan")

    def test_detalle_cliente(self):
        response = self.client.get(reverse('clientes:detalle', args=[self.cliente1.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ayuntamiento de Alicante")
        self.assertContains(response, "Cabalgata de Reyes")

    def test_crear_cliente(self):
        url = reverse('clientes:crear')
        data = {
            'nombre': 'Sociedad de Fiestas de San Antón',
            'cif_nif': 'G12345678',
            'tipo': 'asociacion',
            'telefono': '654321987',
            'email': 'sananton@fiestas.es',
            'direccion': 'Plaza Mayor, 1',
            'notas': 'Entidad muy formal'
        }
        response = self.client.post(url, data)
        nuevo_cliente = Cliente.objects.get(nombre='Sociedad de Fiestas de San Antón')
        self.assertRedirects(response, reverse('clientes:detalle', args=[nuevo_cliente.id]))
        self.assertEqual(nuevo_cliente.tipo, 'asociacion')
