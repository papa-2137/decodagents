"""Testy `decodagents/scanner.py`: lista plików, pomijanie, sekrety, role, puste pliki, jednostki i punkty wejścia mapy projektu."""

import os
import types

import pytest

import decodagents.config as _config
import decodagents.scanner as _scanner
import decodagents.technologies.base as _base
import decodagents.tools as _tools


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


# --- Pomocniki ---

def write_project_file(
    project_root: str,
    relative_path: str,
    file_text: str,
) -> None:
    """Zapisuje plik robota pod ścieżką względną z `/` (UTF-8), tworząc brakujące podkatalogi."""
    # Pełna ścieżka pliku i brakujące podkatalogi.
    file_path = os.path.join(project_root, *relative_path.split("/"))
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # Zapis tekstu bez zamiany końców linii.
    with open(file_path, "w", encoding="utf-8", newline="") as written_file:
        written_file.write(file_text)


def make_config() -> types.SimpleNamespace:
    """Tworzy config z samymi ustawieniami skanera i technologią Python, o małym, własnym zestawie wzorców."""
    # Wzorce pomijania, role (w kolejności dopasowywania), pliki-sekrety i technologie.
    ignore_lst = ["venv", "__pycache__", "*.pyc"]
    roles_dic = {
        "dependency": ["requirements*.txt"],
        "launch": ["*.bat"],
        "config": ["*.json", "*.yml"],
        "doc": ["*.md", "*.txt"],
    }
    secret_files_lst = [".env*", "*.pem"]
    technologies_lst = ["python"]

    config = types.SimpleNamespace(
        scan_ignore_lst=ignore_lst,
        scan_roles_dic=roles_dic,
        secret_files_lst=secret_files_lst,
        technologies_lst=technologies_lst,
    )

    return config


def make_scanner(
    project_root: str,
) -> _scanner.ProjectScanner:
    """Tworzy skaner robota w `project_root` z małym configiem i katalogiem wyników `decodagents_notes` w robocie."""
    # Katalog wyników leży w katalogu robota, tak jak w prawdziwym przebiegu.
    output_dir = os.path.join(project_root, "decodagents_notes")
    scanner = _scanner.ProjectScanner(make_config(), project_root, output_dir)

    return scanner


# --- Mapa projektu przykładowego ---

def test_scan_example_project_with_repo_config() -> None:
    """Projekt przykładowy dostaje role z `config.yaml`, jednostki, puste pliki i punkty wejścia."""
    # Skanowanie projektu przykładowego z prawdziwym configiem repozytorium.
    config = _config.Config(REPO_CONFIG)
    config.run()
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", "python")
    output_dir = os.path.join(example_root, "decodagents_notes")
    project_map = _scanner.ProjectScanner(config, example_root, output_dir).run()

    # Nazwa, technologia i role plików (kolejność plików jest alfabetyczna).
    roles_dic = {source_file.relative_path: source_file.role for source_file in project_map.files_lst}
    expected_roles_dic = {
        "config.yml": "konfiguracja",
        "main.py": "kod",
        "run.bat": "uruchamianie",
        "src/__init__.py": "kod",
        "src/pomocnik.py": "kod",
        "src/raport.py": "kod",
        "src/wspolne.py": "kod",
    }
    assert (project_map.project_name, project_map.technology_name) == ("python", "python")
    assert roles_dic == expected_roles_dic
    assert list(roles_dic) == sorted(roles_dic)

    # Pusty plik nie ma notatki, pozostałe pliki z rolą mającą notatkę tak.
    note_paths_lst = [source_file.relative_path for source_file in project_map.note_files_lst]
    assert project_map.empty_paths_lst == ["src/__init__.py"]
    assert "src/__init__.py" not in note_paths_lst
    assert len(note_paths_lst) == 6

    # Liczba linii i jednostki pliku `main.py` oraz punkty wejścia z technologii.
    main_file = next(source_file for source_file in project_map.files_lst if source_file.relative_path == "main.py")
    unit_names_lst = [unit.unit_name for unit in main_file.units_lst]
    entrypoint_paths_lst = [entrypoint.relative_path for entrypoint in project_map.entrypoints_lst]
    assert main_file.line_count == 34
    assert "MiniWorker.automation_process" in unit_names_lst
    assert entrypoint_paths_lst == ["main.py", "main.py"]


