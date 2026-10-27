from django.db import models


class Instrumento(models.Model):
    FAMILIA_CHOICES = [
        ('maderas', 'Viento Madera'),
        ('metales', 'Viento Metal'),
        ('percusion', 'Percusión'),
        ('cuerda', 'Cuerda'),
        ('otro', 'Otro'),
    ]

    nombre = models.CharField(max_length=100, unique=True, verbose_name="Instrumento")
    familia = models.CharField(max_length=50, choices=FAMILIA_CHOICES, default='maderas', verbose_name="Familia Instrumental")
    dieta_sugerida = models.DecimalField(max_digits=8, decimal_places=2, default=50.00, verbose_name="Dieta Sugerida Estándar (€)")

    class Meta:
        verbose_name = "Instrumento"
        verbose_name_plural = "Instrumentos"
        ordering = ['familia', 'nombre']

    def __str__(self):
        return f"{self.nombre} ({self.get_familia_display()})"

    @property
    def es_percusion(self):
        return self.familia == 'percusion'


class Musico(models.Model):
    nombre = models.CharField(max_length=100, verbose_name="Nombre")
    apellidos = models.CharField(max_length=150, verbose_name="Apellidos")
    instrumento_principal = models.ForeignKey(
        Instrumento,
        on_delete=models.PROTECT,
        related_name='musicos',
        verbose_name="Instrumento Principal"
    )
    es_superior = models.BooleanField(default=False, verbose_name="¿Es Músico Superior / Titulado?")
    rendimiento = models.PositiveSmallIntegerField(
        default=5,
        verbose_name="Rendimiento / Compromiso (1 al 10)",
        help_text="Escala interna de 1 a 10 para la dirección"
    )
    telefono = models.CharField(max_length=50, blank=True, verbose_name="Teléfono")
    activo = models.BooleanField(default=True, verbose_name="Activo en la banda")
    notas = models.TextField(blank=True, verbose_name="Notas de dirección")
    fecha_alta = models.DateField(auto_now_add=True, verbose_name="Fecha de Alta")

    class Meta:
        verbose_name = "Músico"
        verbose_name_plural = "Músicos"
        ordering = ['apellidos', 'nombre']

    def __str__(self):
        return f"{self.apellidos}, {self.nombre} [{self.instrumento_principal.nombre}]"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellidos}"

    @property
    def total_asistencias(self):
        return self.convocatorias.filter(asistio=True).count()

    @property
    def total_dietas_cobradas(self):
        return sum(c.dieta_asignada for c in self.convocatorias.filter(asistio=True, pagado=True))

    @property
    def total_dietas_pendientes(self):
        return sum(c.dieta_asignada for c in self.convocatorias.filter(asistio=True, pagado=False))

    @property
    def total_transporte_cobrado(self):
        return sum(t.importe_total for t in self.transportes_conducidos.filter(pagado=True))

    @property
    def total_transporte_pendiente(self):
        return sum(t.importe_total for t in self.transportes_conducidos.filter(pagado=False))

    @property
    def balance_total_pendiente(self):
        return self.total_dietas_pendientes + self.total_transporte_pendiente
