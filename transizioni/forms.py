from transizioni.models import Offerta, Recensione, RichiestaReso
from django import forms

class OffertaForm(forms.ModelForm):
    articolo = None  # Variabile per memorizzare l'articolo associato all'offerta

    class Meta:
        model = Offerta
        fields = ['prezzo_offerta']

    def __init__(self, articolo, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.articolo = articolo

    def clean_prezzo_offerta(self):
        prezzo_offerta = self.cleaned_data.get('prezzo_offerta') #what does cleaned data do? -> 
        # cleaned_data è il dizionario che Django riempie durante is_valid() con i valori già validati e convertiti nel tipo Python corretto — qui Decimal, non una stringa.
        
        if prezzo_offerta is None or prezzo_offerta <= 0:
            raise forms.ValidationError("Il prezzo dell'offerta deve essere maggiore di zero.")
        if self.articolo and prezzo_offerta >= self.articolo.prezzo:
            raise forms.ValidationError("Il prezzo dell'offerta deve essere inferiore al prezzo dell'articolo.")
        return prezzo_offerta


class RecensioneForm(forms.ModelForm):
    class Meta:
        model = Recensione
        fields = ['voto', 'commento']

class RichiestaResoForm(forms.ModelForm):
    class Meta:
        model = RichiestaReso
        fields = ['motivo']
