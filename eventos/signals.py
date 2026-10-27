from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Evento


@receiver(post_save, sender=Evento)
def auto_crear_cobro_predeterminado(sender, instance, created, **kwargs):
    # Si se crea un evento y tiene importe base, generar el cobro único predeterminado
    if created and instance.total_a_cobrar_cliente > 0:
        from tesoreria.models import CobroCliente
        if not instance.cobros.exists():
            CobroCliente.objects.create(
                evento=instance,
                importe=instance.total_a_cobrar_cliente,
                cobrado=False
            )
