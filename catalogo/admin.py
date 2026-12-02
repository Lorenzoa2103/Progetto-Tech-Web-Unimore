from django.contrib import admin
from .models import Categoria, Articolo, immaginiArticolo

admin.site.register(Categoria)
admin.site.register(Articolo)
admin.site.register(immaginiArticolo)
