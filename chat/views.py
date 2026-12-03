from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse

from catalogo.models import Articolo
from chat.models import Messaggio, Notifica

@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def chat_stanza(request, articolo_pk):
    
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    messaggi = Messaggio.objects.filter(articolo=articolo).order_by('timestamp')

    return render(request, 'chat/chat_stanza.html', {'articolo': articolo, 'messaggi': messaggi})


@login_required
def segna_notifiche_lette(request):
    if request.method == 'POST':
        request.user.notifiche.filter(letta=False).update(letta=True)
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False, 'error': 'Metodo non consentito'}, status=405)