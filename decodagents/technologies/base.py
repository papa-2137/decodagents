"""Kontrakt technologii: co rdzeń wie o kodzie robota w danej technologii (Python, UiPath, NICE).

Istnieje, bo rdzeń nie zna żadnego języka (W9, reguła 10 w `AGENTS.md`). Cała wiedza
o składni, plikach i punktach wejścia jednej technologii mieszka w jej module; nowa
technologia to nowa klasa według tego kontraktu, jedna linia w słowniku w `__init__.py`,
plik wiedzy i projekt przykładowy dla testu kontraktu - bez zmian w grafie, agentach,
formatach i agregatach.
Warstwa: rdzeń (kontrakt), używany przez skaner.

Kontrakt (ścieżki plików projektu: względne od `root`, zawsze z `/`; `root` - ścieżka bezwzględna):

| Metoda | Wymagana | Zwraca |
|---|---|---|
| `name` | tak | nazwa technologii = klucz w słowniku = nazwa pliku wiedzy (np. `python`) |
| `detect(root, files)` | tak | czy projekt jest w tej technologii |
| `is_source(path)` | tak | czy plik jest kodem źródłowym |
| `find_entrypoints(root, files)` | tak | punkty wejścia (`EntryPoint`) |
| `units(root, path)` | nie | jednostki (klasy, funkcje, metody, workflow) z zakresami linii |
| `references(root, path)` | nie | pliki projektu i pakiety, do których plik się odwołuje |
| `find_hooks(root, files, points)` | nie | miejsca w kodzie robota implementujące punkty rozszerzenia frameworka (`Hook`), z plikami projektu, których używa sama metoda punktu (`Hook.uses`; może być puste) |
| `prepare_code(root, path, text)` | nie | kod w postaci dla modelu; domyślnie numerowane linie |

Metoda wymagana bez implementacji rzuca `NotImplementedError`. Metoda opcjonalna bez
implementacji odpowiada „brak danych” (pusta lista albo puste odwołania) - rdzeń działa
wtedy dalej, tylko z mniejszą wiedzą. Każda metoda to do ok. 40 linii prostego kodu;
jeśli się nie da, ta wiedza należy do agenta, nie do technologii. Obce pliki czytamy
wyłącznie przez `files.read_text_safe`.
"""

import decodagents.files as _files
import decodagents.model as _model


class Technology:
    """Technologia analizowanego projektu - klasa bazowa z kontraktem (opis w docstringu modułu).

    Po co: skaner woła te same metody dla każdej technologii i nie wie, jak są zaimplementowane.

    Uwaga: klasa pochodna nadpisuje `name` i metody wymagane; metody opcjonalne nadpisuje,
    gdy umie dać więcej niż „brak danych”.
    """

    name = ""

    # --- Metody wymagane ---

    def detect(
        self,
        root: str,
        files: list[str],
    ) -> bool:
        """Mówi, czy projekt w `root` (lista plików `files`) jest w tej technologii."""
        raise NotImplementedError(f"Technologia {self.name}: brak detect")

    def is_source(
        self,
        path: str,
    ) -> bool:
        """Mówi, czy plik o ścieżce `path` jest kodem źródłowym tej technologii."""
        raise NotImplementedError(f"Technologia {self.name}: brak is_source")

    def find_entrypoints(
        self,
        root: str,
        files: list[str],
    ) -> list[_model.EntryPoint]:
        """Zwraca punkty wejścia robota: plik, linia i powód."""
        raise NotImplementedError(f"Technologia {self.name}: brak find_entrypoints")

    # --- Metody opcjonalne ---

    def units(
        self,
        root: str,
        path: str,
    ) -> list[_model.Unit]:
        """Zwraca jednostki pliku z zakresami linii; domyślnie brak danych."""
        no_units = []
        return no_units

    def references(
        self,
        root: str,
        path: str,
    ) -> _model.References:
        """Zwraca pliki projektu i pakiety, do których plik się odwołuje; domyślnie brak danych."""
        no_references = _model.References()
        return no_references

    def find_hooks(
        self,
        root: str,
        files: list[str],
        points: list[_model.ExtensionPoint],
    ) -> list[_model.Hook]:
        """Zwraca miejsca w kodzie robota, które implementują punkty rozszerzenia frameworka; domyślnie brak danych."""
        no_hooks = []
        return no_hooks

    def prepare_code(
        self,
        root: str,
        path: str,
        text: str,
    ) -> str:
        """Zwraca kod pliku w postaci dla modelu; domyślnie tekst z numerami linii."""
        prepared = _files.number_lines(text)
        return prepared
