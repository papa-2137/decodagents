"""Testy promptu zespołu w wynikach (`team_prompt.py`)."""

import os

import decodagents.team_prompt as _team_prompt
import tests.unit.test_graph as _test_graph


# --- Dane testowe ---

def _context(
    tmp_path,
    prompt: str | None,
) -> object:
    """Kontekst z katalogiem zespołu w `tmp_path/zespol` (z promptem albo bez) i wynikami w `tmp_path/wyniki`."""
    team_dir = tmp_path / "zespol"
    os.makedirs(team_dir)
    if prompt is not None:
        (team_dir / "prompt_kilocode.md").write_text(prompt, encoding="utf-8")
    ctx = _test_graph._context_for(str(tmp_path / "wyniki"))
    ctx.config.team.dir = str(team_dir)
    return ctx


def _log(
    ctx,
) -> str:
    """Zwraca treść logu przebiegu."""
    with open(ctx.run_log.path, encoding="utf-8") as file:
        text = file.read()
    return text


# --- Testy ---

def test_fill_placeholders_keeps_unknown() -> None:
    """Znane znaczniki są podstawione, nieznany zostaje bez zmian i trafia na listę (raz)."""
    text, unknown = _team_prompt.fill_placeholders("{nazwa_robota} {data} {x} {x}", {"nazwa_robota": "R", "data": "D"})

    assert text == "R D {x} {x}"
    assert unknown == ["x"]


def test_prompt_written_with_values_and_warning_for_unknown(
    tmp_path,
) -> None:
    """Prompt trafia do wyników pod `team.prompt_output_name` z podstawioną nazwą robota; nieznany znacznik - ostrzeżenie w logu."""
    ctx = _context(tmp_path, "# Robot {nazwa_robota}\nWygenerowano: {data}\nNie ruszaj {klamry}.\n")

    path = _team_prompt.write_team_prompt("03_robot", ctx)

    assert path == os.path.join(str(tmp_path / "wyniki"), "AGENTS.md")
    with open(path, encoding="utf-8") as file:
        text = file.read()
    assert text.startswith("# Robot 03_robot\nWygenerowano: 20")
    assert "Nie ruszaj {klamry}." in text
    assert "OSTRZEŻENIE: nieznany znacznik {klamry}" in _log(ctx)


def test_missing_prompt_is_a_warning_not_an_error(
    tmp_path,
) -> None:
    """Brak `prompt_kilocode.md` - ostrzeżenie w logu, bez pliku w wynikach, bez wyjątku."""
    ctx = _context(tmp_path, None)

    path = _team_prompt.write_team_prompt("03_robot", ctx)

    assert path == ""
    assert not os.path.exists(os.path.join(str(tmp_path / "wyniki"), "AGENTS.md"))
    assert "OSTRZEŻENIE: brak promptu zespołu" in _log(ctx)


def test_repo_team_prompt_has_only_known_placeholders() -> None:
    """Prompt zespołu z repozytorium używa tylko znanych znaczników."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(repo_dir, "zespol", "prompt_kilocode.md"), encoding="utf-8") as file:
        _text, unknown = _team_prompt.fill_placeholders(file.read(), {"nazwa_robota": "R", "data": "D"})

    assert unknown == []
