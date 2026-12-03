from django.db.models import Q
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse,  HttpResponseForbidden
from django.contrib import messages

from catalogo.models import Articolo
from chat.models import  Conversazione, Messaggio, Notifica



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def chat_list(request):
    profilo = request.user.profilo
    conversazioni = Conversazione.objects.filter(
        Q(acquirente=profilo) | Q(venditore=profilo)
    ).select_related('articolo', 'acquirente__user', 'venditore__user')
    return render(request, 'chat/chat_list.html', {'conversazioni': conversazioni})



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def avvia_chat(request, articolo_pk):
    articolo = get_object_or_404(Articolo, pk=articolo_pk)
    if articolo.venditore == request.user.profilo:
        return redirect('chat:chat_list')
    conv, _ = Conversazione.objects.get_or_create(
        articolo=articolo,
        acquirente=request.user.profilo,
        defaults={'venditore': articolo.venditore},
    )
    return redirect('chat:chat_stanza', conversazione_pk=conv.pk)



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def chat_stanza(request, conversazione_pk):
    conv = get_object_or_404(Conversazione.objects.select_related('articolo', 'acquirente__user', 'venditore__user'), pk=conversazione_pk)
    if request.user.profilo not in (conv.acquirente, conv.venditore):
        return HttpResponseForbidden("Non hai accesso a questa chat.")
    messaggi = conv.messaggi.order_by('timestamp')
    return render(request, 'chat/chat_stanza.html', {
        'conversazione': conv,
        'articolo': conv.articolo,
        'messaggi': messaggi,
    })



@login_required
@user_passes_test(lambda u: u.groups.filter(name='Registrati').exists())
def elimina_chat(request, conversazione_pk):
    if request.method == 'POST':
        conv = get_object_or_404(Conversazione, pk=conversazione_pk)
        if request.user.profilo in (conv.acquirente, conv.venditore):
            conv.delete()
            messages.info(request, "Chat eliminata.") 
    return redirect('chat:chat_list')



@login_required
def segna_notifiche_lette(request):
    if request.method == 'POST':
        request.user.notifiche.filter(letta=False).update(letta=True)
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False, 'error': 'Metodo non consentito'}, status=405)