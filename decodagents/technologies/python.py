"""Technologia Python: wiedza o kodzie robotów w Pythonie (pliki, jednostki, importy, punkty wejścia).

Istnieje jako jedyne miejsce, które zna składnię Pythona - tylko ten moduł importuje `ast`
(reguła 10 w `AGENTS.md`). Daje skanerowi pewne fakty o kodzie bez wywołania modelu.
Punkty frameworka (krok 25) dochodzą w kolejnym kroku.
Warstwa: technologia, używana przez skaner.
"""

import ast
import os
import re
import sys
import warnings

import decodagents.files as _files
import decodagents.model as _model
import decodagents.technologies.base as _base


# --- Odczyt ---

def _read(
    root: str,
    path: str,
) -> str:
    """Czyta plik projektu (ścieżka względna z `/`) przez wspólny odczyt obcych plików."""
    text = _files.read_text_safe(os.path.join(root, *path.split("/")))
    return text


def _parse(
    text: str,
) -> ast.Module | None:
    """Parsuje kod Pythona bez ostrzeżeń składni; błąd składni daje `None` (brak danych)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            tree = None
    return tree


# --- Jednostki ---

def _collect_units(
    nodes: list[ast.stmt],
    prefix: str,
    units: list[_model.Unit],
) -> None:
    """Dopisuje funkcje i metody z listy węzłów; klasy dają przedrostek nazwy, funkcji zagnieżdżonych nie zbiera."""
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            units.append(_model.Unit(name=prefix + node.name, start=node.lineno, end=node.end_lineno))
        elif isinstance(node, ast.ClassDef):
            _collect_units(node.body, prefix + node.name + ".", units)


# --- Odwołania ---

def _existing(
    root: str,
    parts: list[str],
) -> str:
    """Zwraca ścieżkę względną (z `/`) pliku modułu albo pakietu (`x.py`, `x/__init__.py`) w projekcie albo pusty napis."""
    found = ""
    relative = os.path.normpath(os.path.join(*parts)) if parts else "."
    for candidate in (relative + ".py", os.path.join(relative, "__init__.py")):
        path = os.path.normpath(candidate).replace(os.sep, "/")
        if not path.startswith("../") and os.path.isfile(os.path.join(root, path)):
            found = path
            break
    return found


def _resolve_import(
    root: str,
    bases: list[str],
    module: str,
    names: list[str],
) -> list[str]:
    """Rozwiązuje import do plików projektu, szukając kolejno w katalogach `bases` (pierwszy, który pasuje)."""
    module_parts = [part for part in module.split(".") if part]
    for base in bases:
        base_parts = [part for part in base.split("/") if part]
        found = [_existing(root, base_parts + module_parts + [name]) for name in names if name != "*"]
        found = [path for path in found if path]
        if len(found) < len([name for name in names if name != "*"]) or not names:
            module_file = _existing(root, base_parts + module_parts)
            found += [module_file] if module_file else []
        if found:
            return found
    nothing = []
    return nothing


def _import_targets(
    node: ast.stmt,
    file_dir: str,
) -> list[tuple[list[str], str, list[str], bool]]:
    """Zwraca cele importu jako (katalogi bazowe, moduł, nazwy, czy względny); względny szuka od katalogu pliku w górę."""
    targets = []
    if isinstance(node, ast.Import):
        targets = [([file_dir, ""], alias.name, [], False) for alias in node.names]
    elif isinstance(node, ast.ImportFrom):
        names = [alias.name for alias in node.names]
        if node.level:
            parts = file_dir.split("/") if file_dir else []
            up = node.level - 1
            base = "/".join(parts[:len(parts) - up]) if up <= len(parts) else ".."
            targets = [([base], node.module or "", names, True)]
        else:
            targets = [([file_dir, ""], node.module or "", names, False)]
    return targets


# --- Punkty wejścia ---

def _is_main_check(
    node: ast.stmt,
) -> bool:
    """Mówi, czy węzeł to `if __name__ == "__main__":`."""
    test = node.test if isinstance(node, ast.If) else None
    is_main = (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and len(test.comparators) == 1
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )
    return is_main


def _launch_candidates(
    match: re.Match,
) -> list[str]:
    """Zwraca możliwe ścieżki pliku z wywołania Pythona w skrypcie (`plik.py` albo `-m pakiet.modul`)."""
    if match.group("module"):
        module = match.group("module").replace(".", "/")
        candidates = [module + ".py", module + "/__main__.py"]
    else:
        candidates = [match.group("script").replace("\\", "/")]
    return candidates


def _launched_files(
    root: str,
    launcher: str,
    files: list[str],
) -> list[tuple[str, int]]:
    """Zwraca pliki Pythona projektu uruchamiane ze skryptu (`python plik.py`, `py -m pakiet.modul`) z linią skryptu.

    Uwaga: ścieżkę z wywołania rozwiązuje względem katalogu skryptu, a potem katalogu głównego
    projektu (skrypty często robią `cd` do katalogu robota).
    """
    found = []
    bases = [os.path.dirname(launcher), ""]
    call = re.compile(
        r"\b(?:python[w0-9.]*|py)(?:\.exe)?\b(?:\s+-(?!m\b)\S+)*\s+(?:-m\s+(?P<module>[\w.]+)|\"?(?P<script>[^\s\"]+\.py)\b)",
        re.IGNORECASE,
    )
    for number, line in enumerate(_read(root, launcher).split("\n"), start=1):
        for match in call.finditer(line):
            paths = [
                os.path.normpath(os.path.join(base, candidate)).replace(os.sep, "/")
                for base in bases
                for candidate in _launch_candidates(match)
            ]
            known = [path for path in paths if path in files]
            if known:
                found.append((known[0], number))
    return found


# --- Technologia ---

class PythonTechnology(_base.Technology):
    """Technologia Python (roboty w czystym Pythonie i na frameworku roboforge).

    Po co: daje skanerowi pewne fakty o kodzie Pythona bez wywołania modelu.

    Uwaga: plik z błędem składni daje „brak danych” (puste jednostki), a nie błąd przebiegu.
    """

    name = "python"

    def detect(
        self,
        root: str,
        files: list[str],
    ) -> bool:
        """Mówi, czy projekt ma co najmniej jeden plik `.py`."""
        detected = any(self.is_source(path) for path in files)
        return detected

    def is_source(
        self,
        path: str,
    ) -> bool:
        """Mówi, czy plik jest kodem Pythona (rozszerzenie `.py`)."""
        source = path.lower().endswith(".py")
        return source

    def find_entrypoints(
        self,
        root: str,
        files: list[str],
    ) -> list[_model.EntryPoint]:
        """Zwraca pliki z `if __name__ == "__main__":` (z linią warunku) i pliki uruchamiane ze skryptów .bat/.cmd/.ps1.

        Uwaga: plik uruchamiany ze skryptu dostaje linię 1, a powód wskazuje skrypt i jego linię.
        """
        entrypoints = []
        for path in [path for path in files if self.is_source(path)]:
            tree = _parse(_read(root, path))
            for node in tree.body if tree else []:
                if _is_main_check(node):
                    entrypoints.append(_model.EntryPoint(path=path, line=node.lineno, reason='if __name__ == "__main__"'))
        for launcher in [path for path in files if path.lower().endswith((".bat", ".cmd", ".ps1"))]:
            for path, number in _launched_files(root, launcher, files):
                entrypoints.append(_model.EntryPoint(path=path, line=1, reason=f"uruchamiany z {launcher}:{number}"))
        return entrypoints

    def references(
        self,
        root: str,
        path: str,
    ) -> _model.References:
        """Zwraca pliki projektu, które plik importuje (także względnie i z pakietów), i pakiety zewnętrzne.

        Uwaga: import bezwzględny jest szukany od katalogu pliku, potem od katalogu głównego
        (tak jak Python dla uruchomionego skryptu); nierozwiązany import bezwzględny spoza
        biblioteki standardowej to pakiet zewnętrzny (nazwa najwyższego poziomu).
        """
        references = _model.References()
        tree = _parse(_read(root, path))
        file_dir = os.path.dirname(path)
        for node in ast.walk(tree) if tree else []:
            for bases, module, names, relative in _import_targets(node, file_dir):
                found = _resolve_import(root, bases, module, names)
                top = module.split(".")[0]
                references.files += [item for item in found if item != path and item not in references.files]
                external = not found and not relative and top and top not in sys.stdlib_module_names
                if external and top not in references.packages:
                    references.packages.append(top)
        return references

    def units(
        self,
        root: str,
        path: str,
    ) -> list[_model.Unit]:
        """Zwraca funkcje i metody (`Klasa.metoda`) z zakresami linii; błąd składni daje pustą listę.

        Uwaga: klasy nie są osobnymi jednostkami (ich zakres pokrywa metody), funkcje
        zagnieżdżone w funkcjach należą do funkcji zewnętrznej; linia początku to linia `def`.
        """
        units = []
        tree = _parse(_read(root, path))
        if tree is not None:
            _collect_units(tree.body, "", units)
        return units
