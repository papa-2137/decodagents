"""Technologia Python: wiedza o kodzie robotów w Pythonie (pliki, jednostki, importy, punkty wejścia).

Istnieje jako jedyne miejsce, które zna składnię Pythona - tylko ten moduł importuje `ast`
(reguła 10 w `AGENTS.md`). Metody kontraktu dochodzą w krokach 23-25; do tego czasu
metody wymagane rzucają `NotImplementedError` z klasy bazowej.
Warstwa: technologia, używana przez skaner.
"""

import decodagents.technologies.base as _base


class PythonTechnology(_base.Technology):
    """Technologia Python (roboty w czystym Pythonie i na frameworku roboforge).

    Po co: daje skanerowi pewne fakty o kodzie Pythona bez wywołania modelu.
    """

    name = "python"
