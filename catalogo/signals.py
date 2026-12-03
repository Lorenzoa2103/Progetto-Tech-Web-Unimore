from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import immaginiArticolo


@receiver(post_delete, sender=immaginiArticolo)
def delete_article_image_file(sender, instance, **kwargs):
    if instance.immagine:
        instance.immagine.delete(save=False)
