"""Testy skanera (`decodagents/scanner.py`): lista plików bez śmieci i role plików."""

import os

import pytest

import decodagents.config as _config
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.output as _output
import decodagents.scanner as _scanner
import decodagents.technologies.python as _python


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# --- Dane testowe ---

def _scan() -> _model.ScanConfig:
    """Zwraca ustawienia skanera jak w `config.yaml`, w skróconej postaci."""
    scan = _model.ScanConfig(
        secret_files=["*.pfx", ".env*"],
        secret_values=[],
        ignore=["venv", ".git", "__pycache__", "dev_agents_doc", "*.pyc"],
        roles={
            "dependency": ["requirements*.txt", "pyproject.toml"],
            "launch": ["*.bat", "*.ps1"],
            "config": ["*.yml", "*.json", "*.toml"],
            "doc": ["*.md", "*.txt"],
        },
    )
    return scan


def _write(
    root: str,
    path: str,
    text: str = "x",
) -> None:
    """Zapisuje plik projektu (ścieżka względna z `/`), tworząc katalogi."""
    full_path = os.path.join(root, *path.split("/"))
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


def _list(
    root: str,
    output_dir: str = "",
) -> list[str]:
    """Woła `list_files` z ustawieniami testowymi; domyślny katalog wyników leży poza projektem."""
    files = _scanner.list_files(root, _scan(), output_dir or os.path.join(root, "..", "poza"))
    return files


# --- Lista plików ---

def test_files_are_relative_sorted_with_slash(
    tmp_path,
) -> None:
    """Ścieżki są względne od katalogu robota, z `/`, posortowane."""
    root = str(tmp_path)
    for path in ["main.py", "src/b.py", "src/a.py", "src/pod/c.py"]:
        _write(root, path)

    files = _list(root)

    assert files == ["main.py", "src/a.py", "src/b.py", "src/pod/c.py"]


def test_ignored_names_are_skipped(
    tmp_path,
) -> None:
    """Katalogi i pliki o nazwach z `ignore` (także wzorce i inna wielkość liter) są pomijane."""
    root = str(tmp_path)
    for path in ["main.py", "venv/lib/x.py", "VENV/y.py", ".git/config", "src/__pycache__/a.pyc", "src/b.pyc", "dev_agents_doc/notatka.md"]:
        _write(root, path)

    files = _list(root)

    assert files == ["main.py"]


def test_directory_with_pyvenv_cfg_is_skipped(
    tmp_path,
) -> None:
    """Katalog z `pyvenv.cfg` jest pomijany niezależnie od nazwy (robot 01 ma `test-venv`)."""
    root = str(tmp_path)
    _write(root, "main.py")
    _write(root, "test-venv/pyvenv.cfg", "home = C:\\Python")
    _write(root, "test-venv/Lib/site-packages/pakiet.py")

    files = _list(root)

    assert files == ["main.py"]


def test_output_directories_are_skipped(
    tmp_path,
) -> None:
    """Katalog wyników (z `output_dir`, także bez znacznika) i każdy katalog ze znacznikiem są pomijane."""
    root = str(tmp_path)
    _write(root, "main.py")
    _write(root, "decodagents_notes/index.md")
    _write(root, "stare_wyniki/" + _output.MARKER_FILE, "")
    _write(root, "stare_wyniki/index.md")

    files = _list(root, os.path.join(root, "decodagents_notes"))

    assert files == ["main.py"]


# --- Role plików ---

@pytest.mark.parametrize(
    "path, role",
    [
        ("main.py", "source"),
        ("src/reguly.py", "source"),
        ("requirements.txt", "dependency"),
        ("requirements-dev.txt", "dependency"),
        ("pyproject.toml", "dependency"),
        ("run.bat", "launch"),
        ("RUN.BAT", "launch"),
        ("config.yml", "config"),
        ("resources/mapa.json", "config"),
        ("README.md", "doc"),
        ("notatki.txt", "doc"),
        ("certs/client.pfx", "secret"),
        (".env", "secret"),
        (".env.local", "secret"),
        ("dane/wejscie/zgloszenia.csv", "other"),
        ("logs/robot.log", "other"),
    ],
)
def test_roles(
    tmp_path,
    path: str,
    role: str,
) -> None:
    """Rola pliku: secret, source, dependency, launch, config, doc, other - pierwsze trafienie."""
    root = str(tmp_path)
    _write(root, path)

    entries = _scanner.file_entries(root, [path], _scan(), _python.PythonTechnology())

    assert entries[0].role == role


