import tempfile
from decimal import Decimal
from datetime import date
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from personal.models import Instrumento, Musico
from clientes.models import Cliente
from eventos.models import Evento, Convocatoria, Transporte
from tesoreria.models import GastoMaterial, CobroCliente


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class DocumentosViewsTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create_user(username="director_doc", password="secret", is_staff=True))
        self.cliente = Cliente.objects.create(nombre="Ayuntamiento de Castalla", tipo="ayuntamiento")
        self.inst = Instrumento.objects.create(nombre="Trombón", familia="metales")
        self.musico = Musico.objects.create(nombre="Elena", apellidos="Giménez", instrumento_principal=self.inst)

        self.evento_planificado = Evento.objects.create(
            nombre="Desfile Infantil",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="11:00",
            estado="planificado",
            precio_base_servicio=Decimal('600.00'),
            dieta_media=Decimal('50.00')
        )

        self.evento_finalizado = Evento.objects.create(
            nombre="Procesión Magna",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="19:00",
            estado="finalizado",
            precio_base_servicio=Decimal('1500.00'),
            dieta_media=Decimal('60.00'),
            tiempo_estimado_horas=Decimal('2.00'),
            tiempo_real_horas=Decimal('2.50'),
            tiempo_extra_horas=Decimal('0.50'),
            precio_por_tiempo_extra=Decimal('100.00')
        )

        # Convocatoria y transporte para el evento finalizado
        Convocatoria.objects.create(
            evento=self.evento_finalizado,
            musico=self.musico,
            instrumento_asignado=self.inst,
            dieta_asignada=Decimal('60.00'),
            asistio=True,
            pagado=True,
            justificante_pago_pdf=SimpleUploadedFile("recibi.pdf", b"%PDF-1.4 recibi", content_type="application/pdf")
        )

        Transporte.objects.create(
            evento=self.evento_finalizado,
            conductor=self.musico,
            kilometros=Decimal('40.00'),
            precio_km=Decimal('0.250')
        )

    def test_descarga_pdf_convocatoria_bloqueada_en_planificado(self):
        url = reverse('documentos:pdf_convocatoria', args=[self.evento_planificado.id])
        response = self.client.get(url)
        self.assertRedirects(response, reverse('eventos:detalle', args=[self.evento_planificado.id]))

    def test_descarga_pdf_convocatoria_permitida_en_finalizado(self):
        url = reverse('documentos:pdf_convocatoria', args=[self.evento_finalizado.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        content_disp = response['Content-Disposition'].lower()
        self.assertIn('inline', content_disp)
        self.assertIn('filename=', content_disp)
        self.assertTrue(len(response.content) > 500, "El PDF generado debe contener bytes de ReportLab")
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_descarga_pdf_memoria_evento(self):
        url = reverse('documentos:pdf_memoria_evento', args=[self.evento_finalizado.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        content_disp = response['Content-Disposition'].lower()
        self.assertIn('inline', content_disp)
        self.assertIn('filename=', content_disp)
        self.assertTrue(len(response.content) > 500)
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_archivo_documental_tabs(self):
        url = reverse('documentos:archivo')
        # Pestaña dietas
        response = self.client.get(url, {'seccion': 'dietas'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Elena Giménez")
        self.assertContains(response, "70,00 €")
        self.assertContains(response, "10,00 € km")
