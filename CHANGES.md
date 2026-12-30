# Modifiche / Changes

## Non rilasciato / Unreleased

- Pannello di gestione dei server (porta 9443) in inglese: i suoi testi stanno nel catalogo `eduwisp-iso` con quelli dell'installatore; `aggiorna.py` legge anche `_()` e `N_()` del pannello. *Server management panel in English.*
- Catalogo dell'installatore con `Content-Type: charset=UTF-8`: senza, Python non lo leggeva. Righe del riepilogo e degli accessi tradotte. *Installer catalogue readable by Python gettext.*
- Catalogo `eduwisp-iso` per l'installatore della ISO, con l'inglese completo; `segna_python.py` segna i testi dei programmi Python senza Django. *Installer catalogue with complete English.*
- Inglese completo per il modulo della scuola. *English complete for the school module.*
- Inglese completo per la dashboard dei server. *English complete for the server dashboard.*
- Inglese completo per il modulo utenti. `segna_pagine.py` usa `blocktranslate trimmed` per i testi su più righe: un `{% translate %}` spezzato non viene letto da Django. *English complete for the users module; multi-line texts handled.*

## 1.0.0

- Primo rilascio: catalogo unico per tutti i moduli, italiano di partenza, inglese completo per
  famiglia e portale, francese avviato; strumenti di estrazione e controlli (ADR-0049).
  *First release: one catalogue for every module, Italian source, complete English for family and
  portal, French started; extraction tools and checks (ADR-0049).*