def test_run_twice_gives_equal_maps(
    tmp_path,
) -> None:
    """Drugie wywołanie `run()` tego samego skanera daje taką samą mapę, bez dublowania wyników."""
    # Robot z kodem, sekretem i pustym plikiem; dwa przebiegi tego samego skanera.
    project_root = str(tmp_path)
    write_project_file(project_root, "main.py", "print(1)\n")
    write_project_file(project_root, ".env", "A=1\n")
    write_project_file(project_root, "pusty.py", "")
    scanner = make_scanner(project_root)
    first_map = scanner.run()
    second_map = scanner.run()

    # Mapy są równe, a lista sekretów ma jedną pozycję.
    assert first_map == second_map
    assert second_map.secret_paths_lst == [".env"]


# --- Lista plików ---

def test_ignored_files_virtual_environments_and_output_dir_are_skipped(
    tmp_path,
) -> None:
    """Pliki i katalogi z `scan.ignore`, środowisko wirtualne o dowolnej nazwie i katalog wyników nie trafiają do mapy."""
    # Robot z jednym plikiem kodu i z rzeczami, które mają zostać pominięte.
    project_root = str(tmp_path)
    write_project_file(project_root, "main.py", "print(1)\n")
    write_project_file(project_root, "src/stary.pyc", "x")
    write_project_file(project_root, "src/__pycache__/a.pyc", "x")
    write_project_file(project_root, "venv/lib/biblioteka.py", "x = 1\n")
    write_project_file(project_root, "moje-srodowisko/pyvenv.cfg", "home = /usr\n")
    write_project_file(project_root, "moje-srodowisko/lib/biblioteka.py", "x = 1\n")
    write_project_file(project_root, "wyniki/index.md", "# Wyniki\n")

    # Katalog wyników `wyniki` nie jest na liście `scan.ignore`, więc skaner pomija go tylko dlatego, że dostał jego ścieżkę.
    config = make_config()
    output_dir = os.path.join(project_root, "wyniki")
    project_map = _scanner.ProjectScanner(config, project_root, output_dir).run()

    # W mapie zostaje tylko plik kodu robota.
    paths_lst = [source_file.relative_path for source_file in project_map.files_lst]
    assert paths_lst == ["main.py"]


# --- Role i sekrety ---

def test_roles_follow_secret_code_then_config_order(
    tmp_path,
) -> None:
    """Rola wynika z kolejności: sekret, kod, potem pierwsza pasująca rola z configu, na końcu `inne`."""
    # Robot z plikami wszystkich rodzajów; `requirements.txt` pasuje do zależności i do dokumentacji.
    project_root = str(tmp_path)
    file_names_lst = [".env", "main.py", "requirements.txt", "run.bat", "settings.json", "uwagi.md", "dane.bin", "klucz.pem"]
    for file_name in file_names_lst:
        write_project_file(project_root, file_name, "x = 1\n")
    project_map = make_scanner(project_root).run()

    # Role wszystkich plików.
    roles_dic = {source_file.relative_path: source_file.role for source_file in project_map.files_lst}
    expected_roles_dic = {
        ".env": "sekret",
        "dane.bin": "inne",
        "klucz.pem": "sekret",
        "main.py": "kod",
        "requirements.txt": "zależności",
        "run.bat": "uruchamianie",
        "settings.json": "konfiguracja",
        "uwagi.md": "dokumentacja",
    }
    assert roles_dic == expected_roles_dic
    assert project_map.secret_paths_lst == [".env", "klucz.pem"]

    # Notatkę dostają tylko kod, konfiguracja i skrypt uruchamiający.
    note_paths_lst = [source_file.relative_path for source_file in project_map.note_files_lst]
    assert note_paths_lst == ["main.py", "run.bat", "settings.json"]


def test_secret_file_is_never_read_nor_given_to_technology(
    tmp_path,
    monkeypatch,
) -> None:
    """Treść pliku-sekretu nie jest czytana, a technologia nie dostaje go na liście plików; rozmiar zostaje jako metadana."""
    # Robot z plikiem-sekretem; odczyty tekstu przechodzą przez funkcję, która zapisuje, co czytano.
    project_root = str(tmp_path)
    write_project_file(project_root, "main.py", "print(1)\n")
    write_project_file(project_root, ".env", "HASLO=tajne\n")
    read_paths_lst = []
    original_read = _tools.read_text_safe

    def recording_read(
        file_path: str,
    ) -> str:
        """Zapisuje ścieżkę czytanego pliku i oddaje odczyt oryginalną funkcją."""
        read_paths_lst.append(os.path.basename(file_path))
        read_text = original_read(file_path)

        return read_text

    monkeypatch.setattr(_tools, "read_text_safe", recording_read)

    # Skanowanie robota.
    scanner = make_scanner(project_root)
    project_map = scanner.run()

    # Plik `.env` nie był czytany, nie ma go na liście technologii, a w mapie ma rolę i rozmiar.
    env_file = next(source_file for source_file in project_map.files_lst if source_file.relative_path == ".env")
    assert ".env" not in read_paths_lst
    assert ".env" not in scanner.technology.files_lst
    assert (env_file.role, env_file.size_bytes, env_file.line_count) == ("sekret", 12, 0)


