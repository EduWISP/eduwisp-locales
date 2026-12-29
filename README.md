# eduwisp-locales

Traduzioni delle interfacce web di EduWISP (ADR-0049) · *Translations of the EduWISP web interfaces (ADR-0049)*.

## Italiano

Tutti i moduli scrivono i testi in italiano e li segnano da tradurre (`{% translate %}`,
`gettext`). Questo pacchetto contiene un solo catalogo gettext (`django`) per tutti i moduli:

```
eduwisp_locales/locale/<lingua>/LC_MESSAGES/django.po   # testi e traduzioni
eduwisp_locales/locale/<lingua>/LC_MESSAGES/django.mo   # compilato, usato dal server
```

Il progetto Django lo usa con:

```python
import eduwisp_locales

LANGUAGES = eduwisp_locales.LINGUE
LOCALE_PATHS = [eduwisp_locales.cartella()]
```

- Nel menu compaiono solo le lingue di `LINGUE`, cioè quelle complete: oggi italiano e inglese.
  Il francese ha già il suo file, ma entra nel menu solo quando è completo.
- Senza traduzione si vede l'italiano.
- Nelle informative e nei moduli legali fa fede la versione italiana.

### Per chi traduce

Basta modificare il file `django.po` della lingua: scrivi la traduzione in `msgstr` e lascia
uguali i segnaposto come `%(nome)s`. Poi:

```sh
pip install -e ".[strumenti]"
python strumenti/aggiorna.py --solo-mo   # ricompila i .mo
pytest -q                                # controlla segnaposto e completezza
```

### Per chi sviluppa

Dopo aver cambiato i testi di un modulo, con i repository dei moduli accanto a questo:

```sh
python strumenti/aggiorna.py             # estrae i testi da ../eduwisp-* e aggiorna .po e .mo
python strumenti/segna_pagine.py X.html  # aiuto per segnare i testi semplici di una pagina
```

Serve gettext (`xgettext`, `msgmerge`). Le voci che `msgmerge` ha solo indovinato restano
«fuzzy» e non si usano finché qualcuno non le controlla.

## English

All modules write their texts in Italian and mark them for translation. This package holds one
gettext catalogue (`django`) for every module. Only complete languages (`LINGUE`, today Italian
and English) appear in the language menu; untranslated texts show in Italian. To translate, edit
`django.po`, keep placeholders such as `%(nome)s` unchanged, then run
`python strumenti/aggiorna.py --solo-mo` and `pytest -q`. For legal notices and forms the Italian
version prevails.

Licenza / License: AGPL-3.0-or-later. Vedi / see [NOTICE.md](NOTICE.md).
