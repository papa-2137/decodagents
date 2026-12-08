"""Technologia UiPath - pusta klasa z opisem tego, czego potrzebuje kontrakt (implementuje zespół UiPath).

Istnieje, żeby zespół UiPath wiedział, co dopisać, i żeby ta technologia dała się włączyć w `config.yaml`
bez zmian w reszcie programu. Dopóki klasa jest pusta, program zgłasza, że technologia nie jest zaimplementowana.
Warstwa: technologia, używana przez skaner i agentów.

Czego potrzebuje kontrakt (`technologies/base.py`) w UiPath - wskazówki dla implementującego:
- `detect`: plik `project.json` w katalogu głównym robota.
- `is_source`: pliki `.xaml` (workflow) i ewentualnie `.cs` albo `.vb` (kod w projekcie).
- `find_entrypoints`: plik główny (`main`) i pliki z `entryPoints` w `project.json`, każdy z powodem.
- `find_units`: workflow i ich główne aktywności z zakresami linii w pliku XAML.
- `prepare_code`: XAML jest rozwlekły, więc zwięzły opis aktywności; numery linii oryginału muszą zostać,
  bo notatki odwołują się do linii pliku źródłowego.
Projekt przykładowy dla testu kontraktu: `tests/przyklady/uipath/`. Wiedza o frameworku (np. REFramework)
nie należy do tej klasy, tylko do pliku w `wiedza/frameworki/`.
"""

import decodagents.technologies.base as _base


class UiPath(_base.Technology):
    """Technologia UiPath - do implementacji przez zespół UiPath według kontraktu z `base.py`.

    Po co: miejsce na wiedzę o projektach UiPath; dopóki jest puste, metody wymagane rzucają `NotImplementedError`.
    """
