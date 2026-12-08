"""Technologia Python: wiedza o kodzie robotów w Pythonie (pliki, jednostki z liniami, punkty wejścia).

Istnieje jako jedyne miejsce, które zna składnię Pythona - tylko ten moduł importuje `ast`. Daje skanerowi i agentom
pewne fakty o kodzie bez wywołania modelu: które pliki są kodem, gdzie zaczynają się i kończą klasy, funkcje
i metody oraz od czego robot się uruchamia.
Warstwa: technologia (kontrakt z `technologies/base.py`), wybierana przez `TechnologyLoader`.
"""

import ast
import os
import re
import warnings

import decodagents.technologies.base as _base


class Python(_base.Technology):
    """Technologia Python: roboty napisane w czystym Pythonie, także na frameworkach w Pythonie (np. roboforge).

    Po co: skaner i agenci dostają od niej pewne fakty o kodzie (źródła, jednostki z numerami linii,
    punkty wejścia) bez wywołania modelu.

    Uwaga: plik z błędem składni albo nieczytelny daje „brak danych” (brak jednostek i brak punktu wejścia
    z bloku `__main__`), a nie błąd przebiegu. Wiedza o frameworkach nie należy do tej klasy - jest w `wiedza/frameworki/`.
    """

    # --- Rozpoznanie ---

    def detect(
        self,
    ) -> bool:
        """Mówi, czy projekt ma co najmniej jeden plik Pythona (rozszerzenie `.py`).

        Po co: program wybiera technologię robota po tym, czy w projekcie jest kod Pythona.
        Czyta: `files_lst`.
        """
        # Sprawdzenie, czy wśród plików robota jest choć jeden plik kodu Pythona.
        has_python_file = any(self.is_source(file_path) for file_path in self.files_lst)

        return has_python_file

    def is_source(
        self,
        relative_path: str,
    ) -> bool:
        """Mówi, czy plik jest kodem Pythona: ma rozszerzenie `.py` zapisane w dowolnej wielkości liter.

        Po co: kod źródłowy dostaje notatkę z funkcjami i czynnościami, a pozostałe pliki inne role.
        """
        # Rozszerzenie `.py` bez względu na wielkość liter (`Modul.PY` też jest kodem).
        is_python_file = relative_path.lower().endswith(".py")

        return is_python_file

    # --- Punkty wejścia ---

    def find_entrypoints(
        self,
    ) -> list[_base.EntryPoint]:
        """Zwraca punkty wejścia robota: pliki z blokiem `if __name__ == "__main__":` i pliki uruchamiane ze skryptów `.bat`, `.cmd`, `.ps1`.

        Po co: mapa projektu i planista wiedzą, od jakiego pliku zacząć czytanie robota.

        Uwaga: ten sam plik może wystąpić dwa razy (z bloku `__main__` i z wywołania w skrypcie) - każdy powód
        to osobny punkt wejścia. Plik z błędem składni nie daje punktu z bloku `__main__`.
        Czyta: `files_lst`.
        """
        # Punkty wejścia z bloków `__main__` w plikach Pythona.
        main_entrypoints_lst = self._find_main_blocks()

        # Punkty wejścia z plików Pythona uruchamianych ze skryptów.
        launched_entrypoints_lst = self._find_launched_files()

        # Oba rodzaje punktów wejścia: najpierw bloki `__main__`, potem wywołania ze skryptów.
        entrypoints_lst = main_entrypoints_lst + launched_entrypoints_lst

        return entrypoints_lst

    def _find_main_blocks(
        self,
    ) -> list[_base.EntryPoint]:
        """Zwraca punkt wejścia dla każdego pliku Pythona, który ma na poziomie modułu blok `if __name__ == "__main__":`.

        Czyta: `files_lst`.
        """
        # Pliki Pythona wśród plików robota i lista wypełniana znalezionymi punktami wejścia.
        source_paths_lst = [file_path for file_path in self.files_lst if self.is_source(file_path)]
        main_entrypoints_lst = []

        # Każdy plik Pythona jest sprawdzany osobno.
        for source_path in source_paths_lst:
            # Drzewo składni pliku; plik z błędem składni albo nieczytelny jest pomijany.
            syntax_tree = self._parse_file(source_path)
            if syntax_tree is None:
                continue

            # Instrukcje najwyższego poziomu: każdy blok `__main__` to punkt wejścia z numerem linii w opisie.
            for statement in syntax_tree.body:
                if self._is_main_check(statement):
                    reason_text = f'blok if __name__ == "__main__" (linia {statement.lineno})'
                    main_entrypoints_lst.append(_base.EntryPoint(source_path, reason_text))

        return main_entrypoints_lst

    def _is_main_check(
        self,
        statement: ast.stmt,
    ) -> bool:
        """Mówi, czy instrukcja to `if __name__ == "__main__":` (porównanie równości nazwy `__name__` z napisem `__main__`)."""
        # Instrukcja musi być `if` z porównaniem w warunku.
        is_main_check = False
        if isinstance(statement, ast.If) and isinstance(statement.test, ast.Compare):
            # Warunek to dokładnie jedno porównanie `__name__ == "__main__"`.
            condition = statement.test
            is_main_check = (
                isinstance(condition.left, ast.Name)
                and condition.left.id == "__name__"
                and len(condition.ops) == 1
                and isinstance(condition.ops[0], ast.Eq)
                and isinstance(condition.comparators[0], ast.Constant)
                and condition.comparators[0].value == "__main__"
            )

        return is_main_check

    def _find_launched_files(
        self,
    ) -> list[_base.EntryPoint]:
        """Zwraca punkty wejścia z plików Pythona uruchamianych w skryptach `.bat`, `.cmd` i `.ps1` robota.

        Czyta: `files_lst`.
        """
        # Skrypty uruchamiające wśród plików robota.
        launcher_extensions = (".bat", ".cmd", ".ps1")
        launcher_paths_lst = [file_path for file_path in self.files_lst if file_path.lower().endswith(launcher_extensions)]
        launched_entrypoints_lst = []

        # Każdy skrypt jest przeglądany osobno.
        for launcher_path in launcher_paths_lst:
            launched_entrypoints_lst += self._find_launched_in_script(launcher_path)

        return launched_entrypoints_lst

    def _find_launched_in_script(
        self,
        launcher_path: str,
    ) -> list[_base.EntryPoint]:
        """Zwraca punkty wejścia z wywołań Pythona w jednym skrypcie: `python plik.py`, `python -u plik.py`, `py -m pakiet.modul`.

        Uwaga: wywołanie wskazujące plik spoza projektu (np. `python C:\\inny\\obcy.py`) jest pomijane, a nieczytelny skrypt
        nie daje punktów wejścia. Powód wskazuje skrypt i numer jego linii.
        """
        # Wzorzec wywołania Pythona w linii skryptu: program (`python`, `pythonw`, `py`), opcje, potem `-m moduł` albo plik `.py`.
        call_pattern = re.compile(
            r"\b(?:python[w0-9.]*|py)(?:\.exe)?\b(?:\s+-(?!m\b)\S+)*\s+(?:-m\s+(?P<module>[\w.]+)|\"?(?P<script>[^\s\"]+\.py)\b)",
            re.IGNORECASE,
        )

        # Odczyt skryptu; nieczytelny skrypt nie daje punktów wejścia.
        try:
            launcher_text = self.read_file(launcher_path)
        except (OSError, ValueError):
            no_entrypoints_lst = []
            return no_entrypoints_lst

        # Linie skryptu z numerami i lista wypełniana znalezionymi punktami wejścia.
        launcher_lines_lst = launcher_text.split("\n")
        launched_entrypoints_lst = []

        # Każda linia skryptu może wołać Pythona (nawet kilka razy).
        for line_number, launcher_line in enumerate(launcher_lines_lst, start=1):
            # Każde wywołanie Pythona w linii jest rozwiązywane do pliku projektu.
            for call_match in call_pattern.finditer(launcher_line):
                launched_path = self._resolve_launched_path(launcher_path, call_match)

                # Tylko plik, który jest w projekcie, jest punktem wejścia.
                if launched_path:
                    reason_text = f"uruchamiany ze skryptu {launcher_path} (linia {line_number})"
                    launched_entrypoints_lst.append(_base.EntryPoint(launched_path, reason_text))

        return launched_entrypoints_lst

    def _resolve_launched_path(
        self,
        launcher_path: str,
        call_match: re.Match,
    ) -> str:
        """Zwraca ścieżkę pliku projektu wskazanego wywołaniem Pythona w skrypcie albo pusty napis, gdy pliku nie ma w projekcie.

        Ścieżkę z wywołania szuka względem katalogu skryptu, a potem katalogu głównego robota (skrypty często robią
        `cd` do katalogu robota). Wywołanie `-m pakiet.modul` oznacza `pakiet/modul.py` albo `pakiet/modul/__main__.py`.
        Czyta: `files_lst`.
        """
        # Możliwe ścieżki pliku z wywołania: moduł (`-m`) albo ścieżka pliku zapisana z `/`.
        module_name = call_match.group("module")
        if module_name:
            module_path = module_name.replace(".", "/")
            candidate_paths_lst = [f"{module_path}.py", f"{module_path}/__main__.py"]
        else:
            script_path = call_match.group("script").replace("\\", "/")
            candidate_paths_lst = [script_path]

        # Ścieżki względem katalogu skryptu i względem katalogu głównego robota, znormalizowane do zapisu z `/`.
        base_dirs_lst = [os.path.dirname(launcher_path), ""]
        joined_paths_lst = [
            os.path.normpath(os.path.join(base_dir, candidate_path)).replace(os.sep, "/")
            for base_dir in base_dirs_lst
            for candidate_path in candidate_paths_lst
        ]

        # Pierwsza z możliwych ścieżek, która jest plikiem projektu.
        known_paths_lst = [joined_path for joined_path in joined_paths_lst if joined_path in self.files_lst]
        resolved_path = known_paths_lst[0] if known_paths_lst else ""

        return resolved_path

    # --- Jednostki ---

    def find_units(
        self,
        relative_path: str,
    ) -> list[_base.Unit]:
        """Zwraca klasy, funkcje i metody (`Klasa.metoda`) pliku z zakresami linii; błąd składni albo nieczytelny plik daje pustą listę.

        Po co: z jednostek powstają granice kawałków długiego pliku i kontrola linii w notatkach.

        Uwaga: klasa jest jednostką i przedrostkiem nazw jej metod (także klasy zagnieżdżonej: `A.B.m`), `async def` też jest
        jednostką, a funkcja zdefiniowana wewnątrz funkcji należy do funkcji zewnętrznej. Linia początku to linia `def`
        albo `class` (bez dekoratorów), a linia końca to ostatnia linia ciała.
        """
        # Drzewo składni pliku; plik z błędem składni albo nieczytelny nie ma jednostek.
        syntax_tree = self._parse_file(relative_path)
        if syntax_tree is None:
            no_units_lst = []
            return no_units_lst

        # Klasy, funkcje i metody z instrukcji najwyższego poziomu.
        units_lst = self._collect_units(syntax_tree.body, "")

        return units_lst

    def _collect_units(
        self,
        statements_lst: list[ast.stmt],
        name_prefix: str,
    ) -> list[_base.Unit]:
        """Zwraca jednostki z listy instrukcji; klasa daje jednostkę i przedrostek nazw swoich metod, funkcji zagnieżdżonych nie zbiera."""
        # Typy węzłów funkcji i lista wypełniana znalezionymi jednostkami.
        function_node_types = (ast.FunctionDef, ast.AsyncFunctionDef)
        units_lst = []

        # Każda instrukcja jest funkcją, klasą albo czymś, co nie jest jednostką.
        for statement in statements_lst:
            # Funkcja albo metoda: jednostka z nazwą z przedrostkiem klasy.
            if isinstance(statement, function_node_types):
                units_lst.append(_base.Unit(name_prefix + statement.name, statement.lineno, statement.end_lineno))

            # Klasa: jednostka, a jej ciało jest przeszukiwane z przedrostkiem `Klasa.`.
            elif isinstance(statement, ast.ClassDef):
                units_lst.append(_base.Unit(name_prefix + statement.name, statement.lineno, statement.end_lineno))
                units_lst += self._collect_units(statement.body, f"{name_prefix}{statement.name}.")

        return units_lst

    # --- Wspólne ---

    def _parse_file(
        self,
        relative_path: str,
    ) -> ast.Module | None:
        """Zwraca drzewo składni pliku Pythona; nieczytelny plik albo błąd składni daje `None` (brak danych).

        Ostrzeżenia składni (np. nieprawidłowa sekwencja `\\d` w zwykłym napisie) są wyciszone, bo kod robota
        jest tylko czytany, a nie uruchamiany.
        """
        # Odczyt pliku; brak pliku albo brak prawa do odczytu to brak danych.
        try:
            code_text = self.read_file(relative_path)
        except (OSError, ValueError):
            no_tree = None
            return no_tree

        # Parsowanie bez ostrzeżeń; błąd składni (także znak null w tekście) to brak danych.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                syntax_tree = ast.parse(code_text)
            except (SyntaxError, ValueError):
                syntax_tree = None

        return syntax_tree
