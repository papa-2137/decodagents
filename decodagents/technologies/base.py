"""Kontrakt technologii: co rdzeń wie o kodzie robota w danej technologii (Python, UiPath, NICE) i jak program ją ładuje.

Istnieje, bo rdzeń nie zna żadnego języka. Cała wiedza o składni, plikach i punktach wejścia jednej technologii
mieszka w jej module `technologies/<nazwa>.py`. Nowa technologia to jedna klasa dziedzicząca po `Technology`,
jej nazwa na liście `technologies` w `config.yaml`, plik wiedzy w `wiedza/technologie/` i (zalecany) projekt
przykładowy w `tests/przyklady/<nazwa>/` dla testu kontraktu - bez zmian w grafie, agentach i formatach.
Warstwa: rdzeń (kontrakt i ładowanie); obiekty technologii są używane przez skaner i agentów.

Kontrakt (ścieżki plików robota są względne od katalogu robota i zawsze zapisane z `/`):

| Metoda | Wymagana | Zwraca |
|---|---|---|
| `detect()` | tak | czy projekt jest w tej technologii |
| `is_source(relative_path)` | tak | czy plik jest kodem źródłowym tej technologii |
| `find_entrypoints()` | tak | punkty wejścia robota (`EntryPoint`) |
| `find_units(relative_path)` | nie | jednostki pliku (`Unit`) z zakresami linii; domyślnie brak |
| `prepare_code(relative_path, code_text)` | nie | kod w postaci dla modelu; domyślnie numerowane linie |
| `read_file(relative_path)` | pomocnik | tekst pliku robota przez `tools.read_text_safe` |

Wymagania wobec autora technologii: bez modelu i bez zapisu plików, z rdzenia importuje tylko ten moduł
(`decodagents.technologies.base`), pliki robota czyta przez `read_file`, zły plik daje pusty wynik, a nie wyjątek,
każda metoda jest krótka i prosta. Metoda wymagana bez implementacji rzuca `NotImplementedError`; metoda opcjonalna
bez implementacji oznacza „brak danych” - program działa dalej, tylko z mniejszą wiedzą o kodzie.

Jak rdzeń używa technologii (żeby autor wiedział, kiedy która metoda jest wołana):
1. `TechnologyLoader.run()` czyta listę `technologies` z `config.yaml`, importuje po kolei pliki
   `technologies/<nazwa>.py` i dla każdej technologii woła `detect()`. Pierwsza, która zwróci `True`, obsługuje robota.
2. Skaner (`scanner.py`) woła `is_source()` dla każdego pliku robota (kod dostaje rolę `kod`, inne pliki role
   z `scan.roles` w configu), `find_units()` dla każdego pliku z rolą `kod` i raz `find_entrypoints()`.
   Z punktów wejścia powstaje kolejność czytania notatek i sekcja `Punkty wejścia` w `index.md`.
3. Agenci, którzy pokazują modelowi kod (`FileNote`, `Examiner`), czytają plik przez `read_file()`, maskują sekrety
   i wołają `prepare_code()`. Jednostki z `find_units()` wyznaczają granice kawałków długich plików i służą kontroli,
   czy notatka podaje funkcje i numery linii zgodne z kodem.

Gdzie zacząć pisanie nowej technologii: `technologies/README.md` (przepis krok po kroku z działającym przykładem),
potem szkielety z opisem w `technologies/uipath.py` i `technologies/nice.py`, a jako wzór pełnej implementacji
`technologies/python.py`.
"""

import importlib
import inspect

from dataclasses import dataclass

import decodagents.config as _config
import decodagents.tools as _tools


# --- Błąd ---

class TechnologyError(Exception):
    """Błąd ładowania technologii (nieznana nazwa, zły plik technologii, brak rozpoznania projektu), z komunikatem dla zespołu.

    Po co: zła lista `technologies` w `config.yaml` albo projekt w nieobsługiwanej technologii to błąd
    ustawień lub wejścia, a nie modelu - program zatrzymuje się czytelnym komunikatem przed pierwszym wywołaniem modelu.
    """


# --- Klasy wymiany ---

@dataclass
class EntryPoint:
    """Punkt wejścia robota: plik, od którego robot się uruchamia, i powód, dla którego go tak uznano.

    Po co: mapa projektu pokazuje, od czego zacząć czytanie robota (np. plik z blokiem `__main__` albo plik
    wywoływany ze skryptu uruchamiającego).

    Uwaga: `reason` to krótki opis dla człowieka i planisty (np. „blok `__main__` w linii 31”);
    kod niczego z niego nie wyciąga.
    """

    relative_path: str
    reason: str


