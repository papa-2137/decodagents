"""Technologia NICE - pusta klasa z opisem, czego potrzebuje kontrakt (implementuje zespół NICE).

Istnieje, żeby słownik technologii i test kontraktu znały NICE od początku, a osoba
z zespołu NICE wiedziała, co dopisać - bez zmian w reszcie programu (W9).
Warstwa: technologia, używana przez skaner.

Czego potrzebuje kontrakt w NICE (wskazówki dla implementującego):
- `detect`: charakterystyczne pliki projektu NICE (rozwiązanie, pliki procesów).
- `is_source`: pliki procesów i skryptów projektu.
- `find_entrypoints`: proces startowy rozwiązania.
- `units`, `references`: procesy, podprocesy i wywołania między nimi, z zakresami linii.
- `find_hooks`: punkty rozszerzenia frameworka zespołu - nazwy z pliku wiedzy frameworka.
- `prepare_code`: postać pliku czytelna dla modelu, z numerami linii oryginału.
Projekt przykładowy dla testu kontraktu: `tests/przyklady/nice/`.
"""

import decodagents.technologies.base as _base


class NiceTechnology(_base.Technology):
    """Technologia NICE - do implementacji przez zespół NICE według kontraktu z `base.py`.

    Po co: miejsce na wiedzę o projektach NICE; dopóki jest puste, metody wymagane rzucają
    `NotImplementedError`.
    """

    name = "nice"
