"""Technologia UiPath: miejsce na wiedzę o projektach UiPath (do zaimplementowania przez zespół UiPath).

Istnieje, żeby autor technologii UiPath miał w jednym pliku wszystko, czego potrzebuje: opis zadania, kolejne kroki
i gotowy szkielet klasy do skopiowania. Dopóki klasa `UiPath` poniżej jest pusta, program działa normalnie dla
innych technologii, a wpisanie `uipath` w `config.yaml` kończy się czytelnym błędem „brak metody detect”.
Warstwa: technologia (kontrakt z `technologies/base.py`), wybierana przez `TechnologyLoader`.

Co ta klasa ma robić. Program decodagents czyta kod robota i pisze o nim notatki dla przyszłego modelu. Sam rdzeń
programu nie zna żadnego narzędzia RPA: o tym, które pliki robota są kodem, od czego robot startuje i gdzie w pliku
zaczynają się i kończą jego części, dowiaduje się wyłącznie od klasy technologii. Klasa nie woła modelu, niczego nie
zapisuje i nie zmienia plików robota - tylko odpowiada na pięć pytań rdzenia (metody z tabeli w `base.py`).

Krok po kroku (autor technologii UiPath):

1. Przeczytaj `decodagents/technologies/README.md` (przepis z działającym przykładem) i docstringi metod klasy
   `Technology` w `decodagents/technologies/base.py` - każdy z nich mówi, co metoda dostaje, co ma zwrócić i jak
   zachować się przy złym pliku.
2. Przygotuj mały projekt UiPath do testów w `tests/przyklady/uipath/` (np. `project.json`, `Main.xaml` i jeden
   workflow wywoływany z `Main.xaml`). Test `test_technology_contract_on_example_project`
   w `tests/unit/test_technology_contract.py` ma już `uipath` na liście i zacznie go sprawdzać sam, gdy katalog powstanie.
3. Skopiuj szkielet metod z opisu klasy `UiPath` (niżej) do ciała tej klasy, pod jej opisem, i usuń szkielet z opisu.
4. Zaimplementuj po kolei metody wymagane: `detect`, `is_source`, `find_entrypoints`. Po każdej uruchom
   `python -m pytest tests/unit`. Same metody wymagane wystarczą, żeby program działał na robotach UiPath.
5. Zaimplementuj metody opcjonalne, jeśli dają więcej niż zachowanie domyślne: `find_units` (workflow i główne
   aktywności z zakresami linii; bez niej długi plik jest dzielony po liczbie linii, a kontrola linii w notatkach
   sprawdza tylko, czy numer mieści się w pliku) i `prepare_code` (zwięzła postać XAML dla modelu; bez niej model
   dostaje cały XAML z numerami linii, co przy dużych workflow zużywa dużo tokenów).
6. W `config.yaml` wpisz `uipath` na listę `technologies` **przed** `python` (Python rozpoznaje każdy projekt, który ma
   choć jeden plik `.py`, więc musi być ostatni): `technologies: [uipath, python]`.
7. Dodaj wiedzę: `wiedza/technologie/uipath.md` (jak czytać projekt UiPath: `project.json`, argumenty workflow,
   `Invoke Workflow File`, selektory, Orchestrator, assety) i, jeśli roboty używają REFramework, uzupełnij
   `wiedza/frameworki/reframework.md` (stany, kolejka, ponowienia, wyjątki biznesowe i systemowe). W `wiedza/index.md`
   dopisz `technologie/uipath.md` z jednym zdaniem, czego dotyczy.
8. Uruchom `python main.py <katalog robota UiPath>` i sprawdź: w podsumowaniu `technologia: uipath`, w
   `decodagents_notes/index.md` sekcja `Punkty wejścia` wskazuje `Main.xaml`, a notatki workflow leżą w `notatki/pliki/`.

Rzeczy, które łatwo przeoczyć: ścieżki plików są względne od katalogu robota i zawsze z `/` (także na Windows); numery
linii liczysz od 1 w oryginalnym pliku; plik, którego nie da się odczytać albo sparsować, daje pusty wynik, a nie wyjątek;
sekretów nie maskujesz sam (rdzeń robi to przed `prepare_code`); wiedza o REFramework należy do `wiedza/`, nie do tej klasy.
"""

import decodagents.technologies.base as _base


