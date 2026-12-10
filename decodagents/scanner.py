"""Skaner projektu robota: lista plików bez śmieci, rola każdego pliku, jednostki kodu i punkty wejścia - bez modelu.

Istnieje, żeby reszta programu dostawała pewną, sprawdzoną mapę projektu, zanim zapłaci za pierwsze wywołanie
modelu: bez środowisk wirtualnych, wyników poprzednich przebiegów i bez treści sekretów (zasady architektury 8 i 9
w `AGENTS.md`: katalog wyników i sekrety). Wzorce nazw są w sekcji `scan` configu, więc zespół zmienia je bez zmian w kodzie.
Warstwa: rdzeń, węzeł `scan` grafu; technologię robota (role kodu, jednostki, punkty wejścia) podaje obiekt
`Technology` wybrany przez `TechnologyLoader`, a sam skaner nie zna żadnego języka.
"""

import os

import decodagents.config as _config
import decodagents.model as _model
import decodagents.technologies.base as _base
import decodagents.tools as _tools


# --- ProjectScanner ---

class ProjectScanner:
    """Buduje mapę projektu robota: pliki z rolami, technologia, jednostki kodu, punkty wejścia, pliki pominięte.

    Po co: jedno miejsce decyduje, co w ogóle jest częścią projektu robota, który plik ma jaką rolę i który
    dostanie notatkę; kolejne węzły grafu opierają się na wyniku i nie sprawdzają tego drugi raz.

    Uwaga: to feature z `run()`. Skaner niczego nie zapisuje i nie woła modelu. Treści plików-sekretów
    (`scan.secret_files`) nigdy nie czyta - nie czyta ich też technologia, bo dostaje listę plików bez sekretów.
    Pliki bez notatki (zależności, dokumentacja, inne) zostają nieodczytane, a rozmiar bierze z systemu plików.
    Brak rozpoznanej technologii kończy się `TechnologyError`; brak implementacji wymaganej metody technologii
    kończy się `NotImplementedError` z nazwą technologii - obsługuje je wołający (`DecodagentsRun`).
    """

    def __init__(
        self,
        config: _config.Config,
        project_root: str,
        output_dir: str,
    ) -> None:
        # Ustawienia programu, katalog robota do przeskanowania i katalog wyników, który skaner pomija
        self.config = config
        self.project_root = os.path.abspath(project_root)
        self.output_dir = os.path.abspath(output_dir)

        # Role plików, które dostają notatkę
        self.note_roles_lst = ["kod", "konfiguracja", "uruchamianie"]

        # Pliki projektu: wszystkie, tylko sekrety i tylko te, których treść wolno czytać (ścieżki względne z `/`)
        self.file_paths_lst = []
        self.secret_paths_lst = []
        self.readable_paths_lst = []

        # Technologia, która rozpoznała projekt, i jej nazwa z configu (np. `python`)
        self.technology = None
        self.technology_name = ""

        # Pliki z rolami, rozmiarami, liczbą linii i jednostkami
        self.source_files_lst = []

        # Puste pliki i punkty wejścia
        self.empty_paths_lst = []
        self.entrypoints_lst = []

        # Gotowa mapa projektu
        self.project_map = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> _model.ProjectMap:
        """Skanuje projekt robota i zwraca jego mapę (`ProjectMap`).

        Kolejność: lista plików, wydzielenie sekretów, wykrycie technologii, role plików, odczyt plików
        z notatką (liczba linii, puste), jednostki kodu, punkty wejścia, złożenie mapy.
        """
        self._list_files()
        self._find_secrets()
        self._detect_technology()
        self._assign_roles()
        self._read_files()
        self._read_units()
        self._find_entrypoints()
        self._build_map()

        built_map = self.project_map
        return built_map

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _list_files(
        self,
    ) -> None:
        """Przechodzi po katalogach robota i zapisuje posortowane ścieżki plików, pomijając to, co nie jest częścią projektu.

        Pomija pliki i katalogi pasujące do `scan.ignore`, każdy katalog z plikiem `pyvenv.cfg` (środowisko
        wirtualne o dowolnej nazwie, np. `test-venv`) i katalog wyników. Nie wchodzi w dowiązania symboliczne
        do katalogów, a dowiązanie do nieistniejącego pliku nie trafia na listę.
        Wypełnia: `file_paths_lst`. Czyta: `config`, `project_root`.
        """
        # Przejście po katalogach od góry; usunięcie katalogu z listy podkatalogów zatrzymuje wejście do niego.
        found_paths_lst = []
        for directory_path, directory_names_lst, file_names_lst in os.walk(self.project_root):
            # Podkatalogi, które nie są pomijane, zostają na liście do dalszego przejścia.
            directory_names_lst[:] = [
                directory_name
                for directory_name in directory_names_lst
                if not self._is_skipped_directory(directory_path, directory_name)
            ]

            # Pliki bieżącego katalogu: ścieżka względna od katalogu robota, zawsze z `/`.
            for file_name in file_names_lst:
                full_path = os.path.join(directory_path, file_name)
                relative_path = os.path.relpath(full_path, self.project_root).replace(os.sep, "/")

                # Plik zostaje, gdy jest zwykłym plikiem i jego ścieżka nie pasuje do wzorców pomijania.
                is_ignored = _tools.matches_any_pattern(relative_path, self.config.scan_ignore_lst)
                if os.path.isfile(full_path) and not is_ignored:
                    found_paths_lst.append(relative_path)

        found_paths_lst.sort()
        self.file_paths_lst = found_paths_lst

    def _is_skipped_directory(
        self,
        parent_directory_path: str,
        directory_name: str,
    ) -> bool:
        """Mówi, czy podkatalog trzeba pominąć: wzorzec z `scan.ignore`, środowisko wirtualne albo katalog wyników."""
        # Ścieżka katalogu: pełna (do sprawdzeń na dysku) i względna od katalogu robota (do wzorców).
        full_path = os.path.join(parent_directory_path, directory_name)
        relative_path = os.path.relpath(full_path, self.project_root).replace(os.sep, "/")

        # Trzy powody pominięcia: wzorzec z configu, plik `pyvenv.cfg` w katalogu, katalog wyników.
        is_ignored = _tools.matches_any_pattern(relative_path, self.config.scan_ignore_lst)
        is_virtual_environment = os.path.isfile(os.path.join(full_path, "pyvenv.cfg"))
        is_output_dir = os.path.normcase(os.path.abspath(full_path)) == os.path.normcase(self.output_dir)
        is_skipped = is_ignored or is_virtual_environment or is_output_dir

        return is_skipped

    def _find_secrets(
        self,
    ) -> None:
        """Dzieli pliki na sekrety (nazwa pasuje do `scan.secret_files`) i pliki, których treść wolno czytać.

        Wypełnia: `secret_paths_lst`, `readable_paths_lst`. Czyta: `file_paths_lst`, `config`.
        """
        # Podział listy plików według wzorców nazw plików-sekretów.
        secret_paths_lst = []
        readable_paths_lst = []
        for relative_path in self.file_paths_lst:
            # Plik pasujący do wzorca jest sekretem, więc jego treść nie zostanie odczytana przez nikogo.
            if _tools.matches_any_pattern(relative_path, self.config.secret_files_lst):
                secret_paths_lst.append(relative_path)
            else:
                readable_paths_lst.append(relative_path)

        self.secret_paths_lst = secret_paths_lst
        self.readable_paths_lst = readable_paths_lst

    def _detect_technology(
        self,
    ) -> None:
        """Wybiera technologię robota; technologia dostaje tylko pliki, których treść wolno czytać.

        Wypełnia: `technology`, `technology_name`. Czyta: `config`, `project_root`, `readable_paths_lst`.
        """
        # Ładowanie technologii z configu i wybór pierwszej, która rozpoznaje projekt (błąd: `TechnologyError`).
        loader = _base.TechnologyLoader(self.config, self.project_root, self.readable_paths_lst)
        self.technology = loader.run()
        self.technology_name = loader.technology_name

    def _assign_roles(
        self,
    ) -> None:
        """Tworzy `SourceFile` dla każdego pliku: ścieżka, rola i rozmiar z systemu plików (bez otwierania pliku).

        Wypełnia: `source_files_lst`. Czyta: `file_paths_lst`, `secret_paths_lst`, `project_root`.
        """
        # Rola i rozmiar każdego pliku; sekret dostaje rolę bez sprawdzania, czym jest poza nazwą.
        source_files_lst = []
        for relative_path in self.file_paths_lst:
            # Plik-sekret ma rolę `sekret`, pozostałe role wynikają z technologii i configu.
            if relative_path in self.secret_paths_lst:
                file_role = "sekret"
            else:
                file_role = self._find_role(relative_path)

            # Rozmiar z systemu plików i obiekt pliku w mapie.
            full_path = _tools.safe_join(self.project_root, relative_path)
            size_bytes = os.path.getsize(full_path)
            source_file = _model.SourceFile(
                relative_path=relative_path,
                role=file_role,
                size_bytes=size_bytes,
            )
            source_files_lst.append(source_file)

        self.source_files_lst = source_files_lst

    def _find_role(
        self,
        relative_path: str,
    ) -> str:
        """Zwraca rolę pliku, który nie jest sekretem: `kod` (według technologii), potem pierwsza pasująca rola z `scan.roles`, na końcu `inne`.

        Kolejność ról z configu (zależności, uruchamianie, konfiguracja, dokumentacja) rozstrzyga pliki
        pasujące do kilku wzorców, np. `requirements.txt` jest zależnością, a nie dokumentacją.
        """
        # Plik kodu źródłowego technologii ma pierwszeństwo przed rolami z configu.
        if self.technology.is_source(relative_path):
            code_role = "kod"
            return code_role

        # Nazwy ról w mapie dla kluczy z `scan.roles` w configu.
        role_names_dic = {
            "dependency": "zależności",
            "launch": "uruchamianie",
            "config": "konfiguracja",
            "doc": "dokumentacja",
        }

        # Role z configu w kolejności z pliku; pierwsza, której wzorce pasują do pliku, wygrywa.
        file_role = "inne"
        for config_role, role_patterns_lst in self.config.scan_roles_dic.items():
            # Pierwsze dopasowanie kończy szukanie.
            if _tools.matches_any_pattern(relative_path, role_patterns_lst):
                matched_role = role_names_dic[config_role]
                file_role = matched_role
                break

        return file_role

    def _read_files(
        self,
    ) -> None:
        """Czyta pliki z rolą mającą notatkę: zapisuje liczbę linii i zbiera pliki bez żadnej treści.

        Plik, którego nie da się odczytać, zostaje z 0 linii i bez wpisu na liście pustych - błąd odczytu zgłosi
        autor notatki, żeby plik nie zniknął z wyników po cichu.
        Wypełnia: `empty_paths_lst`, `line_count` plików. Czyta: `source_files_lst`, `note_roles_lst`, `project_root`.
        """
        # Odczyt tylko tych plików, które mogą dostać notatkę; pozostałych skaner nie otwiera.
        empty_paths_lst = []
        for source_file in self.source_files_lst:
            # Plik bez roli z notatką (sekret, zależności, dokumentacja, inne) zostaje nieodczytany.
            if source_file.role not in self.note_roles_lst:
                continue

            # Odczyt tekstu; błąd dostępu zostawia plik z 0 linii.
            try:
                full_path = _tools.safe_join(self.project_root, source_file.relative_path)
                file_text = _tools.read_text_safe(full_path)
            except (OSError, ValueError):
                continue

            # Liczba linii i sprawdzenie, czy plik ma jakąkolwiek treść poza białymi znakami.
            source_file.line_count = _tools.count_lines(file_text)
            if file_text.strip() == "":
                empty_paths_lst.append(source_file.relative_path)

        self.empty_paths_lst = empty_paths_lst

    def _read_units(
        self,
    ) -> None:
        """Pyta technologię o jednostki (klasy, funkcje, metody) każdego pliku kodu i zapisuje je w pliku.

        Wypełnia: `units_lst` plików. Czyta: `source_files_lst`, `technology`.
        """
        # Jednostki tylko dla plików z rolą `kod`.
        for source_file in self.source_files_lst:
            # Technologia zwraca jednostki z zakresami linii (pusty albo zepsuty plik daje pustą listę).
            if source_file.role == "kod":
                source_file.units_lst = self.technology.find_units(source_file.relative_path)

    def _find_entrypoints(
        self,
    ) -> None:
        """Pyta technologię o punkty wejścia robota (np. plik z blokiem `__main__`).

        Wypełnia: `entrypoints_lst`. Czyta: `technology`.
        """
        # Punkty wejścia z technologii.
        self.entrypoints_lst = self.technology.find_entrypoints()

    def _build_map(
        self,
    ) -> None:
        """Składa mapę projektu z wyników wszystkich etapów.

        Wypełnia: `project_map`. Czyta: `project_root`, `technology_name`, `source_files_lst`, `note_roles_lst`,
        `secret_paths_lst`, `empty_paths_lst`, `entrypoints_lst`. Kolejność czytania (`reading_order_lst`) liczy tu kod: punkty wejścia, potem reszta.
        """
        # Pliki, które dostaną notatkę: rola z notatką i niepusta treść.
        note_files_lst = [
            source_file
            for source_file in self.source_files_lst
            if source_file.role in self.note_roles_lst and source_file.relative_path not in self.empty_paths_lst
        ]

        # Kolejność czytania liczy kod: najpierw pliki punktów wejścia, potem pozostałe pliki z notatką, każda grupa według ścieżki.
        entrypoint_paths_lst = [entrypoint.relative_path for entrypoint in self.entrypoints_lst]
        note_paths_lst = [source_file.relative_path for source_file in note_files_lst]
        reading_order_lst = sorted(note_paths_lst, key=lambda note_path: (note_path not in entrypoint_paths_lst, note_path))

        # Nazwa robota to nazwa jego katalogu, nazwa technologii to jej nazwa z configu.
        project_name = os.path.basename(self.project_root)
        technology_name = self.technology_name

        # Mapa projektu.
        self.project_map = _model.ProjectMap(
            project_name=project_name,
            project_root=self.project_root,
            technology_name=technology_name,
            files_lst=self.source_files_lst,
            note_files_lst=note_files_lst,
            entrypoints_lst=self.entrypoints_lst,
            secret_paths_lst=self.secret_paths_lst,
            empty_paths_lst=self.empty_paths_lst,
            reading_order_lst=reading_order_lst,
        )