def test_source_has_technology_and_size(
    tmp_path,
) -> None:
    """Plik kodu ma nazwę technologii i rozmiar; plik niebędący kodem ma pustą technologię."""
    root = str(tmp_path)
    _write(root, "main.py", "print(1)\n")
    _write(root, "config.yml", "a: 1\n")

    entries = _scanner.file_entries(root, ["main.py", "config.yml"], _scan(), _python.PythonTechnology())

    assert [(entry.path, entry.technology, entry.size) for entry in entries] == [("main.py", "python", 9), ("config.yml", "", 5)]


def test_secret_wins_over_other_roles(
    tmp_path,
) -> None:
    """Plik pasujący do `secret_files` ma rolę secret, nawet gdy pasuje też do innej roli."""
    root = str(tmp_path)
    _write(root, "config.yml")
    scan = _scan()
    scan.secret_files = ["config.yml"]

    entries = _scanner.file_entries(root, ["config.yml"], scan, _python.PythonTechnology())

    assert entries[0].role == "secret"


def test_pattern_with_slash_matches_path(
    tmp_path,
) -> None:
    """Wzorzec z `/` porównujemy z całą ścieżką względną, nie z samą nazwą."""
    root = str(tmp_path)
    _write(root, "resources/a.dat")
    _write(root, "inne/a.dat")
    scan = _scan()
    scan.roles["config"] = ["resources/*.dat"]

    entries = _scanner.file_entries(root, ["inne/a.dat", "resources/a.dat"], scan, _python.PythonTechnology())

    assert [entry.role for entry in entries] == ["other", "config"]


def test_without_technology_there_is_no_source(
    tmp_path,
) -> None:
    """Bez rozpoznanej technologii żaden plik nie ma roli source."""
    root = str(tmp_path)
    _write(root, "main.py")

    entries = _scanner.file_entries(root, ["main.py"], _scan(), None)

    assert (entries[0].role, entries[0].technology) == ("other", "")


def test_secret_file_is_not_opened(
    tmp_path,
    monkeypatch,
) -> None:
    """Skaner nie otwiera plików - także sekretów; bierze tylko rozmiar."""
    root = str(tmp_path)
    _write(root, "certs/client.pfx", "tajne")

    def _no_open(*args, **kwargs):
        raise AssertionError("skaner otworzył plik")

    monkeypatch.setattr("builtins.open", _no_open)
    entries = _scanner.file_entries(root, ["certs/client.pfx"], _scan(), _python.PythonTechnology())

    assert (entries[0].role, entries[0].size) == ("secret", 5)


# --- Mapa projektu ---

