import tempfile
from decimal import Decimal
from datetime import date
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from personal.models import Instrumento, Musico
from clientes.models import Cliente
from eventos.models import Evento, Convocatoria, Transporte


class PersonalModelTests(TestCase):
    def setUp(self):
        self.inst_flauta = Instrumento.objects.create(nombre="Flauta", familia="maderas", dieta_sugerida=Decimal('50.00'))
        self.inst_caja = Instrumento.objects.create(nombre="Caja", familia="percusion", dieta_sugerida=Decimal('40.00'))
        
        self.cliente = Cliente.objects.create(nombre="Ayuntamiento de Ibi", tipo="ayuntamiento")
        self.evento = Evento.objects.create(
            nombre="Concierto de Primavera",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="19:00",
            dieta_media=Decimal('60.00'),
            estado="finalizado"
        )

        self.musico_estandar = Musico.objects.create(
            nombre="Juan",
            apellidos="Pérez",
            instrumento_principal=self.inst_flauta,
            es_superior=False
        )

    def test_instrumento_es_percusion(self):
        self.assertFalse(self.inst_flauta.es_percusion)
        self.assertTrue(self.inst_caja.es_percusion)

    def test_musico_propiedades_balances(self):
        # Convocatoria 1: asistió y pagada
        Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico_estandar,
            instrumento_asignado=self.inst_flauta,
            dieta_asignada=Decimal('60.00'),
            asistio=True,
            pagado=True
        )
        # Transporte 1: realizado y pendiente de pago
        Transporte.objects.create(
            evento=self.evento,
            conductor=self.musico_estandar,
            kilometros=Decimal('100.00'),
            precio_km=Decimal('0.250'),
            pagado=False
        )

        self.assertEqual(self.musico_estandar.nombre_completo, "Juan Pérez")
        self.assertEqual(self.musico_estandar.total_asistencias, 1)
        self.assertEqual(self.musico_estandar.total_dietas_cobradas, Decimal('60.00'))
        self.assertEqual(self.musico_estandar.total_dietas_pendientes, Decimal('0.00'))
        self.assertEqual(self.musico_estandar.total_transporte_cobrado, Decimal('0.00'))
        self.assertEqual(self.musico_estandar.total_transporte_pendiente, Decimal('25.00'))
        self.assertEqual(self.musico_estandar.balance_total_pendiente, Decimal('25.00'))


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class PersonalViewsTests(TestCase):
    def setUp(self):
        self.inst_madera = Instrumento.objects.create(nombre="Clarinete", familia="maderas")
        self.inst_metal = Instrumento.objects.create(nombre="Trompeta", familia="metales")

        self.musico1 = Musico.objects.create(
            nombre="Laura",
            apellidos="García",
            instrumento_principal=self.inst_madera,
            activo=True
        )
        self.musico2 = Musico.objects.create(
            nombre="Carlos",
            apellidos="Martínez",
            instrumento_principal=self.inst_metal,
            activo=True
        )

        self.cliente = Cliente.objects.create(nombre="Comisión Fiestas", tipo="asociacion")
        self.evento = Evento.objects.create(
            nombre="Entrada Mora",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="18:00",
            estado="finalizado"
        )

    def test_lista_musicos_filtro_y_busqueda(self):
        # Listado completo
        response = self.client.get(reverse('personal:lista'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Laura")
        self.assertContains(response, "Carlos")

        # Filtro por familia
        response_madera = self.client.get(reverse('personal:lista'), {'familia': 'maderas'})
        self.assertContains(response_madera, "Laura")
        self.assertNotContains(response_madera, "Carlos")

        # Búsqueda por texto
        response_busqueda = self.client.get(reverse('personal:lista'), {'q': 'Martínez'})
        self.assertContains(response_busqueda, "Carlos")
        self.assertNotContains(response_busqueda, "Laura")

    def test_crear_musico(self):
        url = reverse('personal:crear')
        data = {
            'nombre': 'Andrés',
            'apellidos': 'Sánchez',
            'instrumento_id': self.inst_metal.id,
            'es_superior': 'on',
            'rendimiento': '8',
            'telefono': '600123456',
            'notas': 'Solista'
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse('personal:lista'))

        nuevo_musico = Musico.objects.get(nombre='Andrés')
        self.assertEqual(nuevo_musico.apellidos, 'Sánchez')
        self.assertTrue(nuevo_musico.es_superior)
        self.assertEqual(nuevo_musico.rendimiento, 8)

    def test_liquidar_musico_rechazo_sin_pdf_ni_excepcion(self):
        Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico1,
            instrumento_asignado=self.inst_madera,
            dieta_asignada=Decimal('50.00'),
            asistio=True,
            pagado=False
        )
        url = reverse('personal:liquidar', args=[self.musico1.id])
        response = self.client.post(url, {})  # Sin justificante ni excepcion
        self.assertRedirects(response, reverse('personal:lista'))

        conv = Convocatoria.objects.get(evento=self.evento, musico=self.musico1)
        self.assertFalse(conv.pagado, "No debe pagarse si no hay PDF ni excepción")

    def test_liquidar_musico_con_pdf(self):
        conv = Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico1,
            instrumento_asignado=self.inst_madera,
            dieta_asignada=Decimal('50.00'),
            asistio=True,
            pagado=False
        )
        transp = Transporte.objects.create(
            evento=self.evento,
            conductor=self.musico1,
            kilometros=Decimal('50.00'),
            precio_km=Decimal('0.250'),
            pagado=False
        )

        dummy_pdf = SimpleUploadedFile("recibi_laura.pdf", b"%PDF-1.4 dummy content", content_type="application/pdf")
        url = reverse('personal:liquidar', args=[self.musico1.id])
        response = self.client.post(url, {'justificante_pdf': dummy_pdf})
        self.assertRedirects(response, reverse('personal:lista'))

        conv.refresh_from_db()
        transp.refresh_from_db()

        self.assertTrue(conv.pagado)
        self.assertEqual(conv.fecha_pago, date.today())
        self.assertTrue(bool(conv.justificante_pago_pdf))

        self.assertTrue(transp.pagado)
        self.assertEqual(transp.fecha_pago, date.today())
        self.assertTrue(bool(transp.comprobante_pdf))

    def test_liquidar_musico_con_excepcion(self):
        conv = Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico1,
            instrumento_asignado=self.inst_madera,
            dieta_asignada=Decimal('50.00'),
            asistio=True,
            pagado=False
        )
        url = reverse('personal:liquidar', args=[self.musico1.id])
        response = self.client.post(url, {'es_excepcion': '1'})
        self.assertRedirects(response, reverse('personal:lista'))

        conv.refresh_from_db()
        self.assertTrue(conv.pagado)
        self.assertFalse(bool(conv.justificante_pago_pdf))

    def test_eliminar_musico_rechazo_confirmacion_invalida(self):
        url = reverse('personal:eliminar', args=[self.musico2.id])
        response = self.client.post(url, {'confirmacion': 'borrar'})
        self.assertRedirects(response, reverse('personal:lista'))
        self.assertTrue(Musico.objects.filter(id=self.musico2.id).exists())

    def test_eliminar_musico_baja_logica_si_tiene_historial(self):
        Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico2,
            instrumento_asignado=self.inst_metal,
            dieta_asignada=Decimal('50.00')
        )
        url = reverse('personal:eliminar', args=[self.musico2.id])
        response = self.client.post(url, {'confirmacion': 'ELIMINAR'})
        self.assertRedirects(response, reverse('personal:lista'))

        self.musico2.refresh_from_db()
        self.assertFalse(self.musico2.activo, "Debe ser baja lógica (activo=False) para no romper historial")

    def test_eliminar_musico_baja_fisica_sin_historial(self):
        musico_nuevo = Musico.objects.create(
            nombre="Temporal",
            apellidos="Sin Bolos",
            instrumento_principal=self.inst_madera
        )
        url = reverse('personal:eliminar', args=[musico_nuevo.id])
        response = self.client.post(url, {'confirmacion': 'ELIMINAR'})
        self.assertRedirects(response, reverse('personal:lista'))

        self.assertFalse(Musico.objects.filter(id=musico_nuevo.id).exists())
