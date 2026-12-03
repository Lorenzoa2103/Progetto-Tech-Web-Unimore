from django.db import models
from django.contrib.auth.models import User

class Messaggio(models.Model):
    id = models.AutoField(primary_key=True)
    articolo = models.ForeignKey('catalogo.Articolo', on_delete=models.CASCADE, related_name='messaggi')
    mittente = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='messaggi_inviati')
    destinatario = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='messaggi_ricevuti')
    testo = models.TextField(max_length=1000)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Messaggio da {self.mittente} a {self.destinatario} - {self.timestamp}"
    class Meta:
        verbose_name = 'Messaggio'
        verbose_name_plural = 'Messaggi'




class Notifica(models.Model):
    destinatario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifiche')
    testo = models.TextField(max_length=300)
    url = models.CharField(max_length=255, blank = True, default = '')
    letta = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Notifica'
        verbose_name_plural = 'Notifiche'

    def __str__(self):
        return f"{self.destinatario.username}: {self.testo[:40]} ({self.timestamp}) "
