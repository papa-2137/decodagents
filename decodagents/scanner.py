"""Skaner projektu robota: lista plików bez śmieci i rola każdego pliku.

Istnieje, żeby reszta programu dostawała pewną, sprawdzoną listę plików projektu bez
wywołania modelu: bez środowisk wirtualnych, wyników poprzednich przebiegów i treści
sekretów (reguły 14 i 15 w `AGENTS.md`). Wzorce nazw są w sekcji `scan` configu, więc
zespół zmienia je bez zmian w kodzie.
Warstwa: rdzeń, używany przez budowę mapy projektu.
"""

import fnmatch
import os

import decodagents.model as _model
import decodagents.output as _output
import decodagents.technologies.base as _base


_VENV_MARKER = "pyvenv.cfg"
_ROLE_ORDER = ("dependency", "launch", "config", "doc")


# --- Dopasowanie wzorców ---

def _matches(
    path: str,
    patterns: list[str],
) -> bool:
    """Mówi, czy ścieżka (względna, z `/`) pasuje do któregoś wzorca, bez rozróżniania wielkości liter.

    Wzorzec bez `/` porównujemy z samą nazwą pliku, wzorzec z `/` z całą ścieżką.
    """
    name = path.rsplit("/", 1)[-1].lower()
    found = any(
        fnmatch.fnmatchcase(path.lower() if "/" in pattern else name, pattern.lower())
        for pattern in patterns
    )
    return found


# --- Lista plików ---

def _skip_directory(
    directory: str,
    name: str,
    ignore: list[str],
    output_dir: str,
) -> bool:
    """Mówi, czy pominąć podkatalog: nazwa z `ignore`, środowisko wirtualne, katalog wyników."""
    full_path = os.path.join(directory, name)
    skip = (
        _matches(name, ignore)
        or os.path.isfile(os.path.join(full_path, _VENV_MARKER))
        or os.path.isfile(os.path.join(full_path, _output.MARKER_FILE))
        or os.path.normcase(os.path.abspath(full_path)) == output_dir
    )
    return skip


def list_files(
    root: str,
    scan: _model.ScanConfig,
    output_dir: str,
) -> list[str]:
    """Zwraca posortowaną listę plików projektu: ścieżki względne od `root`, zawsze z `/`.

    Po co: jedno miejsce, które decyduje, co w ogóle jest częścią projektu robota.

    Uwaga: pomija katalogi i pliki o nazwach z `scan.ignore`, każdy katalog z `pyvenv.cfg`
    (środowisko wirtualne o dowolnej nazwie, np. `test-venv`), każdy katalog ze znacznikiem
    wyników i katalog `output_dir` (także gdy jeszcze nie ma znacznika). Nie wchodzi
    w dowiązania symboliczne do katalogów.
    """
    output_dir = os.path.normcase(os.path.abspath(output_dir))
    files = []
    for directory, dir_names, file_names in os.walk(root):
        dir_names[:] = [name for name in dir_names if not _skip_directory(directory, name, scan.ignore, output_dir)]
        relative_dir = os.path.relpath(directory, root).replace(os.sep, "/")
        prefix = "" if relative_dir == "." else relative_dir + "/"
        files.extend(prefix + name for name in file_names if not _matches(name, scan.ignore))
    files.sort()
    return files


# --- Role plików ---

def _role(
    path: str,
    scan: _model.ScanConfig,
    technology: _base.Technology | None,
) -> str:
    """Zwraca rolę pliku: secret, source, potem pierwsza pasująca z `scan.roles`, na końcu other."""
    if _matches(path, scan.secret_files):
        role = "secret"
    elif technology is not None and technology.is_source(path):
        role = "source"
    else:
        role = next((key for key in _ROLE_ORDER if _matches(path, scan.roles.get(key, []))), "other")
    return role


def file_entries(
    root: str,
    files: list[str],
    scan: _model.ScanConfig,
    technology: _base.Technology | None,
) -> list[_model.FileEntry]:
    """Zwraca `FileEntry` dla każdego pliku z listy: ścieżka, rola, rozmiar, technologia.

    Po co: początek mapy projektu - kolejne kroki skanera dopisują do tych obiektów
    jednostki, odwołania, wiedzę i zasięg.

    Uwaga: kolejność ról: secret (`scan.secret_files`) przed wszystkim, żeby plik-sekret
    nigdy nie był traktowany jak kod; potem source (`technology.is_source`), dependency,
    launch, config, doc, other. Skaner nie otwiera żadnego pliku - rozmiar bierze
    z systemu plików. `technology` może być `None` (technologia nierozpoznana): wtedy
    żaden plik nie ma roli source.
    """
    entries = []
    for path in files:
        role = _role(path, scan, technology)
        entry = _model.FileEntry(
            path=path,
            role=role,
            size=os.path.getsize(os.path.join(root, *path.split("/"))),
            technology=technology.name if role == "source" else "",
        )
        entries.append(entry)
    return entries
