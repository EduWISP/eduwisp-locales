#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Segna da tradurre i testi di un programma Python senza Django (ADR-0049).

    python strumenti/segna_python.py file.py [...]           # mostra cosa cambierebbe
    python strumenti/segna_python.py --scrivi file.py [...]  # cambia i file

Avvolge in _("…") le stringhe che sembrano frasi per le persone: almeno una lettera e uno spazio,
non docstring, non chiavi di dizionario, non confronti, non indici, non argomenti di comandi.
Le f-string diventano _("… {nome} …").format(nome=…). Va sempre riletta la differenza: i testi
che il programma confronta o salva non vanno tradotti.
Lancialo una volta sola per file: a un secondo giro rivede anche le chiavi già separate dai testi.
"""

import ast
import re
import sys

FRASE = re.compile(r"[A-Za-zÀ-ÿ].*\s|\s.*[A-Za-zÀ-ÿ]")
SALTA_INIZIO = ("/", "-", "%", "{", "<", "http", "#")
# Funzioni i cui argomenti non sono mai testo per le persone.
NON_TESTO = {
    "run",
    "Popen",
    "check_output",
    "call",
    "open",
    "compile",
    "match",
    "search",
    "sub",
    "split",
    "join",
    "startswith",
    "endswith",
    "replace",
    "get",
    "getenv",
    "setdefault",
    "strftime",
    "strptime",
    "connect",
    "add_class",
    "_",
    "gettext",
}


def _nome_chiamata(n):
    f = n.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _dentro_fstring(n, genitori):
    g = genitori.get(n)
    while g is not None:
        if isinstance(g, ast.JoinedStr):
            return True
        g = genitori.get(g)
    return False


def candidati(sorgente):
    albero = ast.parse(sorgente)
    genitori = {}
    for g in ast.walk(albero):
        for f in ast.iter_child_nodes(g):
            genitori[f] = g
    docstring = set()
    for n in ast.walk(albero):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (
                n.body
                and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant)
            ):
                docstring.add(n.body[0].value)
    trovati = []
    for n in ast.walk(albero):
        testo = None
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            if n in docstring or _dentro_fstring(n, genitori):
                continue
            testo = n.value
        elif isinstance(n, ast.JoinedStr):
            testo = "".join(v.value for v in n.values if isinstance(v, ast.Constant))
        else:
            continue
        if not FRASE.search(testo) or testo.lstrip().startswith(SALTA_INIZIO):
            continue
        # Contenuto di file di configurazione o comandi: mai tradotto.
        if "=" in testo or "\n" in testo.rstrip("\n"):
            continue
        g = genitori.get(n)
        if isinstance(g, (ast.Compare, ast.Subscript)) or (isinstance(g, ast.Dict) and n in g.keys):
            continue
        su = g
        while su is not None and not isinstance(su, ast.Call):
            if isinstance(su, (ast.stmt,)):
                su = None
                break
            su = genitori.get(su)
        if isinstance(su, ast.Call) and _nome_chiamata(su) in NON_TESTO:
            continue
        trovati.append(n)
    return trovati


def _sostituto(n, righe):
    def pezzo(a):
        if a.lineno == a.end_lineno:
            return righe[a.lineno - 1].encode()[a.col_offset : a.end_col_offset].decode()
        testo = [righe[a.lineno - 1].encode()[a.col_offset :].decode()]
        testo += righe[a.lineno : a.end_lineno - 1]
        testo.append(righe[a.end_lineno - 1].encode()[: a.end_col_offset].decode())
        return "\n".join(testo)

    if isinstance(n, ast.Constant):
        return f"_({pezzo(n)})"
    parti, argomenti = [], []
    for v in n.values:
        if isinstance(v, ast.Constant):
            parti.append(v.value.replace("{", "{{").replace("}", "}}"))
            continue
        espressione = pezzo(v.value)
        nome = re.sub(r"\W+", "_", espressione.split("[")[-1].split(".")[-1]).strip("_") or "v"
        nome = nome if nome.isidentifier() and not nome[0].isdigit() else "v"
        base, i = nome, 2
        while any(a[0] == nome and a[1] != espressione for a in argomenti):
            nome, i = f"{base}{i}", i + 1
        if not any(a[0] == nome for a in argomenti):
            argomenti.append((nome, espressione))
        formato = ""
        if v.format_spec is not None:
            formato = ":" + "".join(
                c.value for c in v.format_spec.values if isinstance(c, ast.Constant)
            )
        conv = {-1: "", 115: "!s", 114: "!r", 97: "!a"}[v.conversion]
        parti.append("{" + nome + conv + formato + "}")
    testo = repr("".join(parti))
    if testo.startswith("'") and '"' not in testo:
        testo = '"' + testo[1:-1].replace("\\'", "'") + '"'
    return f"_({testo}).format(" + ", ".join(f"{a}={e}" for a, e in argomenti) + ")"


def segna(sorgente):
    righe = sorgente.split("\n")
    nodi = sorted(candidati(sorgente), key=lambda n: (n.lineno, n.col_offset), reverse=True)
    for n in nodi:
        nuovo = _sostituto(n, righe)
        inizio = righe[n.lineno - 1].encode()
        fine = righe[n.end_lineno - 1].encode()
        testa = inizio[: n.col_offset].decode()
        coda = fine[n.end_col_offset :].decode()
        righe[n.lineno - 1 : n.end_lineno] = (testa + nuovo + coda).split("\n")
    return "\n".join(righe), len(nodi)


def main(argv):
    scrivi = "--scrivi" in argv
    for p in [a for a in argv if a != "--scrivi"]:
        sorgente = open(p, encoding="utf-8").read()
        nuovo, n = segna(sorgente)
        ast.parse(nuovo)
        print(f"{p}: {n} testi")
        if scrivi:
            open(p, "w", encoding="utf-8").write(nuovo)


if __name__ == "__main__":
    main(sys.argv[1:])
