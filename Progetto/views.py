from django.shortcuts import render

def home(request):
    return render(request, 'home.html', context={'title': 'Home - Mercato c2c'})




