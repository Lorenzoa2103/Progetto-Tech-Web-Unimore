from django.db import models

class Profilo(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, primary_key=True)
    foto_profilo = models.ImageField(upload_to='static/propics/', blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    credito = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return self.user.username
    class Meta:
        verbose_name = 'Profilo'
        verbose_name_plural = 'Profili'