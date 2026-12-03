from django.db import models

class Categoria(models.Model):
    nome = models.CharField(max_length=100)
    ha_marca = models.BooleanField(default=True)
    ha_taglia = models.BooleanField(default=True)
    def __str__(self):
        return self.nome
    class Meta:
        verbose_name = 'Categoria'
        verbose_name_plural = 'Categorie'


class Articolo(models.Model):
    id = models.AutoField(primary_key=True)

    venditore = models.ForeignKey('utenti.Profilo', on_delete=models.CASCADE, related_name='articoli')
    categoria = models.ForeignKey('catalogo.categoria', on_delete=models.CASCADE, related_name='articoli')
    preferiti = models.ManyToManyField('utenti.Profilo', related_name='preferiti', blank=True)
    immagini = models.ManyToManyField('catalogo.immaginiArticolo', related_name='articoli', blank=True)

    titolo = models.CharField(max_length=200)
    descrizione = models.TextField(max_length=1000)
    marca = models.CharField(max_length=20, blank=True, default='')
    taglia = models.CharField(max_length=5, blank=True, default='')
    STATO_USURA_CHOICES = [
        ('Nuovo', 'Nuovo'),
        ('Come nuovo', 'Come nuovo'),
        ('Buono', 'Buono'),
        ('Accettabile', 'Accettabile'),
        ('Malridotto', 'Malridotto'),
    ]
    stato_usura = models.CharField(choices=STATO_USURA_CHOICES, default='Nuovo')
    prezzo = models.DecimalField(max_digits=10, decimal_places=2)
    data_pubblicazione = models.DateTimeField(auto_now_add=True)

    STATO_ANNUNCIO_CHOICES = [
        ('Disponibile', 'Disponibile'),
        ('Venduto', 'Venduto'),
        ('Rimosso', 'Rimosso'),
    ]
    stato_annuncio = models.CharField(choices=STATO_ANNUNCIO_CHOICES, default='Disponibile')

    def __str__(self):
        return f"{self.titolo} - {self.venditore.user.username}"
    class Meta:
        verbose_name = 'Articolo'
        verbose_name_plural = 'Articoli'


class immaginiArticolo(models.Model):
    articolo = models.ForeignKey('catalogo.Articolo', on_delete=models.CASCADE, related_name='immagini_articolo')
    immagine = models.ImageField(upload_to='static/articoli_imgs/', blank=False, null=False)

    def __str__(self):
        return f"Immagine per {self.articolo}"
    class Meta:
        verbose_name = 'Immagine Articolo'
        verbose_name_plural = 'Immagini Articolo'