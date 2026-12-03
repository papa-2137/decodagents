"""Prompt zespołu w wynikach: `zespol/prompt_kilocode.md` skopiowany pod nazwą, którą kilocode wczytuje sam (W7, U8).

Istnieje, żeby przyszły model od pierwszej wiadomości wiedział, jak pracować na notatkach
(od czego zacząć, jak podawać źródła, czego nie zgadywać). Treść należy do zespołu - program
tylko podstawia znaczniki `{nazwa_robota}` i `{data}`; nieznany znacznik zostaje bez zmian
z ostrzeżeniem w logu.
Warstwa: rdzeń, wołany przez węzeł `team_prompt` grafu (przed `index.md`).
"""

import datetime
import os
import re

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.files as _files
import decodagents.output as _output
import decodagents.state as _state


_STAGE = "team_prompt"
_SOURCE_FILE = "prompt_kilocode.md"


def fill_placeholders(
    text: str,
    values: dict[str, str],
) -> tuple[str, list[str]]:
    """Podstawia znaczniki `{nazwa}` wartościami; zwraca (tekst, nieznane znaczniki w kolejności wystąpienia).

    Uwaga: nieznany znacznik zostaje w tekście bez zmian (zespół może pisać nawiasy klamrowe w treści).
    """
    unknown = []

    def replace(
        match: re.Match,
    ) -> str:
        """Zwraca wartość znanego znacznika albo cały znacznik bez zmian."""
        name = match.group(1)
        if name in values:
            return values[name]
        if name not in unknown:
            unknown.append(name)
        return match.group(0)

    filled = re.sub(r"\{(\w+)\}", replace, text)
    result = (filled, unknown)
    return result


def write_team_prompt(
    robot_name: str,
    ctx: _context.RunContext,
) -> str:
    """Zapisuje prompt zespołu w katalogu wyników pod `team.prompt_output_name`; zwraca ścieżkę albo pusty tekst, gdy promptu brak.

    Po co: kilocode wczytuje plik sam, więc model dostaje zasady pracy bez udziału człowieka.

    Uwaga: brak `prompt_kilocode.md` w katalogu zespołu to ostrzeżenie w logu, przebieg idzie dalej.
    """
    with ctx.run_log.stage(_STAGE):
        source = os.path.join(ctx.config.team.dir, _SOURCE_FILE)
        if not os.path.isfile(source):
            ctx.run_log.write(_STAGE, f"OSTRZEŻENIE: brak promptu zespołu {source} - wyniki bez {ctx.config.team.prompt_output_name}")
            return ""
        values = {"nazwa_robota": robot_name, "data": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
        text, unknown = fill_placeholders(_files.read_text_safe(source), values)
        for name in unknown:
            ctx.run_log.write(_STAGE, f"OSTRZEŻENIE: nieznany znacznik {{{name}}} w {_SOURCE_FILE} - zostaje bez zmian (znane: nazwa_robota, data)")
        path = _output.write_text(ctx.output_dir, ctx.config.team.prompt_output_name, text)
        ctx.run_log.write(_STAGE, f"prompt zespołu: {path}")
    return path


def team_prompt_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `team_prompt`: prompt zespołu w wynikach."""
    write_team_prompt(state["project_map"].name, runtime.context)
    update = {}
    return update
