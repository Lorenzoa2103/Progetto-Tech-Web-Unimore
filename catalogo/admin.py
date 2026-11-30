from django.contrib import admin
from .models import categoria, Articolo, immaginiArticolo

admin.site.register(categoria)
admin.site.register(Articolo)
admin.site.register(immaginiArticolo)
