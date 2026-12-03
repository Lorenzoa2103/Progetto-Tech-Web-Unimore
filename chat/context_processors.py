"""
Context processor: serve per avere notifiche e gruppi disponibili in tutte le pagine del sito, senza doverli passare manualmente a ogni view.
"""
def navigazione_context(request):
    user = request.user
    if user.is_authenticated:
        # Ottieni le ultime 20 notifiche dell'utente, conta quelle non lette
        notifiche_utente = user.notifiche.all()[:20]
        notifiche_non_lette = user.notifiche.filter(letta=False).count()

        # Ottieni i gruppi dell'utente
        is_staff = user.groups.filter(name='Staff').exists()
        is_registrato = user.groups.filter(name='Registrati').exists()

        return {
            'notifiche_utente': notifiche_utente,
            'notifiche_non_lette': notifiche_non_lette,
            'is_staff_group': is_staff,
            'is_registrati_group': is_registrato,
        }
    else: return {
        'notifiche_utente': [],
        'notifiche_non_lette': 0,
        'is_staff_group': False,
        'is_registrati_group': False,
    }