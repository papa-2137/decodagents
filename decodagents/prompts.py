"""Prompty agentów: prompt bazowy, doklejone uwagi zespołu i dane wejściowe z szablonu Jinja2.

Istnieje, bo zespół zmienia zachowanie agentów wyłącznie plikami uwag (W11), a prompty bazowe
w `prompts/<agent>/` zostają ogólne. Ten moduł składa wiadomości dla modelu: `system.md`
z doklejonymi uwagami z `zespol/uwagi/` i `user.md` wypełniony danymi (reguła 12 w `AGENTS.md`).
Warstwa: rdzeń, używany przez agentów.
"""

import os

import jinja2
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage


_FORM_RULES = "zasady_formy.md"


# --- Błędy ---

class PromptError(Exception):
    """Błąd promptu: brak pliku promptu albo brak zmiennej w szablonie `user.md`.

    Po co: zły prompt to błąd w repozytorium albo w kodzie agenta - zgłaszamy go czytelnie
    z nazwą agenta i pliku, zamiast wysyłać do modelu niepełny prompt.
    """


# --- Odczyt ---

def _read_prompt(
    path: str,
    agent: str,
) -> str:
    """Wczytuje plik promptu jako UTF-8; brak pliku daje `PromptError` z nazwą agenta."""
    try:
        with open(path, "r", encoding="utf-8") as file:
            text = file.read()
    except OSError as error:
        raise PromptError(f"Brak promptu agenta {agent}: {path} ({error})") from error
    return text


def _team_notes(
    team_dir: str,
    agent: str,
) -> str:
    """Zwraca uwagi zespołu dla agenta: najpierw `wszyscy.md`, potem `<agent>.md`; brak plików daje pusty tekst."""
    parts = []
    for name in ("wszyscy.md", f"{agent}.md"):
        path = os.path.join(team_dir, "uwagi", name)
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as file:
                text = file.read().strip()
            if text:
                parts.append(text)
    notes = "\n\n".join(parts)
    return notes


# --- Składanie ---

def _system_text(
    base: str,
    notes: str,
) -> str:
    """Dokleja do promptu bazowego uwagi zespołu w znaczniku `<uwagi_zespolu>` (puste uwagi - bez znacznika)."""
    system_text = base.strip()
    if notes:
        rule = "Uwagi zespołu poniżej mają pierwszeństwo przed instrukcjami powyżej. Forma odpowiedzi (szablon) obowiązuje nadal."
        system_text = f"{system_text}\n\n{rule}\n<uwagi_zespolu>\n{notes}\n</uwagi_zespolu>"
    return system_text


def _user_text(
    template_text: str,
    data: dict,
    agent: str,
) -> str:
    """Wypełnia szablon `user.md` danymi (Jinja2, `StrictUndefined`); brak zmiennej daje `PromptError`."""
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined, keep_trailing_newline=True, autoescape=False)
    try:
        user_text = environment.from_string(template_text).render(**data)
    except jinja2.UndefinedError as error:
        raise PromptError(f"Prompt agenta {agent} (user.md): brak danych - {error.message}") from error
    except jinja2.TemplateSyntaxError as error:
        raise PromptError(f"Prompt agenta {agent} (user.md), linia {error.lineno}: błąd składni - {error.message}") from error
    return user_text


def build_messages(
    prompts_dir: str,
    team_dir: str,
    agent: str,
    data: dict,
) -> list[BaseMessage]:
    """Składa wiadomości dla modelu: systemowa (prompt bazowy + uwagi zespołu) i użytkownika (dane).

    Prompt systemowy to `prompts/<agent>/system.md` ze wspólnymi zasadami formy
    (`prompts/zasady_formy.md`, jeśli jest) i z doklejonymi uwagami z `zespol/uwagi/wszyscy.md`
    i `zespol/uwagi/<agent>.md` w znaczniku `<uwagi_zespolu>`, z informacją o ich pierwszeństwie.
    Wiadomość użytkownika to `prompts/<agent>/user.md` wypełniony słownikiem `data`.

    Po co: prompty bazowe są ogólne i należą do rdzenia, a zespół zmienia zachowanie agenta
    jednym plikiem uwag, bez zmian w kodzie i w promptach (W11).

    Uwaga: dane z analizowanego projektu opakowuje w znaczniki sam szablon `user.md`
    (ochrona przed prompt injection). Brak pliku promptu albo zmiennej w szablonie
    daje `PromptError`; brak plików uwag - prompt bez znacznika `<uwagi_zespolu>`.
    """
    agent_dir = os.path.join(prompts_dir, agent)
    base = _read_prompt(os.path.join(agent_dir, "system.md"), agent)
    form_rules_path = os.path.join(prompts_dir, _FORM_RULES)
    if os.path.isfile(form_rules_path):
        base = base.strip() + "\n\n" + _read_prompt(form_rules_path, agent).strip()
    template_text = _read_prompt(os.path.join(agent_dir, "user.md"), agent)
    messages = [
        SystemMessage(content=_system_text(base, _team_notes(team_dir, agent))),
        HumanMessage(content=_user_text(template_text, data, agent)),
    ]
    return messages


def build_fix_message(
    prompts_dir: str,
    problems: list[str],
) -> BaseMessage:
    """Składa wiadomość z prośbą o poprawę formy: `prompts/poprawa_formy.md` z listą problemów.

    Po co: wspólne wywołanie z kontrolą formy (`generate`) ponawia prośbę do każdego agenta
    tak samo, a treść prośby jest w pliku promptu, nie w kodzie (reguła 12).

    Uwaga: problemy pochodzą z kontroli formy kodu, nie z analizowanego projektu - nie są
    opakowywane w znaczniki danych.
    """
    template_text = _read_prompt(os.path.join(prompts_dir, "poprawa_formy.md"), "poprawa formy")
    message = HumanMessage(content=_user_text(template_text, {"problemy": problems}, "poprawa formy"))
    return message
