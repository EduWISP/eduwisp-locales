#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Segna da tradurre i testi semplici delle pagine Django (ADR-0049).

    python strumenti/segna_pagine.py pagina.html [...]

Avvolge in {% translate %} i testi tra i tag HTML senza variabili, e gli attributi aria-label,
title, placeholder e alt senza variabili; aggiunge {% load i18n %}. Non tocca i testi con
{{ variabili }}: li elenca, da sistemare a mano con {% blocktranslate %} (una frase intera si
traduce meglio di pezzi). Va sempre riletta la differenza prima di salvare il lavoro.
"""

import re
import sys

TAG_MODELLO = re.compile(r"(\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\})", re.S)
ATTRIBUTO = re.compile(r'\b(aria-label|title|placeholder|alt)="([^"{}]*[A-Za-zÀ-ÿ][^"{}]*)"')
SALTA = re.compile(r"(<style\b.*?</style>|<script\b.*?</script>|<!--.*?-->)", re.S | re.I)
LETTERA = re.compile(r"[A-Za-zÀ-ÿ]")


def avvolgi(t):
    if "\n" in t:
        # Un tag {% translate %} deve stare su una riga sola: su più righe Django non lo legge.
        if "{%" in t:
            return None
        return f"{{% blocktranslate trimmed %}}{t}{{% endblocktranslate %}}"
    if '"' in t or "\\" in t:
        return None
    return f'{{% translate "{t}" %}}'


def testo(nodo, segnala):
    """Un testo tra due tag HTML, che può contenere tag di modello."""
    if "{{" in nodo:
        semplice = TAG_MODELLO.sub("", nodo)
        if LETTERA.search(semplice):
            segnala(nodo.strip())
        return nodo
    pezzi = TAG_MODELLO.split(nodo)
    for i, p in enumerate(pezzi):
        if i % 2 or not LETTERA.search(p):
            continue
        dentro = p.strip()
        nuovo = avvolgi(dentro)
        if nuovo is None:
            segnala(dentro)
            continue
        inizio = p[: len(p) - len(p.lstrip())]
        fine = p[len(p.rstrip()) :]
        pezzi[i] = inizio + nuovo + fine
    return "".join(pezzi)


def segna(s, segnala):
    parti = SALTA.split(s)
    for k in range(0, len(parti), 2):
        blocco = parti[k]
        # Gli attributi prima, poi i testi tra i tag.
        blocco = ATTRIBUTO.sub(
            lambda m: f'{m.group(1)}="{avvolgi(m.group(2)) or m.group(2)}"', blocco
        )
        pezzi = re.split(r"(<[^<>]*>)", blocco)
        for i in range(0, len(pezzi), 2):
            if "translate" in pezzi[i] and "{% translate" in pezzi[i] and "{{" not in pezzi[i]:
                continue
            pezzi[i] = testo(pezzi[i], segnala)
        parti[k] = "".join(pezzi)
    s = "".join(parti)
    if "{% load i18n" not in s and "translate" in s:
        righe = s.split("\n")
        dove = 0
        for n, r in enumerate(righe[:5]):
            if r.startswith("{% extends") or r.startswith("{# SPDX"):
                dove = n + 1
        righe.insert(dove, "{% load i18n %}")
        s = "\n".join(righe)
    return s


def main():
    for nome in sys.argv[1:]:
        with open(nome) as f:
            s = f.read()
        da_fare = []
        nuovo = segna(s, da_fare.append)
        with open(nome, "w") as f:
            f.write(nuovo)
        for t in da_fare:
            print(f"{nome}: a mano: {t}")


if __name__ == "__main__":
    main()
