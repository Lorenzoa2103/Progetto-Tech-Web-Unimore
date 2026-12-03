from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Profilo


@receiver(post_delete, sender=Profilo)
def delete_profile_image_file(sender, instance, **kwargs):
    if instance.foto_profilo:
        instance.foto_profilo.delete(save=False)
