from django.apps import AppConfig


class CatalogoConfig(AppConfig):
    name = 'catalogo'

    
    def ready(self):
        """importa signals per assicurarsi che siano registrati quando l'app viene avviata
            Viene messo in ready() per garantire che i segnali siano registrati solo quando l'app viene avviata, 
            evitando problemi di importazione circolare.
        """
        from . import signals
