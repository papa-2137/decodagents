"""Miara logiki kodu: ile linii pakietu `decodagents/` faktycznie coś robi, na moduł i razem.

Istnieje, bo sama liczba linii pliku miesza logikę z docstringami, komentarzami i sygnaturami rozpisanymi
po jednym parametrze w linii (styl projektu), więc nie mówi, czy kod rośnie. Miara z `dev_log/plan.md`,
sekcja 13: logika to linie `.py`, które nie są puste, nie są komentarzem, nie należą do docstringu
i nie są linią sygnatury funkcji poza jej pierwszą linią (`self,`, pojedynczy parametr, `)`, `):`, `) -> ...:`).
Pierwsza linia sygnatury (`def nazwa(` albo cała jednoliniowa sygnatura) liczy się jako logika.
Nie jest testem jednostkowym - pytest go nie zbiera (nazwa nie zaczyna się od `test_`).
Warstwa: narzędzie diagnostyczne.

Uruchomienie (z katalogu głównego repo):
    python -m tests.logic_lines
"""

import ast
import os


# --- LogicCounter ---

class LogicCounter:
    """Liczy linie logiki w każdym module pakietu i wypisuje je w kolejności od największego modułu, a na końcu sumę.

    Po co: po każdym kroku raport podaje logikę pakietu i zmienionych modułów, a moduł przekraczający budżet
    z planu jest widoczny od razu.

    Uwaga: to feature z `run()`. Liczone są wszystkie pliki `.py` katalogu pakietu (z podkatalogami, bez
    `__pycache__`); `main.py` i testy nie wchodzą do miary. Wynikiem `run()` jest suma logiki pakietu.
    """

    def __init__(
        self,
        package_dir: str,
    ) -> None:
        self.package_dir = os.path.abspath(package_dir)

        # Ścieżki modułów względem katalogu pakietu (z `/`) i liczba linii logiki każdego z nich
        self.module_paths_lst = []
        self.logic_dic = {}

        # Suma logiki pakietu
        self.total_logic = 0

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> int:
        """Liczy logikę każdego modułu pakietu, wypisuje raport i zwraca sumę logiki pakietu."""
        self._find_modules()
        self._count_modules()
        self._print_report()

        total_logic = self.total_logic
        return total_logic

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _find_modules(
        self,
    ) -> None:
        """Znajduje pliki `.py` pakietu i zapisuje ich ścieżki względne zapisane z `/`, posortowane.

        Wypełnia: `module_paths_lst`. Czyta: `package_dir`.
        """
        # Przejście po katalogach pakietu z pominięciem `__pycache__`
        for directory_path, directory_names_lst, file_names_lst in os.walk(self.package_dir):
            if "__pycache__" not in directory_path:
                for file_name in file_names_lst:
                    if file_name.endswith(".py"):
                        module_path = os.path.join(directory_path, file_name)
                        relative_path = os.path.relpath(module_path, self.package_dir).replace(os.sep, "/")
                        self.module_paths_lst.append(relative_path)

        self.module_paths_lst.sort()

    def _count_modules(
        self,
    ) -> None:
        """Liczy logikę każdego modułu i sumę.

        Wypełnia: `logic_dic`, `total_logic`. Czyta: `module_paths_lst`, `package_dir`.
        """
        # Logika każdego modułu i suma
        for relative_path in self.module_paths_lst:
            module_path = os.path.join(self.package_dir, *relative_path.split("/"))
            module_logic = self._count_logic(module_path)
            self.logic_dic[relative_path] = module_logic
            self.total_logic += module_logic

    def _count_logic(
        self,
        module_path: str,
    ) -> int:
        """Zwraca liczbę linii logiki jednego modułu: wszystkie linie bez pustych, komentarzy, docstringów i dalszych linii sygnatur."""
        # Treść modułu podzielona na linie i drzewo składni do rozpoznania docstringów i sygnatur
        with open(module_path, encoding="utf-8") as module_file:
            module_text = module_file.read()
        module_lines_lst = module_text.split("\n")
        module_tree = ast.parse(module_text)

        # Numery linii (od 1), które nie są logiką: docstringi i dalsze linie sygnatur
        skipped_numbers_set = self._find_skipped_numbers(module_tree)

        # Linie niepuste, niebędące komentarzem i niewyłączone
        module_logic = 0
        for line_number, line_text in enumerate(module_lines_lst, start=1):
            stripped_text = line_text.strip()
            is_logic = bool(stripped_text) and not stripped_text.startswith("#") and line_number not in skipped_numbers_set
            if is_logic:
                module_logic += 1

        return module_logic

    def _find_skipped_numbers(
        self,
        module_tree: ast.Module,
    ) -> set[int]:
        """Zwraca numery linii docstringów (modułu, klas, funkcji) i dalszych linii sygnatur funkcji (od linii po `def` do linii przed pierwszą instrukcją ciała)."""
        # Docstring to pierwsza instrukcja ciała, która jest samym napisem
        skipped_numbers_set = set()
        for syntax_node in ast.walk(module_tree):
            has_body = isinstance(syntax_node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            first_statement = syntax_node.body[0] if has_body and syntax_node.body else None
            is_docstring = (
                isinstance(first_statement, ast.Expr)
                and isinstance(first_statement.value, ast.Constant)
                and isinstance(first_statement.value.value, str)
            )
            if is_docstring:
                skipped_numbers_set.update(range(first_statement.lineno, first_statement.end_lineno + 1))

            # Dalsze linie sygnatury funkcji: między linią `def` a pierwszą instrukcją ciała
            if isinstance(syntax_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                skipped_numbers_set.update(range(syntax_node.lineno + 1, first_statement.lineno))

        return skipped_numbers_set

    def _print_report(
        self,
    ) -> None:
        """Wypisuje logikę każdego modułu od największego do najmniejszego i sumę pakietu.

        Czyta: `logic_dic`, `total_logic`.
        """
        # Moduły od największego; przy remisie według ścieżki
        sorted_modules_lst = sorted(self.logic_dic.items(), key=lambda module_item: (-module_item[1], module_item[0]))

        # Jedna linia na moduł i suma
        for relative_path, module_logic in sorted_modules_lst:
            print(f"{module_logic:6d}  {relative_path}")
        print(f"{self.total_logic:6d}  RAZEM (logika pakietu decodagents/)")


if __name__ == "__main__":
    LogicCounter("decodagents").run()
