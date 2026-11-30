from django.db import models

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