"""Testy składania promptów (`decodagents/prompts.py`)."""

import os

import pytest

import decodagents.prompts as _prompts


# --- Dane testowe ---

def _write(
    path: str,
    text: str,
) -> None:
    """Zapisuje plik tekstowy (tworzy katalogi)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def _make_prompts(
    tmp_path,
    user_text: str = "Plik: {{ plik }}\n<kod>\n{{ kod }}\n</kod>\n",
) -> tuple[str, str]:
    """Tworzy prompty agenta `analyst` i pusty katalog zespołu; zwraca (prompts_dir, team_dir)."""
    prompts_dir = os.path.join(str(tmp_path), "prompts")
    team_dir = os.path.join(str(tmp_path), "zespol")
    _write(os.path.join(prompts_dir, "analyst", "system.md"), "Jesteś analitykiem.\n")
    _write(os.path.join(prompts_dir, "analyst", "user.md"), user_text)
    os.makedirs(team_dir)
    dirs = (prompts_dir, team_dir)
    return dirs


# --- Testy ---

def test_messages_without_team_notes(
    tmp_path,
) -> None:
    """Bez uwag zespołu prompt systemowy to sam prompt bazowy, a dane są wstawione do `user.md`."""
    prompts_dir, team_dir = _make_prompts(tmp_path)

    system, user = _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "raport.py", "kod": "print(1)"})

    assert system.content == "Jesteś analitykiem."
    assert user.content == "Plik: raport.py\n<kod>\nprint(1)\n</kod>\n"


def test_team_notes_are_appended(
    tmp_path,
) -> None:
    """Uwagi dla wszystkich i dla agenta są doklejone w znaczniku, w tej kolejności, z informacją o pierwszeństwie."""
    prompts_dir, team_dir = _make_prompts(tmp_path)
    _write(os.path.join(team_dir, "uwagi", "wszyscy.md"), "- Nie traktuj dostępu do GIT-a jako wymaganego dostępu.\n")
    _write(os.path.join(team_dir, "uwagi", "analyst.md"), "- Pisz krótko.\n")
    _write(os.path.join(team_dir, "uwagi", "reviewer.md"), "- Uwaga recenzenta.\n")

    system, _ = _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a", "kod": "b"})

    assert system.content.startswith("Jesteś analitykiem.\n\nUwagi zespołu poniżej mają pierwszeństwo")
    assert system.content.endswith(
        "<uwagi_zespolu>\n- Nie traktuj dostępu do GIT-a jako wymaganego dostępu.\n\n- Pisz krótko.\n</uwagi_zespolu>"
    )
    assert "recenzenta" not in system.content


def test_empty_notes_file_gives_no_tag(
    tmp_path,
) -> None:
    """Pusty plik uwag nie dokleja znacznika."""
    prompts_dir, team_dir = _make_prompts(tmp_path)
    _write(os.path.join(team_dir, "uwagi", "wszyscy.md"), "\n  \n")

    system, _ = _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a", "kod": "b"})

    assert "<uwagi_zespolu>" not in system.content


def test_missing_variable_is_reported(
    tmp_path,
) -> None:
    """Brak zmiennej użytej w `user.md` daje błąd z nazwą agenta i zmiennej."""
    prompts_dir, team_dir = _make_prompts(tmp_path)

    with pytest.raises(_prompts.PromptError, match="analyst.*'kod'"):
        _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a"})


@pytest.mark.parametrize("missing", ["system.md", "user.md"])
def test_missing_prompt_file_is_reported(
    tmp_path,
    missing: str,
) -> None:
    """Brak pliku promptu daje błąd z nazwą agenta i pliku."""
    prompts_dir, team_dir = _make_prompts(tmp_path)
    os.remove(os.path.join(prompts_dir, "analyst", missing))

    with pytest.raises(_prompts.PromptError, match=f"analyst.*{missing}"):
        _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a", "kod": "b"})


def test_template_syntax_error_is_reported(
    tmp_path,
) -> None:
    """Błąd składni w `user.md` daje błąd z numerem linii."""
    prompts_dir, team_dir = _make_prompts(tmp_path, user_text="Linia 1\n{{ plik \n")

    with pytest.raises(_prompts.PromptError, match="linia 2"):
        _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a"})


def test_common_form_rules_are_appended_before_team_notes(
    tmp_path,
) -> None:
    """Wspólne zasady formy (`prompts/zasady_formy.md`) są doklejane do promptu systemowego przed uwagami zespołu."""
    prompts_dir, team_dir = _make_prompts(tmp_path)
    _write(os.path.join(prompts_dir, "zasady_formy.md"), "Pusta sekcja to Brak.\n")
    _write(os.path.join(team_dir, "uwagi", "wszyscy.md"), "Uwaga zespołu.\n")

    messages = _prompts.build_messages(prompts_dir, team_dir, "analyst", {"plik": "a.py", "kod": "x"})

    system = messages[0].content
    assert system.startswith("Jesteś analitykiem.\n\nPusta sekcja to Brak.\n\n")
    assert system.index("Pusta sekcja to Brak.") < system.index("<uwagi_zespolu>")

