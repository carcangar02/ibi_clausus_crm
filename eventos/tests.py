from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.urls import reverse
from personal.models import Instrumento, Musico
from clientes.models import Cliente
from eventos.models import Evento, Convocatoria, Transporte, ConfiguracionGeneral
from tesoreria.models import CobroCliente, GastoMaterial
from eventos.views import limpiar_decimal


class EventosModelTests(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(nombre="Asociación San Jorge", tipo="asociacion")
        self.inst_saxo = Instrumento.objects.create(nombre="Saxofón Alto", familia="maderas")
        self.inst_tuba = Instrumento.objects.create(nombre="Tuba", familia="metales")
        self.inst_bombo = Instrumento.objects.create(nombre="Bombo", familia="percusion")

        self.musico_estandar = Musico.objects.create(
            nombre="Pedro", apellidos="Alonso", instrumento_principal=self.inst_saxo, es_superior=False
        )
        self.musico_superior = Musico.objects.create(
            nombre="Marta", apellidos="Vidal", instrumento_principal=self.inst_tuba, es_superior=True
        )
        self.musico_percu = Musico.objects.create(
            nombre="David", apellidos="Giner", instrumento_principal=self.inst_bombo, es_superior=False
        )

        self.evento = Evento.objects.create(
            nombre="Procesión de San Jorge",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="10:00",
            tiempo_estimado_horas=Decimal('2.00'),
            precio_base_servicio=Decimal('1000.00'),
            precio_por_tiempo_extra=Decimal('150.00'),
            dieta_media=Decimal('60.00')
        )

    def test_limpiar_decimal_helper(self):
        self.assertEqual(limpiar_decimal('50,50'), Decimal('50.50'))
        self.assertEqual(limpiar_decimal('  120.75 '), Decimal('120.75'))
        self.assertEqual(limpiar_decimal(''), Decimal('0.00'))
        self.assertIsNone(limpiar_decimal('', None))
        self.assertEqual(limpiar_decimal('invalido', '10.00'), Decimal('10.00'))

    def test_calculo_horas_extra_evento_clean(self):
        # Sin exceso
        self.evento.tiempo_real_horas = Decimal('2.00')
        self.evento.clean()
        self.assertEqual(self.evento.tiempo_extra_horas, Decimal('0.00'))

        # Con exceso de tiempo (1.5 horas extra)
        self.evento.tiempo_real_horas = Decimal('3.50')
        self.evento.clean()
        self.assertEqual(self.evento.tiempo_extra_horas, Decimal('1.50'))
        self.assertEqual(self.evento.total_a_cobrar_cliente, Decimal('1225.00'))  # 1000 + 1.5 * 150

    def test_formula_calculo_dietas(self):
        # Dieta media = 60.00
        # Percusión: 50% de 60 = 30.00
        dieta_percu = self.evento.calcular_dieta_musico(self.musico_percu, self.inst_bombo)
        self.assertEqual(dieta_percu, Decimal('30.00'))

        # Superior: 130% de 60 = 78.00
        dieta_sup = self.evento.calcular_dieta_musico(self.musico_superior, self.inst_tuba)
        self.assertEqual(dieta_sup, Decimal('78.00'))

        # Caso especial: Músico superior tocando percusión cobra como superior (130%) sin excepción
        dieta_sup_percu = self.evento.calcular_dieta_musico(self.musico_superior, self.inst_bombo)
        self.assertEqual(dieta_sup_percu, Decimal('78.00'))

        # Estándar: 100% de 60 = 60.00
        dieta_est = self.evento.calcular_dieta_musico(self.musico_estandar, self.inst_saxo)
        self.assertEqual(dieta_est, Decimal('60.00'))

    def test_balance_global_evento_y_superavit(self):
        # Convocatorias con asistencias
        c1 = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico_estandar, instrumento_asignado=self.inst_saxo,
            dieta_asignada=Decimal('60.00'), asistio=True
        )
        c2 = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico_superior, instrumento_asignado=self.inst_tuba,
            dieta_asignada=Decimal('78.00'), asistio=True
        )
        # Músico que no asistió: su dieta no debe computar
        c3 = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico_percu, instrumento_asignado=self.inst_bombo,
            dieta_asignada=Decimal('30.00'), asistio=False
        )

        # Transporte
        Transporte.objects.create(
            evento=self.evento, conductor=self.musico_estandar,
            kilometros=Decimal('80.00'), precio_km=Decimal('0.250')  # 20.00 €
        )

        # Gasto de material imputado al bolo
        GastoMaterial.objects.create(
            concepto="Alquiler furgón percusión",
            importe=Decimal('50.00'),
            fecha=date.today(),
            evento=self.evento
        )

        self.assertEqual(self.evento.total_asistentes_reales, 2)
        self.assertEqual(self.evento.total_dietas_asistentes, Decimal('138.00'))
        self.assertEqual(self.evento.total_gastos_transporte, Decimal('20.00'))
        self.assertEqual(self.evento.total_gastos_material, Decimal('50.00'))
        self.assertEqual(self.evento.total_costes_evento, Decimal('208.00'))
        # Total a cobrar cliente base: 1000.00
        self.assertEqual(self.evento.superavit_neto, Decimal('792.00'))  # 1000 - 208


class EventosViewsAndWorkflowTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create_user(username="director_ev", password="secret", is_staff=True))
        self.cliente = Cliente.objects.create(nombre="Ayuntamiento de Biar", tipo="ayuntamiento")
        self.inst_trompeta = Instrumento.objects.create(nombre="Trompeta", familia="metales")
        self.inst_platos = Instrumento.objects.create(nombre="Platos", familia="percusion")

        self.musico1 = Musico.objects.create(
            nombre="Vicente", apellidos="Navarro", instrumento_principal=self.inst_trompeta, es_superior=False
        )
        self.musico2 = Musico.objects.create(
            nombre="Rosa", apellidos="Bernabeu", instrumento_principal=self.inst_platos, es_superior=False
        )

        self.evento = Evento.objects.create(
            nombre="Diana de Fiestas",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="07:30",
            tiempo_estimado_horas=Decimal('2.00'),
            precio_base_servicio=Decimal('800.00'),
            dieta_media=Decimal('50.00'),
            estado="planificado"
        )

    def test_crear_evento(self):
        url = reverse('eventos:crear')
        data = {
            'nombre': 'Entrada Cristiana',
            'cliente_id': self.cliente.id,
            'fecha': '2026-11-01',
            'hora_citacion': '16:30',
            'hora_inicio': '17:30',
            'lugar': 'Avda Constitución',
            'tiempo_estimado': '3,5',
            'precio_base': '1200,00',
            'precio_hora_extra': '200,00',
            'dieta_media': '55,00',
            'notas': 'Llevar uniforme de gala'
        }
        response = self.client.post(url, data)
        nuevo_evento = Evento.objects.get(nombre='Entrada Cristiana')
        self.assertRedirects(response, reverse('eventos:detalle', args=[nuevo_evento.id]))
        self.assertEqual(nuevo_evento.tiempo_estimado_horas, Decimal('3.50'))
        self.assertEqual(nuevo_evento.precio_base_servicio, Decimal('1200.00'))
        self.assertEqual(nuevo_evento.dieta_media, Decimal('55.00'))
        self.assertEqual(nuevo_evento.estado, 'planificado')

    def test_editar_evento_y_sincronizacion_cascada(self):
        # Añadimos convocatoria con dieta original (media 50 => trompeta 50.00)
        c1 = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico1, instrumento_asignado=self.inst_trompeta,
            pagado=False
        )
        self.assertEqual(c1.dieta_asignada, Decimal('50.00'))

        # Convocatoria pagada: no debe mutar
        c2 = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico2, instrumento_asignado=self.inst_platos,
            dieta_asignada=Decimal('25.00'), pagado=True
        )

        url = reverse('eventos:editar', args=[self.evento.id])
        data = {
            'nombre': 'Diana de Fiestas (Actualizada)',
            'cliente_id': self.cliente.id,
            'fecha': str(date.today()),
            'hora_citacion': '07:00',
            'hora_inicio': '07:30',
            'tiempo_estimado': '2.00',
            'precio_base': '900.00',
            'precio_hora_extra': '100.00',
            'dieta_media': '80.00',  # Subida de dieta media de 50 a 80
            'notas': 'Actualizado'
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse('eventos:detalle', args=[self.evento.id]))

        c1.refresh_from_db()
        c2.refresh_from_db()
        # c1 no pagado debe actualizarse a 80.00
        self.assertEqual(c1.dieta_asignada, Decimal('80.00'))
        # c2 ya pagado no debe ser modificado
        self.assertEqual(c2.dieta_asignada, Decimal('25.00'))

    def test_bloqueo_asistencia_y_pagos_en_fase_planificada(self):
        conv = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico1, instrumento_asignado=self.inst_trompeta,
            confirmado=True, asistio=False, pagado=False
        )
        transp = Transporte.objects.create(
            evento=self.evento, conductor=self.musico1, kilometros=Decimal('50.00')
        )

        # Intento de marcar asistencia con evento planificado -> debe bloquearse
        url_asistencia = reverse('eventos:toggle_asistencia', args=[conv.id])
        self.client.post(url_asistencia)
        conv.refresh_from_db()
        self.assertFalse(conv.asistio, "La asistencia real no debe poder marcarse en fase planificada")

        # Intento de pagar dieta en fase planificada -> debe bloquearse
        url_pago_dieta = reverse('eventos:toggle_pago_dieta', args=[conv.id])
        self.client.post(url_pago_dieta)
        conv.refresh_from_db()
        self.assertFalse(conv.pagado)

        # Intento de pagar transporte en fase planificada -> debe bloquearse
        url_pago_transp = reverse('eventos:toggle_pago_transporte', args=[transp.id])
        self.client.post(url_pago_transp)
        transp.refresh_from_db()
        self.assertFalse(transp.pagado)

    def test_finalizar_evento_y_desbloqueo(self):
        conv = Convocatoria.objects.create(
            evento=self.evento, musico=self.musico1, instrumento_asignado=self.inst_trompeta,
            confirmado=True, asistio=False
        )
        url_finalizar = reverse('eventos:finalizar', args=[self.evento.id])
        data = {'tiempo_real_horas': '3.00'}  # 1 hora extra respecto a 2.00
        response = self.client.post(url_finalizar, data)
        self.assertRedirects(response, reverse('eventos:detalle', args=[self.evento.id]))

        self.evento.refresh_from_db()
        conv.refresh_from_db()

        self.assertEqual(self.evento.estado, 'finalizado')
        self.assertEqual(self.evento.tiempo_real_horas, Decimal('3.00'))
        self.assertEqual(self.evento.tiempo_extra_horas, Decimal('1.00'))
        # Confirmados pasan automáticamente a asistentes
        self.assertTrue(conv.asistio)

        # Cobro cliente generado automáticamente
        cobro = self.evento.cobros.first()
        self.assertIsNotNone(cobro)
        self.assertEqual(cobro.importe, self.evento.total_a_cobrar_cliente)

        # Ahora el pago de dieta sí debe funcionar
        url_pago_dieta = reverse('eventos:toggle_pago_dieta', args=[conv.id])
        self.client.post(url_pago_dieta)
        conv.refresh_from_db()
        self.assertTrue(conv.pagado)
        self.assertEqual(conv.fecha_pago, date.today())

    def test_gestion_convocatoria_agregar_y_eliminar(self):
        # Agregar músico
        url_agregar = reverse('eventos:agregar_musico', args=[self.evento.id])
        data = {
            'musico_id': self.musico1.id,
            'instrumento_id': self.inst_trompeta.id,
            'dieta_asignada': '70.00'
        }
        self.client.post(url_agregar, data)
        conv = Convocatoria.objects.get(evento=self.evento, musico=self.musico1)
        self.assertEqual(conv.dieta_asignada, Decimal('70.00'))

        # Eliminar de la convocatoria
        url_eliminar = reverse('eventos:eliminar_convocatoria', args=[conv.id])
        self.client.post(url_eliminar)
        self.assertFalse(Convocatoria.objects.filter(id=conv.id).exists())

    def test_finalizar_evento_con_horas_extras_directas(self):
        evento_extra = Evento.objects.create(
            nombre="Procesión Magna",
            cliente=self.cliente,
            fecha=date.today(),
            hora_inicio="19:00",
            tiempo_estimado_horas=Decimal('2.00'),
            precio_base_servicio=Decimal('1300.00'),
            precio_por_tiempo_extra=Decimal('100.00'),
            dieta_media=Decimal('50.00'),
            estado="planificado"
        )
        url_finalizar = reverse('eventos:finalizar', args=[evento_extra.id])
        data = {'horas_extras': '2.00'}
        response = self.client.post(url_finalizar, data)
        self.assertRedirects(response, reverse('eventos:detalle', args=[evento_extra.id]))

        evento_extra.refresh_from_db()
        self.assertEqual(evento_extra.estado, 'finalizado')
        self.assertEqual(evento_extra.tiempo_extra_horas, Decimal('2.00'))
        self.assertEqual(evento_extra.tiempo_real_horas, Decimal('4.00'))
        self.assertEqual(evento_extra.total_a_cobrar_cliente, Decimal('1500.00'))

        cobro = evento_extra.cobros.first()
        self.assertEqual(cobro.importe, Decimal('1500.00'))

    def test_convocatoria_total_liquidado_con_transporte(self):
        conv = Convocatoria.objects.create(
            evento=self.evento,
            musico=self.musico1,
            instrumento_asignado=self.inst_trompeta,
            dieta_asignada=Decimal('65.00')
        )
        Transporte.objects.create(
            evento=self.evento,
            conductor=self.musico1,
            kilometros=Decimal('80.00'),
            precio_km=Decimal('0.25')  # 20.00 €
        )
        self.assertEqual(conv.importe_transporte, Decimal('20.00'))
        self.assertEqual(conv.total_liquidado, Decimal('85.00'))
