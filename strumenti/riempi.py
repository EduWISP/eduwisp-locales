#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Riempie un .po con le traduzioni di un file Python con i dizionari T e P (singolari, plurali).

    python strumenti/riempi.py en traduzioni.py

Non sovrascrive le traduzioni già presenti; toglie il segno «fuzzy» solo dove scrive.
"""

import runpy
import sys
from pathlib import Path

import polib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eduwisp_locales  # noqa: E402


def main():
    lingua, sorgente = sys.argv[1], sys.argv[2]
    d = runpy.run_path(sorgente)
    t, p = d.get("T", {}), d.get("P", {})
    percorso = Path(eduwisp_locales.cartella()) / lingua / "LC_MESSAGES" / "django.po"
    po = polib.pofile(str(percorso))
    scritte = 0
    for v in po:
        if v.translated() and not v.fuzzy:
            continue
        if v.msgid_plural and v.msgid in p:
            v.msgstr_plural = {0: p[v.msgid][0], 1: p[v.msgid][1]}
        elif not v.msgid_plural and v.msgid in t:
            v.msgstr = t[v.msgid]
        else:
            continue
        if v.fuzzy:
            v.flags.remove("fuzzy")
        scritte += 1
    po.save(str(percorso))
    mancano = [v.msgid for v in po if not v.obsolete and (not v.translated() or v.fuzzy)]
    print(f"{lingua}: {scritte} scritte, {len(mancano)} mancanti")
    for m in mancano[:20]:
        print("  manca:", repr(m))


if __name__ == "__main__":
    main()
