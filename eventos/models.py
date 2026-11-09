from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal


class ConfiguracionGeneral(models.Model):
    precio_km_defecto = models.DecimalField(max_digits=5, decimal_places=3, default=Decimal('0.250'), verbose_name="Precio por Km por defecto (€/km)")
    dieta_instrumentista_defecto = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('50.00'), verbose_name="Dieta base Instrumentistas (€)")
    dieta_percusion_defecto = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('60.00'), verbose_name="Dieta base Percusión (€)")

    class Meta:
        verbose_name = "Configuración de Tarifas"
        verbose_name_plural = "Configuración de Tarifas"

    def __str__(self):
        return f"Tarifas Base (Km: {self.precio_km_defecto}€, Instrumentista: {self.dieta_instrumentista_defecto}€, Percusión: {self.dieta_percusion_defecto}€)"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj


class Evento(models.Model):
    ESTADO_CHOICES = [
        ('planificado', 'Planificado (Convocatoria abierta)'),
        ('finalizado', 'Finalizado (Asistencia revisada)'),
        ('cancelado', 'Cancelado'),
    ]

    nombre = models.CharField(max_length=200, verbose_name="Nombre / Tipo de Bolo", help_text="Ej: Procesión Domingo de Ramos, Diana Floreada, Concierto")
    cliente = models.ForeignKey('clientes.Cliente', on_delete=models.PROTECT, related_name='eventos', verbose_name="Entidad Contratante")
    fecha = models.DateField(verbose_name="Fecha del Evento")
    hora_citacion = models.TimeField(blank=True, null=True, verbose_name="Hora de Citación / Quedada")
    hora_inicio = models.TimeField(verbose_name="Hora de Inicio de Actuación")
    lugar = models.CharField(max_length=255, blank=True, verbose_name="Lugar / Localidad / Itinerario")
    
    tiempo_estimado_horas = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('2.00'), verbose_name="Tiempo Estimado (horas)")
    tiempo_real_horas = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True, verbose_name="Tiempo Real Efectivo (horas)")
    tiempo_extra_horas = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'), verbose_name="Tiempo Extra (horas)")
    
    precio_base_servicio = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name="Aportación Base Acordada (€)")
    precio_por_tiempo_extra = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'), verbose_name="Precio por Hora Extra (€/h)")
    dieta_media = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('50.00'), verbose_name="Dieta Media del Bolo (€)")
    
    contrato_pdf = models.FileField(upload_to='contratos/%Y/', blank=True, null=True, verbose_name="PDF Contrato / Convenio Firmado")
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='planificado', verbose_name="Estado del Evento")
    notas = models.TextField(blank=True, verbose_name="Notas internas de dirección")
    creado_el = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Evento / Bolo"
        verbose_name_plural = "Eventos / Bolos"
        ordering = ['-fecha', '-hora_inicio']

    def __str__(self):
        return f"{self.fecha.strftime('%d/%m/%Y')} — {self.nombre} [{self.cliente.nombre}]"

    def clean(self):
        if self.tiempo_real_horas is not None and self.tiempo_estimado_horas is not None:
            if self.tiempo_real_horas > self.tiempo_estimado_horas:
                self.tiempo_extra_horas = self.tiempo_real_horas - self.tiempo_estimado_horas
            else:
                self.tiempo_extra_horas = Decimal('0.00')

    def calcular_dieta_musico(self, musico, instrumento):
        if musico.es_superior:
            return (self.dieta_media * Decimal('1.30')).quantize(Decimal('0.01'))
        elif instrumento.es_percusion:
            return (self.dieta_media * Decimal('0.50')).quantize(Decimal('0.01'))
        else:
            return self.dieta_media.quantize(Decimal('0.01'))

    @property
    def dieta_estandar(self):
        return self.dieta_media

    @property
    def dieta_percusion(self):
        return (self.dieta_media * Decimal('0.50')).quantize(Decimal('0.01'))

    @property
    def dieta_superior(self):
        return (self.dieta_media * Decimal('1.30')).quantize(Decimal('0.01'))

    @property
    def total_a_cobrar_cliente(self):
        extras = self.tiempo_extra_horas * self.precio_por_tiempo_extra
        return self.precio_base_servicio + extras

    @property
    def total_dietas_asistentes(self):
        return sum(c.dieta_asignada for c in self.convocatorias.filter(asistio=True))

    @property
    def total_gastos_transporte(self):
        return sum(t.importe_total for t in self.transportes.all())

    @property
    def total_gastos_material(self):
        return sum(g.importe for g in self.gastos_material.all())

    @property
    def total_costes_evento(self):
        return self.total_dietas_asistentes + self.total_gastos_transporte + self.total_gastos_material

    @property
    def superavit_neto(self):
        return self.total_a_cobrar_cliente - self.total_costes_evento

    @property
    def total_asistentes_reales(self):
        return self.convocatorias.filter(asistio=True).count()

    @property
    def sueldo_medio(self):
        asistentes = self.total_asistentes_reales
        if asistentes > 0:
            return self.total_dietas_asistentes / asistentes
        return Decimal('0.00')


