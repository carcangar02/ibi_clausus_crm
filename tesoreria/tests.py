import tempfile
from decimal import Decimal
from datetime import date
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from clientes.models import Cliente
from eventos.models import Evento
from tesoreria.models import CobroCliente, GastoMaterial


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class TesoreriaModelAndViewsTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create_user(username="director_tes", password="secret", is_staff=True))
        self.cliente = Cliente.objects.create(nombre="Mayordomía de San Blas", tipo="asociacion")
        self.evento = Evento.objects.create(
            nombre="Concierto Festero",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="20:00",
            estado="finalizado"
        )

        self.cobro1 = CobroCliente.objects.create(
            evento=self.evento,
            importe=Decimal('1200.00'),
            cobrado=True,
            fecha_cobro=date.today()
        )
        self.cobro2 = CobroCliente.objects.create(
            evento=self.evento,
            importe=Decimal('400.00'),
            cobrado=False
        )

        self.gasto1 = GastoMaterial.objects.create(
            concepto="Cañas de clarinete y parches",
            proveedor="Musical Ibi",
            fecha=date.today(),
            importe=Decimal('85.50'),
            evento=self.evento,
            pagado=True
        )

    def test_panel_tesoreria_calculos(self):
        response = self.client.get(reverse('tesoreria:panel'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_cobrado'], Decimal('1200.00'))
        self.assertEqual(response.context['total_pendiente_cobro'], Decimal('400.00'))
        self.assertEqual(response.context['total_gastos_material'], Decimal('85.50'))
        self.assertEqual(response.context['saldo_real_caja'], Decimal('1114.50'))

    def test_crear_gasto_con_pdf(self):
        url = reverse('tesoreria:crear_gasto')
        dummy_ticket = SimpleUploadedFile("ticket_reparacion.pdf", b"%PDF-1.4 factura luthier", content_type="application/pdf")
        data = {
            'concepto': 'Reparación de tudel de saxofón',
            'proveedor': 'Luthier Valencia',
            'fecha': str(date.today()),
            'importe': '135,00',
            'evento_id': str(self.evento.id),
            'pagado': 'on',
            'factura_ticket_pdf': dummy_ticket,
            'notas': 'Gasto urgente pre-bolo'
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse('tesoreria:panel'))

        nuevo_gasto = GastoMaterial.objects.get(concepto='Reparación de tudel de saxofón')
        self.assertEqual(nuevo_gasto.importe, Decimal('135.00'))
        self.assertEqual(nuevo_gasto.evento, self.evento)
        self.assertTrue(bool(nuevo_gasto.factura_ticket_pdf))

    def test_toggle_cobro_cliente(self):
        url = reverse('tesoreria:toggle_cobro', args=[self.cobro2.id])
        
        # Estaba pendiente (cobrado=False) -> debe pasar a True
        response = self.client.post(url)
        self.assertRedirects(response, reverse('tesoreria:panel'))

        self.cobro2.refresh_from_db()
        self.assertTrue(self.cobro2.cobrado)
        self.assertEqual(self.cobro2.fecha_cobro, date.today())

        # Volvemos a alternar -> pasa a False y fecha_cobro=None
        self.client.post(url)
        self.cobro2.refresh_from_db()
        self.assertFalse(self.cobro2.cobrado)
        self.assertIsNone(self.cobro2.fecha_cobro)