def _repo_config_and_knowledge() -> tuple[_model.Config, list[_model.KnowledgeFile]]:
    """Zwraca config z repo i bazę wiedzy rdzenia z warstwą zespołu (roboforge, OMNI, CRM)."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    return config, knowledge


def _map_of(
    root: str,
    knowledge: list[_model.KnowledgeFile] | None = None,
) -> _model.ProjectMap:
    """Buduje mapę projektu z configiem repo; katalog wyników poza projektem."""
    config, repo_knowledge = _repo_config_and_knowledge()
    project_map = _scanner.build_project_map(config, root, repo_knowledge if knowledge is None else knowledge, os.path.join(root, "..", "poza"))
    return project_map


def _entry(
    project_map: _model.ProjectMap,
    path: str,
) -> _model.FileEntry:
    """Zwraca wpis pliku z mapy po ścieżce."""
    entry = next(entry for entry in project_map.files if entry.path == path)
    return entry


def test_map_of_example_project() -> None:
    """Mini robot: technologia, framework, role, punkt wejścia, 5 punktów frameworka."""
    project_map = _map_of(os.path.join(_REPO_DIR, "tests", "przyklady", "python"))

    assert (project_map.name, project_map.technology, project_map.framework) == ("python", "python", "roboforge.md")
    assert [(entry.path, entry.role) for entry in project_map.files] == [
        ("config.yml", "config"),
        ("main.py", "source"),
        ("run.bat", "launch"),
        ("src/__init__.py", "source"),
        ("src/pomocnik.py", "source"),
        ("src/raport.py", "source"),
        ("src/wspolne.py", "source"),
    ]
    assert [(point.path, point.line) for point in project_map.entrypoints] == [("main.py", 31), ("main.py", 1)]
    assert [(hook.point, hook.scope, hook.line) for hook in project_map.hooks] == [
        ("initialization", "przebieg", 13),
        ("get_data", "przebieg", 16),
        ("automation_process", "transakcja", 19),
        ("on_error", "błąd", 24),
        ("end_process", "przebieg", 27),
    ]


def test_map_has_units_references_and_knowledge() -> None:
    """Plik kodu ma jednostki, odwołania do plików robota i pakiety; dopasowania wiedzy z numerami linii."""
    project_map = _map_of(os.path.join(_REPO_DIR, "tests", "przyklady", "python"))
    main = _entry(project_map, "main.py")

    assert [unit.name for unit in main.units][:3] == ["MiniWorker", "MiniWorker.initialization", "MiniWorker.get_data"]
    assert sorted(main.references.files) == ["src/pomocnik.py", "src/raport.py", "src/wspolne.py"]
    assert main.references.packages == ["roboforge"]
    roboforge = next(match for match in main.knowledge if match.name == "roboforge.md")
    assert roboforge.lines == [3, 4, 5]
    assert _entry(project_map, "config.yml").knowledge == []


def test_framework_files_are_marked_and_not_analysed(
    tmp_path,
) -> None:
    """Pliki pasujące do `Pliki frameworka:` (kopia frameworka w projekcie) nie mają wiedzy, jednostek ani punktów."""
    root = str(tmp_path / "robot")
    _write(root, "main.py", "from roboforge.processing._worker import _Worker\n\n\nclass W(_Worker):\n    def get_data(self):\n        return []\n")
    _write(root, "roboforge/processing/_worker.py", "import roboforge\n\n\nclass _Worker:\n    def get_data(self):\n        return []\n")

    project_map = _map_of(root)
    framework_file = _entry(project_map, "roboforge/processing/_worker.py")

    assert project_map.framework == "roboforge.md"
    assert (framework_file.is_framework, framework_file.knowledge, framework_file.units) == (True, [], [])
    assert _entry(project_map, "main.py").is_framework is False
    assert _entry(project_map, "main.py").references.files == []
    assert [(hook.path, hook.unit) for hook in project_map.hooks] == [("main.py", "W.get_data")]


def test_map_without_framework(
    tmp_path,
) -> None:
    """Robot bez frameworka: pusty framework, brak punktów frameworka, punkty wejścia są."""
    root = str(tmp_path / "robot")
    _write(root, "skrypt.py", "def main():\n    pass\n\n\nif __name__ == \"__main__\":\n    main()\n")

    project_map = _map_of(root)

    assert (project_map.technology, project_map.framework, project_map.hooks) == ("python", "", [])
    assert [(point.path, point.line) for point in project_map.entrypoints] == [("skrypt.py", 5)]


def test_map_without_technology(
    tmp_path,
) -> None:
    """Projekt w nieznanej technologii: same pliki z rolami, bez kodu, punktów i frameworka."""
    root = str(tmp_path / "robot")
    _write(root, "proces.xaml", "<Activity/>")
    _write(root, "config.json", "{}")

    project_map = _map_of(root)

    assert (project_map.technology, project_map.framework, project_map.entrypoints) == ("", "", [])
    assert [(entry.path, entry.role) for entry in project_map.files] == [("config.json", "config"), ("proces.xaml", "other")]


def test_systems_are_matched_only_in_robot_files(
    tmp_path,
) -> None:
    """Wiedza o systemie trafia do pliku kodu i configu, w którym jest wzorzec; nie do dokumentacji ani sekretów."""
    root = str(tmp_path / "robot")
    _write(root, "omni.py", "import os\nOMNI_URL = os.environ['OMNI_URL']\n")
    _write(root, "config.yml", "crm: CRM_API_URL\n")
    _write(root, "README.md", "OMNI_URL i CRM_API_URL\n")
    _write(root, ".env", "OMNI_URL=x\n")

    project_map = _map_of(root)

    assert [(match.name, match.lines) for match in _entry(project_map, "omni.py").knowledge if match.name == "omni.md"] == [("omni.md", [2])]
    assert [match.name for match in _entry(project_map, "config.yml").knowledge] == ["crm.md"]
    assert _entry(project_map, "README.md").knowledge == []
    assert _entry(project_map, ".env").knowledge == []
