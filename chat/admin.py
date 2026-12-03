from django.contrib import admin
from .models import Messaggio, Notifica, Conversazione

admin.site.register(Messaggio)
admin.site.register(Notifica)
admin.site.register(Conversazione)