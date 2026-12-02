from django.contrib.auth.models import Group
from catalogo.models import Categoria

# eseguibile con comando
# python manage.py shell -c "from Progetto.initcmds import init_db; init_db()"
def init_db():
    """
    Popola in modo idempotente i dati base del DB:
    - Gruppi: 'Registrati', 'Staff'
    - Categorie: 'Oggetti', 'Vestiti', 'Videogiochi'

    Uso da terminale:
        python manage.py shell -c "from Progetto.initcmds import init_db; init_db()"
    """
    for nome_gruppo in ('Registrati', 'Staff'):
        Group.objects.get_or_create(name=nome_gruppo)

    categorie_default = [
        ('Oggetti', {'ha_marca': True, 'ha_taglia': False}),
        ('Vestiti', {'ha_marca': True, 'ha_taglia': True}),
        ('Videogiochi', {'ha_marca': False, 'ha_taglia': False}),
    ]
    for nome, defaults in categorie_default:
        cat, created = Categoria.objects.get_or_create(nome=nome, defaults=defaults)
        if not created:
            cat.ha_marca = defaults['ha_marca']
            cat.ha_taglia = defaults['ha_taglia']
            cat.save()

    print("init_db completato: gruppi e categorie pronti.")
