"""Wspólne wywołanie modelu z kontrolą formy: odpowiedź → kontrola według szablonu → poprawki.

Istnieje jako jedyna implementacja zasady z reguły 7 w `AGENTS.md`: model pisze Markdown
według szablonu z `formaty/`, kod sprawdza formę i przy problemach prosi o poprawkę
z listą problemów, do limitu z configu. Każdy agent dostaje tekst w założonej formie
albo tekst z jasną listą problemów, które zostały - przebieg idzie dalej.
Warstwa: rdzeń, używany przez agentów.
"""

from collections.abc import Callable

from langchain_core.messages import AIMessage, BaseMessage

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.prompts as _prompts


# --- Pomocnicze ---

def _add_usage(
    ctx: _context.RunContext,
    agent: str,
    usage: _model.UsageStats,
) -> None:
    """Dolicza zużycie jednego wywołania `generate` do zużycia agenta w kontekście (pod blokadą - analitycy działają równolegle)."""
    with ctx.lock:
        if agent not in ctx.usage:
            ctx.usage[agent] = _model.UsageStats(model=usage.model)
        total = ctx.usage[agent]
        total.calls += usage.calls
        total.input_tokens += usage.input_tokens
        total.output_tokens += usage.output_tokens
        total.seconds += usage.seconds
        total.largest_prompt_chars = max(total.largest_prompt_chars, usage.largest_prompt_chars)


def _problems(
    text: str,
    template: _model.Template,
    role: str,
    extra_check: Callable[[str], list[str]] | None,
) -> list[str]:
    """Zwraca problemy formy według szablonu i - gdy podano - problemy z dodatkowej kontroli."""
    problems = _formats.check_form(text, template, role)
    if extra_check is not None:
        problems += extra_check(text)
    return problems


def _log_problems(
    log: Callable[[str], None],
    title: str,
    problems: list[str],
) -> None:
    """Zapisuje w logu linię tytułu i pod nią każdy problem formy w osobnej linii."""
    log(title)
    for problem in problems:
        log(f"  - {problem}")


# --- Wywołanie ---

def generate(
    ctx: _context.RunContext,
    agent: str,
    messages: list[BaseMessage],
    template: _model.Template,
    role: str,
    target: str,
    extra_check: Callable[[str], list[str]] | None = None,
) -> _model.GenerateResult:
    """Wywołuje model agenta, sprawdza formę odpowiedzi i przy problemach prosi o poprawkę.

    Kolejne próby: odpowiedź → `Brak.` w pustych sekcjach opcjonalnych (`fill_empty_sections`) → `check_form` (+ `extra_check`, np. linie zgodne z kodem) →
    przy problemach nowe wywołanie z pierwotnymi wiadomościami, poprzednią odpowiedzią
    i prośbą o poprawkę z listą problemów (`prompts/poprawa_formy.md`), najwyżej
    `llm.form_fix_attempts` razy.

    Po co: każdy agent ma tę samą, przetestowaną drogę do tekstu w założonej formie,
    a log i zużycie modeli liczą się w jednym miejscu.

    Uwaga: wynik to wersja z najmniejszą liczbą problemów (przy remisie - późniejsza),
    więc gorsza poprawka nie psuje lepszej wersji. Zużycie liczone lokalnie i doliczane
    do `ctx.usage` pod blokadą na końcu - także po błędzie (analitycy działają równolegle). Błąd modelu (`LlmError`, np. ucięta
    odpowiedź) przechodzi dalej do wołającego. `target` to krótki opis w logu (np. ścieżka pliku).
    """
    model = ctx.make_model(ctx.config, agent)
    usage = _model.UsageStats(model=ctx.config.llm.profiles[ctx.config.llm.agents[agent]].model)

    def log(
        line: str,
    ) -> None:
        """Zapisuje linię wywołania w logu przebiegu pod nazwą agenta."""
        ctx.run_log.write(agent, line)

    attempts = ctx.config.llm.form_fix_attempts
    request = list(messages)
    best = None
    try:
        for answer in range(1, attempts + 2):
            label = target if answer == 1 else f"{target} (poprawka {answer - 1}/{attempts})"
            text = _formats.fill_empty_sections(_llm.invoke_text(model, request, log, label, usage), template, role)
            problems = _problems(text, template, role, extra_check)
            if best is None or len(problems) <= len(best.problems):
                best = _model.GenerateResult(text=text, problems=problems, answers=answer)
            best.answers = answer
            if not problems:
                break
            if answer <= attempts:
                _log_problems(log, f"{target}: forma - {len(problems)} problemów, poprawka {answer}/{attempts}", problems)
                request = list(messages) + [AIMessage(content=text), _prompts.build_fix_message(ctx.config.paths.prompts, problems)]
    finally:
        _add_usage(ctx, agent, usage)
    if best.problems:
        _log_problems(log, f"{target}: forma - po {best.answers} odpowiedziach zostało {len(best.problems)} problemów", best.problems)
    return best
