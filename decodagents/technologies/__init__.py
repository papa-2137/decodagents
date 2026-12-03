"""Technologie analizowanych projektów: słownik nazwa → klasa i wykrycie technologii projektu.

Istnieje, żeby rejestr technologii był jednym, zwykłym słownikiem - bez dekoratorów i
automatycznego wykrywania (reguła 10 w `AGENTS.md`). Dodanie technologii to nowy plik
w tym pakiecie i jedna linia w `TECHNOLOGIES`.
Warstwa: technologie, używane przez skaner.
"""

import decodagents.technologies.base as _base
import decodagents.technologies.nice as _nice
import decodagents.technologies.python as _python
import decodagents.technologies.uipath as _uipath


TECHNOLOGIES = {
    "python": _python.PythonTechnology,
    "uipath": _uipath.UiPathTechnology,
    "nice": _nice.NiceTechnology,
}


def detect_technology(
    root: str,
    files: list[str],
) -> _base.Technology | None:
    """Zwraca technologię projektu (pierwszą ze słownika, której `detect` odpowie tak) albo `None`.

    Po co: skaner wybiera technologię bez znajomości języków - pyta po kolei każdą.

    Uwaga: technologia bez implementacji `detect` (pusta klasa) jest pomijana.
    """
    for technology_class in TECHNOLOGIES.values():
        technology = technology_class()
        try:
            detected = technology.detect(root, files)
        except NotImplementedError:
            detected = False
        if detected:
            return technology
    no_technology = None
    return no_technology
