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
(i `tools`), pliki robota czyta przez `read_file`, zły plik daje pusty wynik, a nie wyjątek, każda metoda jest
krótka i prosta. Metoda wymagana bez implementacji rzuca `NotImplementedError`; metoda opcjonalna bez
implementacji oznacza „brak danych” - program działa dalej, tylko z mniejszą wiedzą o kodzie.
"""

import importlib
import inspect
import types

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
        """
        raise NotImplementedError(f"{type(self).__name__}: brak metody detect (wymagana przez kontrakt technologii)")

    def is_source(
        self,
        relative_path: str,
    ) -> bool:
        """Mówi, czy plik o podanej ścieżce względnej jest kodem źródłowym tej technologii.

        Po co: kod źródłowy dostaje notatkę z funkcjami i czynnościami, a pozostałe pliki (konfiguracja, skrypty
        uruchamiające) inne role.
        """
        raise NotImplementedError(f"{type(self).__name__}: brak metody is_source (wymagana przez kontrakt technologii)")

    def find_entrypoints(
        self,
    ) -> list[EntryPoint]:
        """Zwraca punkty wejścia robota: plik i powód, dla którego jest punktem wejścia.

        Po co: mapa projektu i planista wiedzą, od jakiego pliku zacząć czytanie robota.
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
    z jedną klasą dziedziczącą po `Technology`, więc nową technologię włącza się plikiem i wpisem w configu.

    Uwaga: wszystkie technologie z listy są ładowane od razu (literówka w nazwie na końcu listy też zatrzymuje
    program), ale `detect()` jest wołane po kolei tylko do pierwszej technologii, która odpowie tak.
    Technologia włączona w configu, ale bez metody `detect` (pusta klasa), kończy się błędem, a nie jest pomijana.
    Metoda `create(technology_name)` jest publiczna, bo ten sam import modułu i wybór klasy służą też klasom,
    które po skanie potrzebują własnego obiektu technologii (np. `FileNote`): nazwa technologii z mapy projektu
    wystarcza, a obiektów z zachowaniem nie trzeba przekazywać w stanie grafu.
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

        # Obiekty technologii dla tego robota (nazwa z configu -> obiekt), w kolejności z configu
        self.technologies_dic = {}

        # Technologia, która rozpoznała projekt, i jej nazwa z configu (np. `python`)
        self.technology = None
        self.technology_name = ""

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> Technology:
        """Ładuje technologie z configu i zwraca obiekt pierwszej, której `detect()` zwraca `True`.

        Błąd (nieznana technologia, zły plik technologii, żadna technologia nie rozpoznała projektu)
        kończy się `TechnologyError` z opisem.
        """
        self._create_technologies()
        self._select_technology()

        detected_technology = self.technology
        return detected_technology

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _create_technologies(
        self,
    ) -> None:
        """Dla każdej nazwy z configu importuje moduł technologii, znajduje w nim klasę i tworzy jej obiekt dla robota.

        Wypełnia: `technologies_dic`. Czyta: `config`, `project_root`, `files_lst`.
        """
        # Nazwy technologii włączonych w configu, w kolejności z pliku.
        technology_names_lst = self.config.technologies_lst

        # Dla każdej nazwy obiekt technologii dla tego robota.
        for technology_name in technology_names_lst:
            self.technologies_dic[technology_name] = self.create(technology_name)

    # --- Tworzenie technologii (wołają je też inne klasy) ---

    def create(
        self,
        technology_name: str,
    ) -> Technology:
        """Importuje moduł technologii `technology_name`, znajduje w nim klasę i zwraca jej nowy obiekt dla robota (`project_root`, `files_lst`).

        Po co: jedno miejsce zna sposób tworzenia technologii z nazwy w configu (import, wybór klasy, konstruktor),
        więc `FileNote` i inne klasy tworzą swój obiekt technologii tak samo jak loader.

        Uwaga: nieznana nazwa, zły plik technologii albo nazwa, która nie jest nazwą modułu, kończą się `TechnologyError`.
        Konstruktor technologii niczego nie czyta z dysku, więc tworzenie obiektu jest tanie. Czyta: `project_root`, `files_lst`.
        """
        # Moduł z pliku technologii, jego klasa technologii i obiekt dla tego robota.
        technology_module = self._import_module(technology_name)
        technology_class = self._find_class(technology_module, technology_name)
        created_technology = technology_class(self.project_root, self.files_lst)

        return created_technology

    def _import_module(
        self,
        technology_name: str,
    ) -> types.ModuleType:
        """Importuje moduł `decodagents.technologies.<technology_name>`; gdy się nie da, zgłasza `TechnologyError`."""
        # Nazwa musi być zwykłą nazwą modułu: kropka albo ukośnik pozwoliłyby sięgnąć poza pakiet technologii.
        if not technology_name.isidentifier():
            raise TechnologyError(
                f"Nazwa technologii '{technology_name}' w config.yaml (klucz technologies) "
                f"nie jest nazwą pliku technologies/<nazwa>.py."
            )

        # Import modułu; brak pliku (albo brak biblioteki, której plik technologii potrzebuje) zamieniamy na czytelny komunikat.
        module_path = f"decodagents.technologies.{technology_name}"
        try:
            technology_module = importlib.import_module(module_path)
        except ImportError as import_error:
            raise TechnologyError(
                f"Nie można wczytać technologii '{technology_name}' (config.yaml, klucz technologies). "
                f"Sprawdź, czy istnieje plik decodagents/technologies/{technology_name}.py ({import_error})"
            ) from import_error

        return technology_module

    def _find_class(
        self,
        technology_module: types.ModuleType,
        technology_name: str,
    ) -> type[Technology]:
        """Zwraca jedyną klasę dziedziczącą po `Technology`, którą zdefiniowano w module; inaczej zgłasza `TechnologyError`.

        Klasy zaimportowane z innych modułów, w tym sama klasa bazowa `Technology`, nie liczą się.
        """
        # Klasy zdefiniowane w tym module, które dziedziczą po klasie bazowej technologii.
        module_members_lst = list(vars(technology_module).values())
        technology_classes_lst = [
            module_member
            for module_member in module_members_lst
            if inspect.isclass(module_member)
            and module_member.__module__ == technology_module.__name__
            and issubclass(module_member, Technology)
        ]

        # Plik technologii ma mieć dokładnie jedną klasę technologii.
        if len(technology_classes_lst) != 1:
            class_names_lst = [technology_class.__name__ for technology_class in technology_classes_lst]
            class_names_text = ", ".join(class_names_lst) or "brak"
            raise TechnologyError(
                f"Plik technologies/{technology_name}.py ma mieć dokładnie jedną klasę dziedziczącą po Technology, "
                f"a ma: {class_names_text}."
            )

        found_class = technology_classes_lst[0]
        return found_class

    def _select_technology(
        self,
    ) -> None:
        """Pyta po kolei każdą technologię, czy rozpoznaje projekt, i zapamiętuje pierwszą, która odpowie tak.

        Wypełnia: `technology`, `technology_name`. Czyta: `technologies_dic`, `project_root`.
        """
        # Pytanie po kolei każdej technologii; pierwsza, która rozpozna projekt, kończy poszukiwanie.
        for technology_name, candidate_technology in self.technologies_dic.items():
            # Technologia bez metody detect jest włączona w configu, więc zgłaszamy to wprost zamiast ją pomijać.
            try:
                is_detected = candidate_technology.detect()
            except NotImplementedError as not_implemented_error:
                raise TechnologyError(
                    f"Technologia '{technology_name}' jest włączona w config.yaml, ale nie jest jeszcze zaimplementowana: "
                    f"{not_implemented_error}"
                ) from not_implemented_error

            # Pierwsza technologia, która rozpoznała projekt, obsługuje go.
            if is_detected:
                self.technology = candidate_technology
                self.technology_name = technology_name
                break

        # Brak rozpoznania przez jakąkolwiek technologię to błąd z listą sprawdzonych technologii.
        if self.technology is None:
            checked_names_text = ", ".join(self.technologies_dic)
            raise TechnologyError(
                f"Żadna technologia z config.yaml nie rozpoznała projektu (sprawdzone: {checked_names_text}). "
                f"Katalog robota: {self.project_root}"
            )