@dataclass
class Unit:
    """Jednostka kodu: klasa, funkcja, metoda (`Klasa.metoda`) albo workflow, z zakresem linii.

    Po co: podział długich plików na kawałki po granicach jednostek i kontrola, czy notatka podaje
    funkcje i linie zgodne z kodem.

    Uwaga: linie są numerowane od 1, a `end_line` to ostatnia linia jednostki (włącznie).
    """

    unit_name: str
    start_line: int
    end_line: int


# --- Technology ---

class Technology:
    """Technologia analizowanego robota: klasa bazowa z kontraktem (opis w docstringu modułu).

    Po co: skaner i agenci wołają te same metody dla każdej technologii i nie wiedzą, jak są zaimplementowane.

    Uwaga: klasa pochodna nadpisuje metody wymagane (`detect`, `is_source`, `find_entrypoints`) i, gdy umie dać
    więcej niż „brak danych”, metody opcjonalne (`find_units`, `prepare_code`). To klasa kontraktu, więc ma kilka
    metod publicznych i nie ma `run()`. Konstruktor niczego nie czyta z dysku; obiekt nie zapisuje plików
    ani nie woła modelu.
    """

    def __init__(
        self,
        project_root: str,
        files_lst: list[str],
    ) -> None:
        # Katalog analizowanego robota (ścieżka bezwzględna)
        self.project_root = project_root

        # Pliki robota: ścieżki względne od katalogu robota, zawsze z ukośnikami `/`
        self.files_lst = files_lst

    # --- Metody wymagane ---

    def detect(
        self,
    ) -> bool:
        """Mówi, czy projekt w `project_root` (pliki z `files_lst`) jest zapisany w tej technologii.

        Po co: program wybiera technologię robota, pytając po kolei każdą włączoną w configu.

        Jak zaimplementować: sprawdź samą listę `self.files_lst` (bez czytania plików, jeśli się da), np. czy jest plik
        charakterystyczny dla technologii (`project.json` w UiPath) albo plik o jej rozszerzeniu. Metoda ma być szybka
        i nie rzucać wyjątków. Pamiętaj, że technologie są pytane w kolejności z configu: szeroko rozpoznająca
        technologia (Python - każdy plik `.py`) musi stać na liście po węższych.
        """
        raise NotImplementedError(f"{type(self).__name__}: brak metody detect (wymagana przez kontrakt technologii)")

    def is_source(
        self,
        relative_path: str,
    ) -> bool:
        """Mówi, czy plik o podanej ścieżce względnej jest kodem źródłowym tej technologii.

        Po co: kod źródłowy dostaje notatkę z funkcjami i czynnościami, a pozostałe pliki (konfiguracja, skrypty
        uruchamiające) inne role.

        Jak zaimplementować: porównaj rozszerzenie pliku bez względu na wielkość liter, np.
        `relative_path.lower().endswith(".xaml")`. Ścieżka jest względna od katalogu robota i zapisana z `/`.
        Pliku nie czytaj - metoda jest wołana dla każdego pliku robota.
        """
        raise NotImplementedError(f"{type(self).__name__}: brak metody is_source (wymagana przez kontrakt technologii)")

    def find_entrypoints(
        self,
    ) -> list[EntryPoint]:
        """Zwraca punkty wejścia robota: plik i powód, dla którego jest punktem wejścia.

        Po co: mapa projektu i planista wiedzą, od jakiego pliku zacząć czytanie robota.

        Jak zaimplementować: znajdź pliki, od których robot startuje (np. plik `main` z `project.json` w UiPath,
        plik z blokiem `__main__` w Pythonie) i dla każdego zwróć `EntryPoint(ścieżka_względna, powód)`, gdzie powód to
        krótki opis dla człowieka, np. „plik main w project.json”. Pliki projektu czytaj przez `read_file` w
        `try/except (OSError, ValueError)`; nieczytelny plik pomiń. Zwracaj tylko ścieżki z `files_lst`. Ten sam plik
        może wystąpić kilka razy, jeśli ma kilka powodów. Gdy nic nie znalazłeś, zwróć pustą listę - program działa
        dalej, a kolejność czytania idzie wtedy według ścieżek.
        """
        raise NotImplementedError(f"{type(self).__name__}: brak metody find_entrypoints (wymagana przez kontrakt technologii)")

    # --- Metody opcjonalne ---

    def find_units(
        self,
        relative_path: str,
    ) -> list[Unit]:
        """Zwraca jednostki pliku (klasy, funkcje, metody) z zakresami linii; domyślnie brak danych.

        Po co: z jednostek powstają granice kawałków długiego pliku i kontrola linii w notatkach.

        Uwaga: bez tej metody długie pliki są dzielone po liczbie linii, a kontrola linii sprawdza tylko,
        czy numer mieści się w pliku.

        Jak zaimplementować (w klasie technologii, gdy pliki mają rozpoznawalne części): przeczytaj plik przez
        `read_file(relative_path)` w `try/except (OSError, ValueError)`, rozpoznaj początek i koniec każdej części
        i zwróć `Unit(nazwa, linia_startu, linia_końca)`. Linie liczysz od 1 w oryginalnym pliku, koniec włącznie.
        Metody klas nazywaj `Klasa.metoda` - tak model zapisuje je w sekcji „Funkcje” notatki. Przy błędzie składni
        albo odczytu zwróć pustą listę.
        """
        no_units_lst = []
        return no_units_lst

    def prepare_code(
        self,
        relative_path: str,
        code_text: str,
    ) -> str:
        """Zwraca kod pliku w postaci dla modelu; domyślnie tekst z numerami linii przed każdą linią.

        Po co: technologia z rozwlekłym zapisem (np. XAML) może dać modelowi zwięzłą postać kodu,
        pod warunkiem że numery linii oryginału zostają zachowane.

        Jak zaimplementować (w klasie technologii, tylko gdy format jest rozwlekły): `code_text` jest już odczytany
        i ma zamaskowane sekrety. Zostaw istotne linie i przed każdą wpisz jej numer z oryginału w formie
        `"12 | treść"` (jak `tools.number_lines`); nie przeliczaj numerów po skróceniu, bo notatki cytują linie
        oryginalnego pliku. Dla plików, których nie skracasz, zwróć `super().prepare_code(relative_path, code_text)`.
        """
        # Numerowanie linii oryginalnego tekstu.
        numbered_code = _tools.number_lines(code_text)

        return numbered_code

    # --- Pomocnik ---

    def read_file(
        self,
        relative_path: str,
    ) -> str:
        """Zwraca tekst pliku robota o podanej ścieżce względnej (rozpoznanie kodowania, końce linii `\\n`).

        Po co: jedyny dozwolony sposób czytania plików robota przez technologię - tak jak w całym programie,
        przez `tools.read_text_safe`.

        Uwaga: ścieżka wychodząca poza katalog robota kończy się `ValueError`, a brak pliku albo brak prawa
        do odczytu - `OSError`. Metoda, która ma w takim przypadku dać pusty wynik, łapie te wyjątki sama.
        Czyta: `project_root`.
        """
        # Pełna ścieżka pliku wewnątrz katalogu robota i odczyt jego tekstu.
        file_path = _tools.safe_join(self.project_root, relative_path)
        file_text = _tools.read_text_safe(file_path)

        return file_text


