
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth.models import User
from django import forms
from utenti.models import Profilo

class RegistrazioneForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email']



class ProfiloForm(forms.ModelForm):
    class Meta:
        model = Profilo
        fields = ['foto_profilo', 'bio']