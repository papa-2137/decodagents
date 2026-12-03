"""Katalog wyników: przygotowanie na start przebiegu i bezpieczny zapis plików.

Istnieje, bo narzędzie pisze w cudzym miejscu (w katalogu analizowanego robota albo
w katalogu z `--wyniki`). Kasuje wyłącznie katalog, który samo wcześniej utworzyło
i oznaczyło plikiem-znacznikiem, sprawdza prawo zapisu przed czymkolwiek innym i nie
pozwala zapisać pliku poza katalogiem wyników (reguła 14 w `AGENTS.md`).
Warstwa: rdzeń, używany przez `main.py` i moduły zapisujące wyniki.
"""

import os
import shutil


MARKER_FILE = ".decodagents_output"


# --- Błędy ---

class OutputError(Exception):
    """Błąd katalogu wyników z komunikatem dla użytkownika.

    Po co: pozwala zatrzymać program na starcie czytelnym komunikatem (katalog obcy,
    brak prawa zapisu), zanim padnie pierwsze wywołanie modelu.
    """


# --- Sprawdzenia ---

def _is_inside(
    directory: str,
    path: str,
) -> bool:
    """Sprawdza, czy ścieżka leży wewnątrz katalogu i nie jest nim samym."""
    try:
        inside = os.path.commonpath([directory, path]) == directory and path != directory
    except ValueError:
        inside = False
    return inside


# --- Przygotowanie katalogu ---

def _write_marker(
    directory: str,
) -> None:
    """Zapisuje plik-znacznik; przy okazji sprawdza prawo zapisu w katalogu."""
    path = os.path.join(directory, MARKER_FILE)
    text = "Katalog wyników decodagents. Zawartość jest usuwana przy każdym uruchomieniu.\n"
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
    except OSError as error:
        raise OutputError(f"Brak prawa zapisu w katalogu wyników: {directory} ({error})") from error


def _clear_directory(
    directory: str,
    keep: list[str],
    prefix: str = "",
) -> None:
    """Usuwa zawartość katalogu oprócz pliku-znacznika i ścieżek z `keep` (względnych, z `/`).

    Uwaga: katalog, w którym leży ścieżka do zachowania (np. `_robocze` dla `_robocze/plan.md`),
    jest czyszczony rekurencyjnie, a nie usuwany w całości.
    """
    for name in os.listdir(directory):
        relative = f"{prefix}{name}"
        if relative == MARKER_FILE or relative in keep:
            continue
        path = os.path.join(directory, name)
        is_dir = os.path.isdir(path) and not os.path.islink(path)
        if is_dir and any(item.startswith(relative + "/") for item in keep):
            _clear_directory(path, keep, relative + "/")
        elif is_dir:
            shutil.rmtree(path)
        else:
            os.remove(path)


def prepare_output_dir(
    path: str,
    keep: list[str] | None = None,
) -> str:
    """Przygotowuje katalog wyników do nowego przebiegu i zwraca jego ścieżkę bezwzględną.

    Katalog nowy albo pusty dostaje plik-znacznik. Katalog ze znacznikiem jest czyszczony
    (znacznik zostaje). Katalog z zawartością, ale bez znacznika, albo plik w tym miejscu
    daje `OutputError` - wtedy niczego nie kasujemy.

    Po co: każdy przebieg zaczyna od czystego katalogu, a narzędzie nigdy nie usunie
    czegoś, czego samo nie utworzyło.

    Uwaga: prawo zapisu jest sprawdzane (zapis znacznika) przed czyszczeniem, więc przy
    braku prawa zapisu nic nie zostaje usunięte. `keep` - ścieżki względne (z `/`), które
    czyszczenie pomija (tryb `--od-notatek`: `notatki`, `_robocze/plan.md`).
    """
    directory = os.path.abspath(path)
    if os.path.exists(directory) and not os.path.isdir(directory):
        raise OutputError(f"W miejscu katalogu wyników jest plik: {directory}")
    if os.path.isdir(directory):
        names = os.listdir(directory)
        if names and MARKER_FILE not in names:
            raise OutputError(
                f"Katalog wyników nie jest pusty i nie został utworzony przez decodagents "
                f"(brak pliku {MARKER_FILE}): {directory}. Niczego nie usunięto - "
                f"wskaż inny katalog albo opróżnij ten ręcznie."
            )
    else:
        try:
            os.makedirs(directory)
        except OSError as error:
            raise OutputError(f"Nie można utworzyć katalogu wyników: {directory} ({error})") from error
    _write_marker(directory)
    try:
        _clear_directory(directory, keep or [])
    except OSError as error:
        raise OutputError(
            f"Nie można wyczyścić katalogu wyników: {directory} ({error}). "
            f"Sprawdź, czy żaden plik z wyników nie jest otwarty w innym programie."
        ) from error
    return directory


# --- Zapis plików ---

def write_text(
    output_dir: str,
    relative_path: str,
    text: str,
) -> str:
    """Zapisuje tekst w UTF-8 pod ścieżką względną w katalogu wyników i zwraca pełną ścieżkę.

    Brakujące podkatalogi tworzy (np. `notatki/common/omni_page.py.md`).

    Po co: jedno miejsce zapisu wyników, które nie wypuści pliku poza katalog wyników
    (np. przez `..` albo ścieżkę bezwzględną zbudowaną z nazwy pliku robota).

    Uwaga: końce linii zawsze `\\n`, niezależnie od systemu - pliki są takie same
    na Kwadracie, na mieście i w testach.
    """
    directory = os.path.abspath(output_dir)
    target = os.path.normpath(os.path.join(directory, relative_path))
    if not _is_inside(directory, target):
        raise OutputError(f"Ścieżka wychodzi poza katalog wyników: {relative_path}")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return target
