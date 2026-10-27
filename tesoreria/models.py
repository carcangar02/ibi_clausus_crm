from django.db import models
from decimal import Decimal


class CobroCliente(models.Model):
    METODO_CHOICES = [
        ('transferencia', 'Transferencia Bancaria'),
        ('efectivo', 'Efectivo en Mano'),
        ('bizum', 'Bizum'),
        ('cheque', 'Talón / Cheque'),
        ('otro', 'Otro'),
    ]

    evento = models.ForeignKey(
        'eventos.Evento',
        on_delete=models.CASCADE,
        related_name='cobros',
        verbose_name="Evento Asociado"
    )
    importe = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Importe a Recibir (€)")
    cobrado = models.BooleanField(default=False, verbose_name="¿Ingreso Realizado?")
    fecha_cobro = models.DateField(blank=True, null=True, verbose_name="Fecha Efectiva de Cobro")
    fecha_vencimiento = models.DateField(blank=True, null=True, verbose_name="Fecha Límite / Vencimiento")
    metodo = models.CharField(max_length=50, choices=METODO_CHOICES, default='transferencia', verbose_name="Método de Cobro")
    justificante_ingreso_pdf = models.FileField(
        upload_to='justificantes_ingresos/%Y/',
        blank=True,
        null=True,
        verbose_name="PDF Justificante de Ingreso"
    )
    notas = models.CharField(max_length=200, blank=True, verbose_name="Observaciones / Referencia bancaria")
    creado_el = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Cobro a Cliente"
        verbose_name_plural = "Cobros a Clientes"
        ordering = ['-fecha_cobro', '-creado_el']

    def __str__(self):
        estado = "Cobrado" if self.cobrado else "PENDIENTE"
        return f"{self.evento.nombre} — {self.importe:.2f} € [{estado}]"


class GastoMaterial(models.Model):
    concepto = models.CharField(
        max_length=200,
        verbose_name="Concepto de Material",
        help_text="Ej: Parches de batería, atriles de marcha, reparación de pistones, cañas, etc."
    )
    proveedor = models.CharField(max_length=150, blank=True, verbose_name="Tienda / Proveedor / Luthier")
    fecha = models.DateField(verbose_name="Fecha de Compra")
    importe = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Importe (€)")
    evento = models.ForeignKey(
        'eventos.Evento',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gastos_material',
        verbose_name="Evento Asociado (opcional)",
        help_text="Vincular si es un gasto específico para una actuación (ej. alquiler furgoneta o percusión especial)"
    )
    pagado = models.BooleanField(default=True, verbose_name="¿Pagado / Abonado?")
    factura_ticket_pdf = models.FileField(
        upload_to='facturas_material/%Y/',
        blank=True,
        null=True,
        verbose_name="PDF Factura o Ticket de Compra"
    )
    notas = models.TextField(blank=True, verbose_name="Notas adicionales")

    class Meta:
        verbose_name = "Gasto de Material / Banda"
        verbose_name_plural = "Gastos de Material / Banda"
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.concepto} — {self.importe:.2f} € ({self.fecha.strftime('%d/%m/%Y')})"
