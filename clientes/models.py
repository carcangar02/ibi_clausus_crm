from django.db import models


class Cliente(models.Model):
    TIPO_CHOICES = [
        ('particular', 'Particular'),
        ('asociacion', 'Asociación / Comisión de Fiestas'),
        ('ayuntamiento', 'Ayuntamiento'),
        ('cofradia', 'Hermandad / Cofradía'),
        ('otro', 'Otro'),
    ]

    nombre = models.CharField(max_length=200, verbose_name="Nombre o Razón Social")
    cif_nif = models.CharField(max_length=20, blank=True, verbose_name="CIF / NIF")
    tipo = models.CharField(max_length=50, choices=TIPO_CHOICES, default='asociacion', verbose_name="Tipo de Entidad")
    telefono = models.CharField(max_length=50, blank=True, verbose_name="Teléfono")
    email = models.EmailField(blank=True, verbose_name="Correo Electrónico")
    direccion = models.CharField(max_length=255, blank=True, verbose_name="Dirección / Localidad")
    notas = models.TextField(blank=True, verbose_name="Notas internas")
    creado_el = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Cliente / Entidad"
        verbose_name_plural = "Clientes / Entidades"
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"

    @property
    def total_facturado(self):
        total = sum(c.importe_total for e in self.eventos.all() for c in e.cobros.all())
        return total

    @property
    def total_cobrado(self):
        total = sum(c.importe_total for e in self.eventos.all() for c in e.cobros.filter(cobrado=True))
        return total

    @property
    def total_pendiente(self):
        return self.total_facturado - self.total_cobrado
