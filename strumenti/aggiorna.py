#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Estrae i testi da tradurre dai moduli e aggiorna i file .po e .mo (ADR-0049).

    python strumenti/aggiorna.py              # moduli accanto a questo repository (../eduwisp-*)
    python strumenti/aggiorna.py --solo-mo    # ricompila solo i .mo dai .po
    python strumenti/aggiorna.py --verifica   # per i controlli: i .mo corrispondono ai .po

Usa il comando makemessages di Django (serve gettext: xgettext e msgmerge) su una cartella di
lavoro con i collegamenti ai pacchetti dei moduli; compila i .mo con polib, così il risultato è
uguale su ogni macchina.
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QUI))

import eduwisp_locales  # noqa: E402

# Moduli con pagine o messaggi per le persone, nell'ordine dell'ADR-0049.
MODULI = [
    "eduwisp-family",
    "eduwisp-portal",
    "eduwisp-users",
    "eduwisp-dashboard",
    "eduwisp-school",
    "eduwisp-wellbeing",
    "eduwisp-devices",
    "eduwisp-apps",
    "eduwisp-audit",
    "eduwisp-api",
]


# Installatore della ISO (non Django): un catalogo a parte, dominio «eduwisp-iso».
ISO = ("eduwisp-family-iso", "eduwisp-installer")
PANNELLO = (
    ("eduwisp-family-iso", "management", "eduwisp_management.py"),
    ("eduwisp-family-iso", "management", "cert-worker.py"),
    ("eduwisp-family-iso", "management", "proxy-worker.py"),
)
DOMINIO_ISO = "eduwisp-iso"


def file_po():
    return sorted(Path(eduwisp_locales.cartella()).glob("*/LC_MESSAGES/*.po"))


def compila(po_path):
    import polib

    po = polib.pofile(str(po_path))
    # Le voci «fuzzy» (indovinate da msgmerge) non si usano finché qualcuno non le controlla.
    for voce in po:
        if voce.fuzzy:
            voce.msgstr = ""
            voce.msgstr_plural = {k: "" for k in voce.msgstr_plural}
    return po.to_binary()


def solo_mo():
    for po in file_po():
        po.with_suffix(".mo").write_bytes(compila(po))


def verifica():
    errori = [str(po) for po in file_po() if po.with_suffix(".mo").read_bytes() != compila(po)]
    for e in errori:
        print(f"{e}: il .mo non corrisponde al .po (lancia aggiorna.py --solo-mo)")
    return not errori


def estrai(radice):
    import django
    from django.conf import settings
    from django.core.management import call_command

    settings.configure(USE_I18N=True, LOCALE_PATHS=[eduwisp_locales.cartella()])
    django.setup()
    with tempfile.TemporaryDirectory() as lavoro:
        trovati = 0
        for modulo in MODULI:
            pacchetto = modulo.replace("-", "_")
            sorgente = radice / modulo / pacchetto
            if sorgente.is_dir():
                os.symlink(sorgente, Path(lavoro) / pacchetto)
                trovati += 1
            else:
                print(f"manca {sorgente}: saltato")
        if not trovati:
            raise SystemExit("nessun modulo trovato")
        prima = os.getcwd()
        os.chdir(lavoro)
        try:
            call_command(
                "makemessages",
                locale=eduwisp_locales.TUTTE,
                domain="django",
                symlinks=True,
                ignore_patterns=["*/tests/*", "*/migrations/*", "tests", "migrations"],
                no_obsolete=True,
                add_location="file",
                verbosity=0,
            )
        finally:
            os.chdir(prima)
    estrai_iso(radice)
    intestazioni()
    solo_mo()


def estrai_iso(radice):
    """Testi dell'installatore e del pannello di gestione con xgettext (_(…) e N_(…)).

    Uniti ai .po di ogni lingua.
    """
    import subprocess

    import polib

    cartella = radice.joinpath(*ISO)
    sorgenti = sorted(str(p) for p in cartella.glob("*.py"))
    for parti in PANNELLO:
        pannello = radice.joinpath(*parti)
        if pannello.exists():
            sorgenti.append(str(pannello))
    if not sorgenti:
        print(f"manca {cartella}: saltato")
        return
    with tempfile.TemporaryDirectory() as lavoro:
        pot = Path(lavoro) / "iso.pot"
        subprocess.run(
            [
                "xgettext",
                "--language=Python",
                "--keyword=_",
                "--keyword=N_",
                "--from-code=UTF-8",
                "--add-location=file",
                "-o",
                str(pot),
                *[os.path.relpath(p, radice) for p in sorgenti],
            ],
            check=True,
            cwd=radice,
        )
        modello = polib.pofile(str(pot))
    for lingua in eduwisp_locales.TUTTE:
        percorso = Path(eduwisp_locales.cartella()) / lingua / "LC_MESSAGES" / f"{DOMINIO_ISO}.po"
        percorso.parent.mkdir(parents=True, exist_ok=True)
        po = polib.pofile(str(percorso)) if percorso.exists() else polib.POFile()
        po.merge(modello)
        po[:] = [v for v in po if not v.obsolete]
        # Senza Content-Type gettext di Python legge il .mo come ASCII:
        # si ferma sulle lettere accentate.
        po.metadata.update(
            {
                "MIME-Version": "1.0",
                "Content-Type": "text/plain; charset=UTF-8",
                "Content-Transfer-Encoding": "8bit",
            }
        )
        po.save(str(percorso))


def intestazioni():
    import polib

    for percorso in file_po():
        po = polib.pofile(str(percorso))
        po.header = (
            "Traduzioni delle interfacce di EduWISP (ADR-0049).\n"
            "SPDX-License-Identifier: AGPL-3.0-or-later\n"
            "Copyright (C) 2026 Michele Salerno e i contributori di EduWISP"
        )
        po.metadata.update(
            {
                "Project-Id-Version": "eduwisp-locales",
                "Report-Msgid-Bugs-To": "https://github.com/EduWISP/eduwisp-locales/issues",
                "Last-Translator": "EduWISP",
                "Language-Team": "EduWISP",
                "Language": percorso.parts[-3],
            }
        )
        po.metadata.pop("POT-Creation-Date", None)
        po.metadata_is_fuzzy = False
        po.save(str(percorso))


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--radice", default=str(QUI.parent), help="cartella con i repository dei moduli")
    g = a.add_mutually_exclusive_group()
    g.add_argument("--solo-mo", action="store_true")
    g.add_argument("--verifica", action="store_true")
    args = a.parse_args()
    if args.verifica:
        sys.exit(0 if verifica() else 1)
    if args.solo_mo:
        solo_mo()
    else:
        estrai(Path(args.radice))


if __name__ == "__main__":
    main()
