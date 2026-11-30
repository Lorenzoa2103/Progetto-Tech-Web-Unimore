from django.contrib import admin
from .models import Offerta, Transazione, Pacco, Recensione, RichiestaReso

admin.site.register(Offerta)
admin.site.register(Transazione)
admin.site.register(Pacco)
admin.site.register(Recensione)
admin.site.register(RichiestaReso)
