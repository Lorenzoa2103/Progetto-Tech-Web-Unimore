from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic.edit import CreateView

def home(request):
    return render(request, 'home.html', context={'title': 'Home - Mercato c2c'})


class UserCreateView(CreateView):
    pass