# --- Puste i nieczytelne pliki ---

def test_empty_and_blank_files_have_no_note(
    tmp_path,
) -> None:
    """Plik pusty albo z samymi białymi znakami trafia na listę pustych i nie dostaje notatki."""
    # Robot z plikami: kod, pusty `__init__.py`, plik z samymi białymi znakami i pusty skrypt.
    project_root = str(tmp_path)
    write_project_file(project_root, "main.py", "print(1)\n")
    write_project_file(project_root, "pakiet/__init__.py", "")
    write_project_file(project_root, "biale.py", "\n   \n")
    write_project_file(project_root, "pusty.bat", "")
    project_map = make_scanner(project_root).run()

    # Puste pliki są wymienione, a jednostki pustego pliku kodu nie są szukane.
    note_paths_lst = [source_file.relative_path for source_file in project_map.note_files_lst]
    assert project_map.empty_paths_lst == ["biale.py", "pakiet/__init__.py", "pusty.bat"]
    assert note_paths_lst == ["main.py"]


def test_reading_order_puts_entrypoints_first_then_other_files_by_path(
    tmp_path,
) -> None:
    """Kolejność czytania zaczyna się od punktów wejścia, a reszta plików do notatek idzie po ścieżce."""
    # Robot z plikiem startowym (blok `if __name__`) i dwoma plikami pomocniczymi, z których jeden jest przed nim alfabetycznie.
    project_root = str(tmp_path)
    write_project_file(project_root, "a_pomocniczy.py", "VALUE = 1\n")
    write_project_file(project_root, "start.py", 'if __name__ == "__main__":\n    print(1)\n')
    write_project_file(project_root, "z_pomocniczy.py", "VALUE = 2\n")
    project_map = make_scanner(project_root).run()

    # Punkt wejścia jest pierwszy, potem pozostałe pliki w kolejności ścieżek.
    assert project_map.reading_order_lst == ["start.py", "a_pomocniczy.py", "z_pomocniczy.py"]


def test_unreadable_file_stays_in_notes_with_zero_lines(
    tmp_path,
    monkeypatch,
) -> None:
    """Plik, którego nie da się odczytać, zostaje na liście notatek z 0 linii (błąd zgłosi autor notatki), a nie na liście pustych."""
    # Robot z dwoma plikami kodu; odczyt jednego z nich kończy się błędem dostępu.
    project_root = str(tmp_path)
    write_project_file(project_root, "dobry.py", "print(1)\n")
    write_project_file(project_root, "zly.py", "print(2)\n")
    original_read = _tools.read_text_safe

    def failing_read(
        file_path: str,
    ) -> str:
        """Czyta plik oryginalną funkcją, ale dla pliku `zly.py` zgłasza błąd dostępu."""
        if os.path.basename(file_path) == "zly.py":
            raise PermissionError("brak dostępu")

        read_text = original_read(file_path)

        return read_text

    monkeypatch.setattr(_tools, "read_text_safe", failing_read)
    project_map = make_scanner(project_root).run()

    # Zły plik jest w notatkach z 0 linii, dobry ma linię, lista pustych jest pusta.
    line_counts_dic = {source_file.relative_path: source_file.line_count for source_file in project_map.note_files_lst}
    assert line_counts_dic == {"dobry.py": 1, "zly.py": 0}
    assert project_map.empty_paths_lst == []


# --- Błąd technologii ---

def test_project_without_recognized_technology_raises_technology_error(
    tmp_path,
) -> None:
    """Projekt bez pliku kodu żadnej włączonej technologii kończy się `TechnologyError`."""
    # Robot z samą dokumentacją.
    project_root = str(tmp_path)
    write_project_file(project_root, "uwagi.md", "# Uwagi\n")
    scanner = make_scanner(project_root)

    # Skanowanie musi zgłosić błąd rozpoznania technologii.
    with pytest.raises(_base.TechnologyError):
        scanner.run()
