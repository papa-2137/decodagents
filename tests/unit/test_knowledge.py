"""Testy bazy wiedzy (`decodagents/knowledge.py`)."""

import os

import pytest

import decodagents.knowledge as _knowledge


# --- Dane testowe ---

def _repo_dir() -> str:
    """Zwraca katalog główny repozytorium."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return repo_dir


def _formats_dir() -> str:
    """Zwraca katalog szablonów z repozytorium."""
    formats_dir = os.path.join(_repo_dir(), "formaty")
    return formats_dir


def _write(
    directory: str,
    name: str,
    text: str,
) -> None:
    """Zapisuje plik wiedzy (tworzy katalogi)."""
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, name), "w", encoding="utf-8") as file:
        file.write(text)


def _system_file(
    title: str,
    patterns: str,
) -> str:
    """Zwraca tekst poprawnego pliku wiedzy o systemie."""
    text = f"# {title}\n\nRodzaj: system\nKiedy użyć: Gdy robot korzysta z {title}.\nRozpoznanie: {patterns}\n\n## Opis\nDowolna treść.\n"
    return text


def _example_knowledge() -> list:
    """Wczytuje bazę wiedzy rdzenia i przykładowej warstwy zespołu z repozytorium."""
    files = _knowledge.load_knowledge(
        os.path.join(_repo_dir(), "wiedza"), os.path.join(_repo_dir(), "zespol", "wiedza"), _formats_dir(),
    )
    return files


# --- Wczytanie ---

def test_example_knowledge_loads() -> None:
    """Przykładowa baza wiedzy: 4 pliki z obu warstw, framework z punktami rozszerzenia i plikami frameworka."""
    files = {item.name: item for item in _example_knowledge()}
    roboforge = files["roboforge.md"]
    assert sorted(files) == ["crm.md", "omni.md", "python.md", "roboforge.md"]
    assert files["python.md"].source == "rdzeń"
    assert files["omni.md"].source == "zespół"
    assert files["omni.md"].patterns == ["OMNI_URL", "OmniPage"]
    assert roboforge.kind == "framework"
    assert roboforge.title == "Roboforge"
    assert roboforge.framework_files == ["roboforge/**"]
    assert [(point.name, point.scope) for point in roboforge.extension_points] == [
        ("initialization", "przebieg"), ("get_data", "przebieg"), ("automation_process", "transakcja"),
        ("on_error", "błąd"), ("end_process", "przebieg"),
    ]


def test_team_file_replaces_core_file(
    tmp_path,
) -> None:
    """Plik zespołu o tej samej nazwie zastępuje plik rdzenia."""
    core_dir = os.path.join(str(tmp_path), "wiedza")
    team_dir = os.path.join(str(tmp_path), "zespol", "wiedza")
    _write(core_dir, "omni.md", _system_file("OMNI rdzeń", "`OMNI`"))
    _write(os.path.join(team_dir, "systemy"), "omni.md", _system_file("OMNI zespół", "`OMNI`"))

    files = _knowledge.load_knowledge(core_dir, team_dir, _formats_dir())

    assert [(item.title, item.source) for item in files] == [("OMNI zespół", "zespół")]


def test_missing_directories_give_empty_knowledge(
    tmp_path,
) -> None:
    """Brak katalogów wiedzy daje pustą bazę wiedzy."""
    files = _knowledge.load_knowledge(os.path.join(str(tmp_path), "a"), os.path.join(str(tmp_path), "b"), _formats_dir())
    assert files == []


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("Rodzaj: system\n", "", "Brak linii nagłówka `Rodzaj: <rodzaj>`"),
        ("Kiedy użyć: Gdy robot korzysta z X.\n", "", "Brak linii nagłówka `Kiedy użyć: <kiedy>`"),
        ("Rodzaj: system", "Rodzaj: baza", "wartość `baza` w polu <rodzaj>"),
        ("Rodzaj: system", "Rodzaj: framework", "Brak sekcji `## Cykl życia`"),
    ],
)
def test_bad_knowledge_file_is_reported(
    tmp_path,
    old: str,
    new: str,
    expected: str,
) -> None:
    """Zły nagłówek albo framework bez wymaganych sekcji daje błąd z nazwą pliku."""
    core_dir = os.path.join(str(tmp_path), "wiedza")
    _write(core_dir, "x.md", _system_file("X", "`X`").replace(old, new))

    with pytest.raises(_knowledge.KnowledgeError) as error:
        _knowledge.load_knowledge(core_dir, os.path.join(str(tmp_path), "brak"), _formats_dir())

    assert "x.md" in str(error.value)
    assert expected in str(error.value)


def test_duplicate_name_in_one_layer_is_reported(
    tmp_path,
) -> None:
    """Dwa pliki o tej samej nazwie w jednej warstwie dają błąd."""
    team_dir = os.path.join(str(tmp_path), "zespol")
    _write(os.path.join(team_dir, "systemy"), "omni.md", _system_file("A", "`A`"))
    _write(os.path.join(team_dir, "inne"), "omni.md", _system_file("B", "`B`"))

    with pytest.raises(_knowledge.KnowledgeError, match="omni.md"):
        _knowledge.load_knowledge(os.path.join(str(tmp_path), "brak"), team_dir, _formats_dir())


# --- Spis i dopasowanie ---

def test_knowledge_summary() -> None:
    """Spis bazy wiedzy ma po jednej linii na plik z rodzajem i zdaniem "kiedy użyć"."""
    summary = _knowledge.knowledge_summary(_example_knowledge())
    lines = summary.split("\n")
    assert len(lines) == 4
    assert lines[2].startswith("- `python.md` (technologia) - Każdy plik robota w Pythonie.")


def test_match_patterns_with_line_numbers() -> None:
    """Dopasowanie zwraca pliki wiedzy, których wzorce są w tekście, z numerami linii."""
    text = "from roboforge.launcher import Launcher\n\nOMNI_URL = 'https://omni'\npage = OmniPage(OMNI_URL)\n"
    matches = {match.name: match for match in _knowledge.match_patterns(text, _example_knowledge())}
    assert sorted(matches) == ["omni.md", "python.md", "roboforge.md"]
    assert matches["roboforge.md"].lines == [1]
    assert matches["omni.md"].patterns == ["OMNI_URL", "OmniPage"]
    assert matches["omni.md"].lines == [3, 4]