class UiPath(_base.Technology):
    '''Technologia UiPath - do implementacji przez zespół UiPath według kontraktu z `base.py`.

    Po co: daje skanerowi i agentom pewne fakty o projekcie UiPath (które pliki są workflow, od czego robot startuje,
    gdzie w pliku XAML są aktywności) bez wywołania modelu.

    Uwaga: klasa jest celowo pusta. Metody wymagane dziedziczone z `Technology` zgłaszają `NotImplementedError` z nazwą
    metody, więc włączenie `uipath` w configu przed implementacją kończy program czytelnym komunikatem. Szkielet poniżej
    skopiuj do ciała klasy (krok 3 w opisie modułu); importów dodatkowych nie potrzeba poza modułami biblioteki
    standardowej, które sam wybierzesz (np. `json` do `project.json`, `xml.etree.ElementTree` do XAML).

    Szkielet do skopiowania:

        def detect(
            self,
        ) -> bool:
            """Mówi, czy robot jest projektem UiPath: w `files_lst` jest plik `project.json` w katalogu głównym robota.

            Jak zaimplementować: zwróć `"project.json" in self.files_lst`. Nie czytaj pliku - sama obecność wystarczy,
            a metoda jest wołana dla każdej technologii z configu, więc ma być szybka.
            """
            raise NotImplementedError("UiPath: detect")

        def is_source(
            self,
            relative_path: str,
        ) -> bool:
            """Mówi, czy plik jest kodem UiPath: workflow `.xaml` (i ewentualnie `.cs` albo `.vb` z kodem projektu).

            Jak zaimplementować: porównaj rozszerzenie bez względu na wielkość liter, np.
            `relative_path.lower().endswith((".xaml", ".cs", ".vb"))`. Pliki, dla których zwrócisz `False`, dostaną
            rolę z `scan.roles` w configu (np. `project.json` - konfiguracja), a nie notatkę z funkcjami i czynnościami.
            """
            raise NotImplementedError("UiPath: is_source")

        def find_entrypoints(
            self,
        ) -> list[_base.EntryPoint]:
            """Zwraca punkty wejścia robota: plik `main` z `project.json` i pliki z listy `entryPoints` w `project.json`.

            Jak zaimplementować: przeczytaj `self.read_file("project.json")` w `try/except (OSError, ValueError)`,
            sparsuj przez `json.loads` (zły JSON - `json.JSONDecodeError` - też daje pustą listę). Dla pliku `main`
            utwórz `_base.EntryPoint("Main.xaml", "plik main w project.json")`; dla każdej pozycji `entryPoints`
            (klucz `filePath`) - punkt z powodem „entryPoints w project.json”. Zwracaj tylko ścieżki, które są
            w `self.files_lst` (ścieżki z `project.json` zamień na `/`).
            """
            raise NotImplementedError("UiPath: find_entrypoints")

        def find_units(
            self,
            relative_path: str,
        ) -> list[_base.Unit]:
            """Zwraca jednostki pliku XAML: workflow i jego główne aktywności (np. `Sequence`, `Flowchart`, `TryCatch`, `InvokeWorkflowFile`) z zakresami linii.

            Jak zaimplementować: przeczytaj plik przez `self.read_file(relative_path)` w `try/except (OSError, ValueError)`.
            Numery linii są potrzebne w oryginalnym pliku, a `xml.etree.ElementTree` ich nie podaje, więc najprościej
            przejść po liniach i rozpoznać otwarcie i zamknięcie elementu (`<Sequence DisplayName="...">` ... `</Sequence>`).
            Nazwa jednostki to `DisplayName` aktywności. Zwróć listę `_base.Unit(nazwa, linia_startu, linia_końca)`,
            linie od 1, koniec włącznie. Przy błędzie zwróć `[]`. Gdy nie chcesz tej metody, usuń ją z klasy -
            zachowanie domyślne to „brak jednostek”.
            """
            return super().find_units(relative_path)

        def prepare_code(
            self,
            relative_path: str,
            code_text: str,
        ) -> str:
            """Zwraca kod pliku dla modelu: zwięzły opis aktywności XAML z numerami linii oryginału.

            Jak zaimplementować: `code_text` to już odczytany i zamaskowany tekst pliku. Dla plików `.xaml` zostaw tylko
            linie z aktywnościami i ich ważnymi atrybutami (`DisplayName`, argumenty, wyrażenia, selektory bez danych
            wrażliwych), a przed każdą zostawioną linią wpisz jej numer z oryginału w formie `"12 | <treść>"` (tak jak
            robi `tools.number_lines`). Dla innych plików zwróć `super().prepare_code(relative_path, code_text)`.
            Notatki cytują linie oryginału, więc numerów nie wolno przeliczać po skróceniu.
            """
            return super().prepare_code(relative_path, code_text)
    '''
