from django.db import models

class Offerta(models.Model):
    id = models.AutoField(primary_key=True)

    articolo = models.ForeignKey('catalogo.Articolo', on_delete=models.CASCADE, related_name='offerte')
    acquirente = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='offerte')
    prezzo_offerta = models.DecimalField(max_digits=10, decimal_places=2)
    stato = models.CharField(choices=[
        ('in_attesa', 'In attesa'),
        ('accettata', 'Accettata'),
        ('rifiutata', 'Rifiutata'),
        ('controfferta', 'Controfferta'),
        ('annullata', 'Annullata')
    ], default='in_attesa')
    data_ora_offerta = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Offerta di {self.acquirente} per {self.articolo} - {self.data_ora_offerta}"
    class Meta:
        verbose_name = 'Offerta'
        verbose_name_plural = 'Offerte'


class Transazione(models.Model):
    id = models.AutoField(primary_key=True)

    articolo = models.ForeignKey('catalogo.Articolo', on_delete=models.CASCADE, related_name='transazioni')
    acquirente = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='transazioni')
    venditore = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='transazioni_venditore')
    prezzo_finale = models.DecimalField(max_digits=10, decimal_places=2)
    codice_tracciamento = models.CharField(max_length=100, blank=True, null=True)
    data_ora_transazione = models.DateTimeField(auto_now_add=True)
    stato = models.CharField(choices=[
        ('approvato', 'Approvato'),
        ('spedito', 'Spedito'),
        ('ricevuto', 'Ricevuto'),
        ('annullato', 'Annullato'),
        ('reso', 'Reso')
    ], default='approvato')
    data_ora_ricezione = models.DateTimeField(blank=True, null=True) 

    def __str__(self):
        return f"Transazione di {self.acquirente} per {self.articolo} - {self.data_ora_transazione}"
    class Meta:
        verbose_name = 'Transazione'
        verbose_name_plural = 'Transazioni'


class Pacco(models.Model):
    id = models.AutoField(primary_key=True)

    transazione = models.OneToOneField('transizioni.Transazione', on_delete=models.CASCADE, related_name='pacco')
    peso = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"Pacco per {self.transazione} - Peso: {self.peso} kg"
    class Meta:
        verbose_name = 'Pacco'
        verbose_name_plural = 'Pacchi'

    
class Recensione(models.Model):
    id = models.AutoField(primary_key=True)

    transazione = models.ForeignKey('transizioni.Transazione', on_delete=models.CASCADE, related_name='recensioni')
    autore = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='recensioni_autore')
    destinatario = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='recensioni_destinatario')
    voto = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    commento = models.TextField(max_length=1000, blank=True, null=True)
    data_ora_recensione = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Recensione di {self.autore} per {self.destinatario} - {self.data_ora_recensione}"
    class Meta:
        verbose_name = 'Recensione'
        verbose_name_plural = 'Recensioni'


class RichiestaReso(models.Model):

    id = models.AutoField(primary_key=True)
    transazione = models.ForeignKey('transizioni.Transazione', on_delete=models.CASCADE, related_name='richieste_reso')
    pacco = models.OneToOneField('transizioni.Pacco', on_delete=models.CASCADE, related_name='richiesta_reso', null=True, blank=True)
    motivo = models.TextField(max_length=1000)
    data_richiesta_reso = models.DateTimeField(auto_now_add=True) #entro 14gg dalla ricezione del pacco
    valutazione_staff = models.CharField(choices=[
        ('in_attesa', 'In attesa'),
        ('approvata', 'Approvata'),
        ('rifiutata', 'Rifiutata')
    ], default='in_attesa')

    def __str__(self):
        return f"Richiesta di reso per {self.transazione} - {self.data_richiesta_reso}"
    class Meta:
        verbose_name = 'Richiesta di Reso'
        verbose_name_plural = 'Richieste di Reso'