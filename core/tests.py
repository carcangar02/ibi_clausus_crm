import tempfile
from decimal import Decimal
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from personal.models import Instrumento, Musico
from clientes.models import Cliente
from eventos.models import Evento, Convocatoria, Transporte
from tesoreria.models import CobroCliente, GastoMaterial


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class CoreDashboardTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff_user = User.objects.create_user(username="director", password="secret", is_staff=True)
        self.client.force_login(self.staff_user)

        self.cliente = Cliente.objects.create(nombre="Asociación Cultural Santa Cecilia", tipo="asociacion")
        self.inst = Instrumento.objects.create(nombre="Bombardino", familia="metales")

        self.musico1 = Musico.objects.create(nombre="Lucas", apellidos="Rico", instrumento_principal=self.inst, activo=True)
        self.musico2 = Musico.objects.create(nombre="Inactivo", apellidos="Baja", instrumento_principal=self.inst, activo=False)

        # Evento próximo: la señal post_save genera automáticamente el cobro pendiente de 2000.00
        self.evento = Evento.objects.create(
            nombre="Festival de Bandas",
            cliente=self.cliente,
            fecha=date.today() + timedelta(days=5),
            hora_inicio="19:00",
            precio_base_servicio=Decimal('2000.00'),
            dieta_media=Decimal('50.00'),
            estado="finalizado"
        )

        # Convocatoria asistida y pendiente de pago
        Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico1,
            instrumento_asignado=self.inst,
            dieta_asignada=Decimal('50.00'),
            asistio=True,
            pagado=False
        )

        # Transporte pendiente
        Transporte.objects.create(
            evento=self.evento,
            conductor=self.musico1,
            kilometros=Decimal('100.00'),
            precio_km=Decimal('0.250'),
            pagado=False
        )

    def test_dashboard_metricas_globales(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

        # Solo músicos activos deben contar
        self.assertEqual(response.context['total_musicos'], 1)
        self.assertEqual(response.context['total_eventos'], 1)
        # Cobro pendiente autogenerado por la señal: 2000.00
        self.assertEqual(response.context['total_pendiente_cobrar'], Decimal('2000.00'))
        # Deuda con músicos: 50.00 (dieta) + 25.00 (transporte) = 75.00
        self.assertEqual(response.context['total_deuda_musicos'], Decimal('75.00'))
        # Superávit del evento: 2000 - 75 = 1925.00
        self.assertEqual(response.context['superavit_acumulado'], Decimal('1925.00'))


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class EndToEndCicloBoloTests(TestCase):
    def test_flujo_integral_vida_de_un_bolo(self):
        User = get_user_model()
        self.client.force_login(User.objects.create_user(username="director_e2e", password="secret", is_staff=True))
        # 1. Crear cliente
        cliente = Cliente.objects.create(nombre="Comisión Fiestas Patronales", tipo="asociacion")

        # 2. Crear familias de instrumentos y músicos
        inst_madera = Instrumento.objects.create(nombre="Oboe", familia="maderas")
        inst_metal = Instrumento.objects.create(nombre="Trompeta", familia="metales")
        inst_percu = Instrumento.objects.create(nombre="Caja", familia="percusion")

        musico_estandar = Musico.objects.create(
            nombre="Antonio", apellidos="López", instrumento_principal=inst_madera, es_superior=False
        )
        musico_superior = Musico.objects.create(
            nombre="Beatriz", apellidos="Gómez", instrumento_principal=inst_metal, es_superior=True
        )
        musico_percu = Musico.objects.create(
            nombre="Sergio", apellidos="Pérez", instrumento_principal=inst_percu, es_superior=False
        )

        # 3. Crear bolo en fase planificada (la señal crea el CobroCliente correspondiente a 1500.00)
        evento = Evento.objects.create(
            nombre="Entrada Cristiana 2026",
            cliente=cliente,
            fecha=date.today(),
            hora_citacion="16:00",
            hora_inicio="17:00",
            tiempo_estimado_horas=Decimal('2.00'),
            precio_base_servicio=Decimal('1500.00'),
            precio_por_tiempo_extra=Decimal('200.00'),
            dieta_media=Decimal('60.00'),
            estado="planificado"
        )

        # 4. Asignar plantilla a la convocatoria y conductor
        # Estandar: 60.00
        c_est = Convocatoria.objects.create(
            evento=evento, musico=musico_estandar, instrumento_asignado=inst_madera, confirmado=True
        )
        # Superior: 60 * 1.30 = 78.00
        c_sup = Convocatoria.objects.create(
            evento=evento, musico=musico_superior, instrumento_asignado=inst_metal, confirmado=True
        )
        # Percusión: 60 * 0.50 = 30.00
        c_per = Convocatoria.objects.create(
            evento=evento, musico=musico_percu, instrumento_asignado=inst_percu, confirmado=False
        )

        transp = Transporte.objects.create(
            evento=evento, conductor=musico_superior, kilometros=Decimal('60.00'), precio_km=Decimal('0.250')  # 15.00 €
        )

        self.assertEqual(c_est.dieta_asignada, Decimal('60.00'))
        self.assertEqual(c_sup.dieta_asignada, Decimal('78.00'))
        self.assertEqual(c_per.dieta_asignada, Decimal('30.00'))

        # 5. Seguridad: Comprobar que en fase planificada NO se puede descargar la Convocatoria en PDF
        resp_pdf = self.client.get(reverse('documentos:pdf_convocatoria', args=[evento.id]))
        self.assertRedirects(resp_pdf, reverse('eventos:detalle', args=[evento.id]))

        # Tampoco se pueden marcar dietas como pagadas
        self.client.post(reverse('eventos:toggle_pago_dieta', args=[c_est.id]))
        c_est.refresh_from_db()
        self.assertFalse(c_est.pagado)

        # 6. Finalizar el bolo con 1 hora extra real (duración real 3.00 h vs 2.00 h estimadas)
        self.client.post(reverse('eventos:finalizar', args=[evento.id]), {'tiempo_real_horas': '3.00'})
        evento.refresh_from_db()
        c_est.refresh_from_db()
        c_sup.refresh_from_db()
        c_per.refresh_from_db()

        self.assertEqual(evento.estado, 'finalizado')
        self.assertEqual(evento.tiempo_extra_horas, Decimal('1.00'))
        # Total a cobrar cliente: 1500 + 1 * 200 = 1700.00
        self.assertEqual(evento.total_a_cobrar_cliente, Decimal('1700.00'))

        # Los confirmados se marcaron como asistentes reales
        self.assertTrue(c_est.asistio)
        self.assertTrue(c_sup.asistio)
        self.assertFalse(c_per.asistio, "El que no confirmó no se marca como asistente por defecto")

        # 7. Liquidación con justificante PDF a los músicos
        dummy_pdf = SimpleUploadedFile("recibi_general.pdf", b"%PDF-1.4 recibi firmado", content_type="application/pdf")
        self.client.post(reverse('personal:liquidar', args=[musico_superior.id]), {'justificante_pdf': dummy_pdf})
        c_sup.refresh_from_db()
        transp.refresh_from_db()
        self.assertTrue(c_sup.pagado)
        self.assertTrue(transp.pagado)

        # 8. Descarga de Convocatoria y Memoria de Tesorería en PDF (ahora sí permitidas)
        resp_conv_pdf = self.client.get(reverse('documentos:pdf_convocatoria', args=[evento.id]))
        self.assertEqual(resp_conv_pdf.status_code, 200)
        self.assertEqual(resp_conv_pdf['Content-Type'], 'application/pdf')

        resp_mem_pdf = self.client.get(reverse('documentos:pdf_memoria_evento', args=[evento.id]))
        self.assertEqual(resp_mem_pdf.status_code, 200)
        self.assertEqual(resp_mem_pdf['Content-Type'], 'application/pdf')

        # 9. Cobro al cliente en tesorería y comprobación del balance final
        cobro = evento.cobros.first()
        self.assertIsNotNone(cobro)
        self.assertEqual(cobro.importe, Decimal('1700.00'))
        self.assertFalse(cobro.cobrado)

        # Realizar cobro
        self.client.post(reverse('tesoreria:toggle_cobro', args=[cobro.id]))
        cobro.refresh_from_db()
        self.assertTrue(cobro.cobrado)

        # Comprobar balance en Dashboard
        resp_dash = self.client.get(reverse('dashboard'))
        self.assertEqual(resp_dash.status_code, 200)
        # Gasto total del bolo = Dietas asistentes (60 + 78 = 138) + Transporte (15) = 153.00
        # Superávit neto = 1700 - 153 = 1547.00 €
        self.assertEqual(evento.superavit_neto, Decimal('1547.00'))


class SecurityAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.normal_user = User.objects.create_user(username="musico", password="secret", is_staff=False)
        self.staff_user = User.objects.create_user(username="director", password="secret", is_staff=True)

    def test_anonymous_redirected_to_login(self):
        for url in ('/', '/tesoreria/', '/media/contrato.pdf'):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertTrue(resp['Location'].startswith('/login/'))

    def test_non_staff_forbidden(self):
        self.client.force_login(self.normal_user)
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 403)

    def test_staff_allowed_after_login(self):
        logged_in = self.client.login(username="director", password="secret")
        self.assertTrue(logged_in)
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
