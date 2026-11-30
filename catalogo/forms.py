from django import forms
from .models import Articolo, immaginiArticolo
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

class ArticoloForm(forms.ModelForm):
    class Meta:
        model = Articolo
        fields = ['titolo', 'categoria', 'descrizione', 'marca', 'taglia', 'stato_usura', 'prezzo']
        
    immagine = forms.ImageField(required=True, label='Immagine')
    helper = FormHelper()

    helper.form_method = 'post'
    helper.add_input(Submit('Submit', 'Pubblica'))