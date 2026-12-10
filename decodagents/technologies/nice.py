"""Technologia NICE: miejsce na wiedzę o projektach NICE (do zaimplementowania przez zespół NICE).

Istnieje, żeby autor technologii NICE miał w jednym pliku opis zadania, kolejne kroki i gotowy szkielet klasy do
skopiowania. Dopóki klasa `Nice` poniżej jest pusta, program działa normalnie dla innych technologii, a wpisanie
`nice` w `config.yaml` kończy się czytelnym błędem „brak metody detect”.
Warstwa: technologia (kontrakt z `technologies/base.py`), wybierana przez `TechnologyLoader`.

Co ta klasa ma robić. Program decodagents czyta kod robota i pisze o nim notatki dla przyszłego modelu. Sam rdzeń
programu nie zna żadnego narzędzia RPA: o tym, które pliki robota są kodem, od czego robot startuje i gdzie w pliku
zaczynają się i kończą jego części, dowiaduje się wyłącznie od klasy technologii. Klasa nie woła modelu, niczego nie
zapisuje i nie zmienia plików robota - tylko odpowiada na pięć pytań rdzenia (metody z tabeli w `base.py`).

Zanim zaczniesz pisać kod, odpowiedz sobie na pytania o projekt NICE (odpowiedzi wpisz też do `wiedza/technologie/nice.md`):
- po jakim pliku albo układzie katalogów poznać, że katalog jest projektem NICE (odpowiedź to `detect`);
- które pliki zawierają logikę robota (procesy, skrypty), a które są ustawieniami, danymi albo zasobami (`is_source`);
- od którego pliku albo procesu robot startuje i skąd to wiadomo (`find_entrypoints`);
- czy w plikach kodu są rozpoznawalne części (procesy, podprocesy, funkcje) z początkiem i końcem (`find_units`);
- czy pliki są czytelne dla człowieka, czy to rozwlekły format (np. XML), który warto skrócić dla modelu (`prepare_code`).

Krok po kroku (autor technologii NICE):

1. Przeczytaj `decodagents/technologies/README.md` (przepis z działającym przykładem) i docstringi metod klasy
   `Technology` w `decodagents/technologies/base.py` - każdy z nich mówi, co metoda dostaje, co ma zwrócić i jak
   zachować się przy złym pliku. Gotowe porównanie: `decodagents/technologies/python.py` (pełna implementacja)
   i `decodagents/technologies/uipath.py` (szkielet z opisem dla formatu XML).
2. Przygotuj mały projekt NICE do testów w `tests/przyklady/nice/`. Test `test_technology_contract_on_example_project`
   w `tests/unit/test_technology_contract.py` ma już `nice` na liście i zacznie go sprawdzać sam, gdy katalog powstanie.
3. Skopiuj szkielet metod z opisu klasy `Nice` (niżej) do ciała tej klasy, pod jej opisem, i usuń szkielet z opisu.
4. Zaimplementuj po kolei metody wymagane: `detect`, `is_source`, `find_entrypoints`. Po każdej uruchom
   `python -m pytest tests/unit`. Same metody wymagane wystarczą, żeby program działał na robotach NICE.
5. Zaimplementuj metody opcjonalne, jeśli dają więcej niż zachowanie domyślne: `find_units` (bez niej długi plik jest
   dzielony po liczbie linii, a kontrola linii w notatkach sprawdza tylko, czy numer mieści się w pliku) i
   `prepare_code` (bez niej model dostaje cały plik z numerami linii).
6. W `config.yaml` wpisz `nice` na listę `technologies` **przed** `python` (Python rozpoznaje każdy projekt, który ma
   choć jeden plik `.py`, więc musi być ostatni), np. `technologies: [nice, python]`.
7. Dodaj wiedzę: `wiedza/technologie/nice.md` (odpowiedzi na pytania z początku tego opisu i wszystko, co pomaga czytać
   projekt NICE) i, jeśli roboty używają wspólnego frameworka, plik w `wiedza/frameworki/`. W `wiedza/index.md`
   dopisz nowe pliki z jednym zdaniem, czego dotyczą.
8. Uruchom `python main.py <katalog robota NICE>` i sprawdź: w podsumowaniu `technologia: nice`, w
   `decodagents_notes/index.md` sekcja `Punkty wejścia` wskazuje plik startowy, a notatki leżą w `notatki/pliki/`.

Rzeczy, które łatwo przeoczyć: ścieżki plików są względne od katalogu robota i zawsze z `/` (także na Windows); numery
linii liczysz od 1 w oryginalnym pliku; plik, którego nie da się odczytać albo sparsować, daje pusty wynik, a nie wyjątek;
sekretów nie maskujesz sam (rdzeń robi to przed `prepare_code`); wiedza o frameworkach i systemach należy do `wiedza/`.
"""

