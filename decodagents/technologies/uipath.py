"""Technologia UiPath - pusta klasa z opisem, czego potrzebuje kontrakt (implementuje zespół UiPath).

Istnieje, żeby słownik technologii i test kontraktu znały UiPath od początku, a osoba
z zespołu UiPath wiedziała, co dopisać - bez zmian w reszcie programu (W9).
Warstwa: technologia, używana przez skaner.

Czego potrzebuje kontrakt w UiPath (wskazówki dla implementującego):
- `detect`: plik `project.json` w katalogu głównym.
- `is_source`: pliki `.xaml` (workflow) i ewentualnie `.cs`/`.vb` (kod w projekcie).
- `find_entrypoints`: `main` i `entryPoints` z `project.json`.
- `units`: workflow i jego argumenty / aktywności z zakresami linii w pliku XAML.
- `references`: wywołania `Invoke Workflow File` (ścieżki do innych `.xaml`) i pakiety z `project.json`.
- `find_hooks`: w REFramework punktami rozszerzenia są pliki workflow (np. `Process.xaml`,
  `GetTransactionData.xaml`) - nazwy z pliku wiedzy frameworka, dopasowanie po nazwie pliku.
- `prepare_code`: XAML jest rozwlekły - skompresowany opis aktywności z numerami linii oryginału.
Projekt przykładowy dla testu kontraktu: `tests/przyklady/uipath/`.
"""

import decodagents.technologies.base as _base


class UiPathTechnology(_base.Technology):
    """Technologia UiPath - do implementacji przez zespół UiPath według kontraktu z `base.py`.

    Po co: miejsce na wiedzę o projektach UiPath; dopóki jest puste, metody wymagane rzucają
    `NotImplementedError`.
    """

    name = "uipath"
