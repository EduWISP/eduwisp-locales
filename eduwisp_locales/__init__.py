# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Traduzioni delle interfacce di EduWISP (ADR-0049).

Un solo dominio gettext ``django`` per tutti i moduli. Il testo di partenza è l'italiano: senza
traduzione si vede l'italiano. Le impostazioni del progetto usano::

    LOCALE_PATHS = [eduwisp_locales.cartella()]
    LANGUAGES = eduwisp_locales.LINGUE
"""

from pathlib import Path

# Lingue offerte nel menu: solo quelle con la traduzione completa.
LINGUE = [("it", "Italiano"), ("en", "English")]
# Lingue con un file .po, anche se non ancora complete (non compaiono nel menu).
TUTTE = ["en", "fr"]


def cartella() -> str:
    """Cartella da mettere in LOCALE_PATHS."""
    return str(Path(__file__).resolve().parent / "locale")