import decodagents.technologies.base as _base


class Nice(_base.Technology):
    '''Technologia NICE - do implementacji przez zespół NICE według kontraktu z `base.py`.

    Po co: daje skanerowi i agentom pewne fakty o projekcie NICE (które pliki są kodem, od czego robot startuje,
    gdzie w pliku są jego części) bez wywołania modelu.

    Uwaga: klasa jest celowo pusta. Metody wymagane dziedziczone z `Technology` zgłaszają `NotImplementedError` z nazwą
    metody, więc włączenie `nice` w configu przed implementacją kończy program czytelnym komunikatem. Szkielet poniżej
    skopiuj do ciała klasy (krok 3 w opisie modułu). Miejsca oznaczone `<...>` uzupełnij odpowiedziami na pytania
    z opisu modułu.

    Szkielet do skopiowania:

        def detect(
            self,
        ) -> bool:
            """Mówi, czy robot jest projektem NICE: w `files_lst` jest <plik albo układ katalogów charakterystyczny dla NICE>.

            Jak zaimplementować: sprawdź samą listę `self.files_lst` (bez czytania plików), np.
            `any(path.lower().endswith("<rozszerzenie>") for path in self.files_lst)`. Metoda jest wołana dla każdej
            technologii z configu, więc ma być szybka i nie może rzucać wyjątków.
            """
            raise NotImplementedError("Nice: detect")

        def is_source(
            self,
            relative_path: str,
        ) -> bool:
            """Mówi, czy plik jest kodem NICE: <rozszerzenia plików procesów i skryptów>.

            Jak zaimplementować: porównaj rozszerzenie bez względu na wielkość liter, np.
            `relative_path.lower().endswith(("<rozszerzenie 1>", "<rozszerzenie 2>"))`. Pliki, dla których zwrócisz
            `False`, dostaną rolę z `scan.roles` w configu (konfiguracja, uruchamianie, dokumentacja itd.).
            """
            raise NotImplementedError("Nice: is_source")

        def find_entrypoints(
            self,
        ) -> list[_base.EntryPoint]:
            """Zwraca punkty wejścia robota: <plik albo proces, od którego robot startuje>, każdy z powodem.

            Jak zaimplementować: jeśli punkt wejścia wynika z pliku projektu, przeczytaj go przez `self.read_file(...)`
            w `try/except (OSError, ValueError)` i przy błędzie zwróć `[]`. Dla każdego pliku startowego utwórz
            `_base.EntryPoint(ścieżka_względna, "krótki powód dla człowieka")`. Zwracaj tylko ścieżki z `self.files_lst`.
            """
            raise NotImplementedError("Nice: find_entrypoints")

        def find_units(
            self,
            relative_path: str,
        ) -> list[_base.Unit]:
            """Zwraca części pliku (<procesy, podprocesy, funkcje>) z zakresami linii.

            Jak zaimplementować: przeczytaj plik przez `self.read_file(relative_path)` w `try/except (OSError, ValueError)`,
            przejdź po liniach, rozpoznaj początek i koniec każdej części i zwróć `_base.Unit(nazwa, linia_startu,
            linia_końca)` (linie od 1, koniec włącznie). Przy błędzie zwróć `[]`. Gdy pliki nie mają takich części,
            usuń tę metodę z klasy - zachowanie domyślne to „brak jednostek”.
            """
            return super().find_units(relative_path)

        def prepare_code(
            self,
            relative_path: str,
            code_text: str,
        ) -> str:
            """Zwraca kod pliku dla modelu, z numerami linii oryginału.

            Jak zaimplementować: gdy format jest czytelny, usuń tę metodę z klasy (domyślnie model dostaje cały plik
            z numerami linii). Gdy jest rozwlekły, zostaw tylko istotne linie i przed każdą wpisz jej numer z oryginału
            w formie `"12 | <treść>"`; dla pozostałych plików zwróć `super().prepare_code(relative_path, code_text)`.
            """
            return super().prepare_code(relative_path, code_text)
    '''
