from django.shortcuts import render, redirect
from django.views.generic.edit import CreateView

def home(request):
    return render(request, 'home.html', context={'title': 'Home - Mercato c2c'})



class UserCreateView(CreateView):
    pass


