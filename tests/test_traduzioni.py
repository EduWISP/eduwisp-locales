# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Le traduzioni sono valide, compilate e complete per le lingue offerte nel menu."""

import gettext
import importlib.util
import re
from pathlib import Path

import polib
import pytest

import eduwisp_locales

QUI = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("aggiorna", QUI / "strumenti" / "aggiorna.py")
aggiorna = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aggiorna)

SEGNAPOSTO = re.compile(r"%\(\w+\)[sd]|%[sd]|\{\w*\}")


def test_lingue():
    assert eduwisp_locales.LINGUE[0] == ("it", "Italiano")
    for codice, _ in eduwisp_locales.LINGUE[1:]:
        assert codice in eduwisp_locales.TUTTE


def test_mo_aggiornati():
    assert aggiorna.verifica()


@pytest.mark.parametrize("codice", [c for c, _ in eduwisp_locales.LINGUE[1:]])
@pytest.mark.parametrize("dominio", ["django", "eduwisp-iso"])
def test_lingue_offerte_complete(codice, dominio):
    po = polib.pofile(str(Path(eduwisp_locales.cartella()) / codice / f"LC_MESSAGES/{dominio}.po"))
    mancanti = [v.msgid for v in po if not v.obsolete and (not v.translated() or v.fuzzy)]
    assert not mancanti, f"{codice}: {len(mancanti)} testi senza traduzione, es. {mancanti[:3]}"


@pytest.mark.parametrize("po_path", aggiorna.file_po(), ids=lambda p: f"{p.parts[-3]}-{p.stem}")
def test_segnaposto_uguali(po_path):
    """Una traduzione non deve perdere né inventare segnaposto: la pagina andrebbe in errore."""
    for v in polib.pofile(str(po_path)):
        if v.translated() and not v.msgid_plural:
            assert sorted(SEGNAPOSTO.findall(v.msgid)) == sorted(SEGNAPOSTO.findall(v.msgstr)), (
                v.msgid
            )


@pytest.mark.parametrize("dominio", ["django", "eduwisp-iso"])
def test_mo_leggibile_da_python(dominio):
    """gettext della libreria standard (installatore) deve leggere ogni catalogo."""
    t = gettext.translation(dominio, eduwisp_locales.cartella(), languages=["en"])
    assert t.info().get("content-type", "").lower().endswith("charset=utf-8")


def test_mo_leggibile():
    t = gettext.translation("django", eduwisp_locales.cartella(), languages=["en"])
    assert t.gettext("") is not None


def test_segna_pagine_testo_su_piu_righe():
    spec = importlib.util.spec_from_file_location(
        "segna_pagine", Path(__file__).resolve().parents[1] / "strumenti" / "segna_pagine.py"
    )
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.avvolgi("Una riga") == '{% translate "Una riga" %}'
    assert m.avvolgi("Prima\nseconda") == (
        "{% blocktranslate trimmed %}Prima\nseconda{% endblocktranslate %}"
    )


def test_segna_python_fstring_e_configurazione():
    spec = importlib.util.spec_from_file_location(
        "segna_python", Path(__file__).resolve().parents[1] / "strumenti" / "segna_python.py"
    )
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    nuovo, n = m.segna('x = f"Disco da cancellare: {r[\'disco\']}"\ny = "UUID=1 / ext4\\n"\n')
    assert n == 1
    assert "_(\"Disco da cancellare: {disco}\").format(disco=r['disco'])" in nuovo
    assert 'y = "UUID=1 / ext4\\n"' in nuovo