# --- TechnologyLoader ---

class TechnologyLoader:
    """Ładowanie technologii robota z listy `technologies` w configu: import modułów, wybór pierwszej, która rozpozna projekt.

    Po co: rdzeń nie zna żadnej technologii z nazwy - nazwa z `config.yaml` to plik `technologies/<nazwa>.py`
    z klasą dziedziczącą po `Technology`, więc nową technologię włącza się plikiem i wpisem w configu.

    Uwaga: technologie są tworzone leniwie, po kolei, do pierwszej, której `detect()` zwróci `True` - dalsze
    pozycje listy nie są nawet importowane. Technologia bez metody `detect` (pusta klasa, np. UiPath) zgłasza
    `NotImplementedError`, którego loader nie opakowuje: komunikat dociera do użytkownika jako jedna linia
    błędu startu (`run.py`). Plik technologii ma jedną klasę dziedziczącą po `Technology`; gdy są dwie, bierze
    się pierwszą. Metoda `create(technology_name)` jest publiczna, bo ten sam import modułu i wybór klasy
    służą też klasom, które po skanie potrzebują własnego obiektu technologii (np. `FileNote`): nazwa
    technologii z mapy projektu wystarcza, a obiektów z zachowaniem nie trzeba przekazywać w stanie grafu.
    """

    def __init__(
        self,
        config: _config.Config,
        project_root: str,
        files_lst: list[str],
    ) -> None:
        # Ustawienia programu (lista nazw technologii z configu) i dane robota
        self.config = config
        self.project_root = project_root
        self.files_lst = files_lst

        # Nazwa z configu (np. `python`) technologii, która rozpoznała projekt
        self.technology_name = ""

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> Technology:
        """Tworzy po kolei technologie z configu i zwraca pierwszą, której `detect()` zwraca `True`.

        Błąd (nieznana technologia, zły plik technologii, żadna technologia nie rozpoznała projektu)
        kończy się `TechnologyError` z opisem; technologia bez `detect()` zgłasza `NotImplementedError`.
        Wypełnia: `technology_name`. Czyta: `config`.
        """
        # Nazwy technologii włączonych w configu, w kolejności z pliku.
        technology_names_lst = self.config.technologies_lst

        # Pytanie po kolei każdej technologii; pierwsza, która rozpozna projekt, kończy poszukiwanie.
        for technology_name in technology_names_lst:
            candidate_technology = self.create(technology_name)

            # Pierwsza technologia, która rozpoznała projekt, obsługuje go.
            if candidate_technology.detect():
                self.technology_name = technology_name
                return candidate_technology

        # Żadna technologia nie rozpoznała projektu: błąd z listą sprawdzonych technologii.
        checked_names_text = ", ".join(technology_names_lst)
        raise TechnologyError(f"Żadna technologia z config.yaml nie rozpoznała projektu (sprawdzone: {checked_names_text}). Katalog robota: {self.project_root}")

    # ------------------------------------------------------------------
    # Koniec punktu wejścia
    # ------------------------------------------------------------------

    # --- Tworzenie technologii (wołają je też inne klasy) ---

    def create(
        self,
        technology_name: str,
    ) -> Technology:
        """Importuje moduł technologii `technology_name`, znajduje w nim klasę i zwraca jej nowy obiekt dla robota (`project_root`, `files_lst`).

        Po co: jedno miejsce zna sposób tworzenia technologii z nazwy w configu (import, wybór klasy, konstruktor),
        więc `FileNote` i inne klasy tworzą swój obiekt technologii tak samo jak loader.

        Uwaga: nieznana nazwa (brak pliku technologii) albo plik bez klasy technologii kończą się `TechnologyError`.
        Konstruktor technologii niczego nie czyta z dysku, więc tworzenie obiektu jest tanie. Czyta: `project_root`, `files_lst`.
        """
        # Import modułu; brak pliku (albo brak biblioteki, której plik technologii potrzebuje) zamieniamy na czytelny komunikat.
        module_path = f"decodagents.technologies.{technology_name}"
        try:
            technology_module = importlib.import_module(module_path)
        except ImportError as import_error:
            raise TechnologyError(
                f"Nie można wczytać technologii '{technology_name}' (config.yaml, klucz technologies). "
                f"Sprawdź, czy istnieje plik decodagents/technologies/{technology_name}.py ({import_error})"
            ) from import_error

        # Pierwsza klasa zdefiniowana w tym module, która dziedziczy po klasie bazowej technologii (zaimportowane klasy nie liczą się).
        technology_class = None
        for module_member in vars(technology_module).values():
            # Klasa zdefiniowana w tym module i dziedzicząca po Technology kończy poszukiwanie.
            if inspect.isclass(module_member) and module_member.__module__ == module_path and issubclass(module_member, Technology):
                technology_class = module_member
                break

        # Plik technologii bez klasy technologii to błąd w pliku.
        if technology_class is None:
            raise TechnologyError(f"Plik technologies/{technology_name}.py nie ma klasy dziedziczącej po Technology.")

        created_technology = technology_class(self.project_root, self.files_lst)
        return created_technology

    def read_code(
        self,
        technology_name: str,
        relative_path: str,
    ) -> str:
        """Czyta plik `relative_path` przez technologię `technology_name`, maskuje sekrety z configu i zwraca kod dla modelu (numery linii oryginału).

        Po co: agenci, którzy pokazują modelowi kod pliku (`FileNote`, `Examiner`), czytają go tak samo: przez technologię robota,
        z zamaskowanymi sekretami, a dopiero potem w postaci z `Technology.prepare_code`.

        Uwaga: `OSError` i `ValueError` z odczytu pliku (`Technology.read_file`) przechodzą do wołającego. Czyta: `config`.
        """
        # Odczyt pliku przez technologię, maskowanie sekretów, a dopiero potem postać dla modelu
        technology = self.create(technology_name)
        original_text = technology.read_file(relative_path)
        masked_text = _tools.mask_secrets(original_text, self.config.secret_values_lst)
        code_text = technology.prepare_code(relative_path, masked_text)

        return code_text