class Convocatoria(models.Model):
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='convocatorias', verbose_name="Evento")
    musico = models.ForeignKey('personal.Musico', on_delete=models.PROTECT, related_name='convocatorias', verbose_name="Músico")
    instrumento_asignado = models.ForeignKey(
        'personal.Instrumento',
        on_delete=models.PROTECT,
        verbose_name="Instrumento en este Evento",
        help_text="Instrumento que tocará en este evento específico (afecta a la dieta)"
    )
    confirmado = models.BooleanField(default=True, verbose_name="Confirmó previa convocatoria")
    asistio = models.BooleanField(default=False, verbose_name="¿Asistió realmente?", help_text="Marcar por dirección una vez finalizado el bolo")
    dieta_asignada = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'), verbose_name="Dieta Asignada (€)")
    pagado = models.BooleanField(default=False, verbose_name="¿Dieta Pagada?")
    fecha_pago = models.DateField(blank=True, null=True, verbose_name="Fecha de Abono de la Dieta")
    justificante_pago_pdf = models.FileField(upload_to='justificantes_musicos/%Y/', blank=True, null=True, verbose_name="PDF Justificante de Pago / Recibí")
    notas = models.CharField(max_length=200, blank=True, verbose_name="Observaciones")

    class Meta:
        verbose_name = "Convocatoria de Músico"
        verbose_name_plural = "Convocatorias de Músicos"
        unique_together = ('evento', 'musico')
        ordering = ['instrumento_asignado__familia', 'instrumento_asignado__nombre', 'musico__apellidos']

    @property
    def importe_transporte(self):
        transporte = self.evento.transportes.filter(conductor=self.musico).first()
        return transporte.importe_total if transporte else Decimal('0.00')

    @property
    def total_liquidado(self):
        return self.dieta_asignada + self.importe_transporte

    def __str__(self):
        return f"{self.musico.nombre_completo} ({self.instrumento_asignado.nombre}) — {self.evento.nombre}"

    def save(self, *args, **kwargs):
        # Si no se ha especificado dieta o es 0, calcular automáticamente según fórmula:
        # Percusión = 50% de la media, Superior = 130% de la media, No superior = 100% de la media
        if not self.dieta_asignada or self.dieta_asignada == Decimal('0.00'):
            self.dieta_asignada = self.evento.calcular_dieta_musico(self.musico, self.instrumento_asignado)
        super().save(*args, **kwargs)


class Transporte(models.Model):
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='transportes', verbose_name="Evento")
    conductor = models.ForeignKey(
        'personal.Musico',
        on_delete=models.PROTECT,
        related_name='transportes_conducidos',
        verbose_name="Músico que aporta vehículo"
    )
    kilometros = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'), verbose_name="Kilómetros Realizados")
    precio_km = models.DecimalField(max_digits=5, decimal_places=3, verbose_name="Tarifa por Km (€/km)")
    pagado = models.BooleanField(default=False, verbose_name="¿Transporte Pagado?")
    fecha_pago = models.DateField(blank=True, null=True, verbose_name="Fecha de Pago")
    comprobante_pdf = models.FileField(upload_to='justificantes_transporte/%Y/', blank=True, null=True, verbose_name="PDF Comprobante / Ticket")
    notas = models.CharField(max_length=200, blank=True, verbose_name="Observaciones (trayecto, etc.)")

    class Meta:
        verbose_name = "Transporte de Evento"
        verbose_name_plural = "Transportes de Eventos"
        ordering = ['evento', 'conductor__apellidos']

    def __str__(self):
        return f"{self.conductor.nombre_completo}: {self.kilometros} km @ {self.precio_km} €/km ({self.importe_total:.2f} €)"

    def save(self, *args, **kwargs):
        if not self.precio_km or self.precio_km == Decimal('0.000'):
            self.precio_km = ConfiguracionGeneral.get_solo().precio_km_defecto
        super().save(*args, **kwargs)

    @property
    def importe_total(self):
        return (self.kilometros * self.precio_km).quantize(Decimal('0.01'))
