"""Diagnostyka modelu: czy endpoint z profilu configu odpowiada i trzyma formę Markdown.

Istnieje, bo przejście Kwadrat → miasto zaczyna się od pytania „czy model w ogóle działa”,
zanim uruchomimy przebieg za realne pieniądze. Trzy sprawdzenia: proste wywołanie,
instrukcja systemowa + pytanie, długa odpowiedź Markdown według krótkiego szablonu
(czy forma przetrwała i czy odpowiedź nie została ucięta). Każde wywołanie pokazuje
tokeny, `finish_reason` i czas; na końcu łączne zużycie (z kosztem według `pricing`)
i podsumowanie OK/BŁĄD z podpowiedzią.
Nie jest testem jednostkowym - pytest go nie zbiera (nazwa nie zaczyna się od `test_`).
Warstwa: narzędzie diagnostyczne.

Uruchomienie (z katalogu głównego repo):
    python -m tests.probe_llm --profile small
"""

import argparse
import os
import sys
from collections.abc import Callable

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

import decodagents.config as _config
import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.progress as _progress


# --- Błędy ---

class _ProbeError(Exception):
    """Błąd wyboru profilu do diagnostyki."""


# --- Sprawdzenia ---

def _shorten(
    text: str,
) -> str:
    """Skraca odpowiedź do jednej linii i 80 znaków na potrzeby podsumowania."""
    one_line = " ".join(text.split())
    short = one_line if len(one_line) <= 80 else one_line[:77] + "..."
    return short


def _check_simple(
    model: BaseChatModel,
    log: Callable[[str], None],
    usage: _model.UsageStats | None,
) -> tuple[bool, str]:
    """Sprawdza, czy model odpowiada na najprostsze pytanie."""
    messages = [HumanMessage(content="Odpowiedz jednym słowem: OK")]
    text = _llm.invoke_text(model, messages, log, "proste wywołanie", usage)
    result = (True, f"odpowiedź: {_shorten(text)}")
    return result


def _check_system(
    model: BaseChatModel,
    log: Callable[[str], None],
    usage: _model.UsageStats | None,
) -> tuple[bool, str]:
    """Sprawdza, czy model przyjmuje instrukcję systemową razem z pytaniem."""
    messages = [
        SystemMessage(content="Odpowiadasz wyłącznie po polsku, jednym krótkim zdaniem."),
        HumanMessage(content="Jakie miasto jest stolicą Polski?"),
    ]
    text = _llm.invoke_text(model, messages, log, "system + user", usage)
    ok = "warszaw" in text.lower()
    detail = f"odpowiedź: {_shorten(text)}"
    if not ok:
        detail += " - brak słowa „Warszawa”: model mógł zignorować instrukcję albo pytanie"
    result = (ok, detail)
    return result


def _markdown_problems(
    text: str,
    headers: list[str],
    entries: int,
) -> list[str]:
    """Zwraca listę rozbieżności odpowiedzi z szablonem (nagłówki, liczba pozycji)."""
    problems = []
    lines = text.strip().splitlines()
    found = [line.strip() for line in lines if line.startswith("#")]
    if found != headers:
        problems.append(f"nagłówki: oczekiwano {headers}, są {found}")
    bullets = sum(1 for line in lines if line.startswith("- `"))
    if bullets < entries:
        problems.append(f"pozycji listy: {bullets}, oczekiwano {entries}")
    return problems


def _check_markdown(
    model: BaseChatModel,
    log: Callable[[str], None],
    usage: _model.UsageStats | None,
) -> tuple[bool, str]:
    """Sprawdza długą odpowiedź Markdown według szablonu: forma i brak ucięcia."""
    entries = 40
    headers = ["# Raport testowy", "## Cel", "## Funkcje", "## Uwagi"]
    template = (
        "# Raport testowy\n\n## Cel\n<jedno zdanie>\n\n## Funkcje\n"
        "- `funkcja_1` - <opis w jednym zdaniu>\n- `funkcja_2` - <opis w jednym zdaniu>\n...\n\n"
        "## Uwagi\n<dwa zdania>"
    )
    messages = [
        SystemMessage(content="Piszesz dokumenty Markdown dokładnie według podanego szablonu, bez wstępu i komentarzy."),
        HumanMessage(
            content=(
                f"Wymyśl moduł robota RPA, który przetwarza faktury, i opisz go według szablonu. "
                f"W sekcji Funkcje podaj dokładnie {entries} pozycji.\n\n<szablon>\n{template}\n</szablon>"
            )
        ),
    ]
    text = _llm.invoke_text(model, messages, log, "długi Markdown", usage)
    problems = _markdown_problems(text, headers, entries)
    if text.lstrip().startswith("```"):
        problems.append("odpowiedź opakowana w blok kodu ``` (do usuwania przy kontroli formy)")
    ok = not any(not problem.startswith("odpowiedź opakowana") for problem in problems)
    detail = f"{len(text)} znaków, " + ("forma zgodna z szablonem" if not problems else "; ".join(problems))
    result = (ok, detail)
    return result


def run_checks(
    model: BaseChatModel,
    log: Callable[[str], None],
    usage: _model.UsageStats | None = None,
) -> list[tuple[str, bool, str]]:
    """Wykonuje wszystkie sprawdzenia modelu i zwraca listę (nazwa, czy OK, opis).

    Po co: jedno miejsce z listą sprawdzeń, które da się wywołać także na udawanym modelu.

    Uwaga: błąd jednego sprawdzenia (`LlmError`) nie przerywa pozostałych. Gdy podano
    `usage`, zużycie wszystkich wywołań jest do niego doliczane.
    """
    checks = [
        ("proste wywołanie", _check_simple),
        ("system + user", _check_system),
        ("długi Markdown według szablonu", _check_markdown),
    ]
    results = []
    for name, check in checks:
        try:
            ok, detail = check(model, log, usage)
        except _llm.LlmError as error:
            ok, detail = False, str(error)
        results.append((name, ok, detail))
    return results


# --- Konfiguracja ---

def _parse_args(
    argv: list[str] | None,
) -> argparse.Namespace:
    """Odczytuje argumenty wiersza poleceń."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(prog="python -m tests.probe_llm", description="Diagnostyka modelu z profilu configu.")
    parser.add_argument("--profile", default="small", help="nazwa profilu z llm.profiles (domyślnie small)")
    parser.add_argument("--config", default=os.path.join(repo_dir, "config.yaml"), help="plik konfiguracyjny")
    args = parser.parse_args(argv)
    return args


def _select_profile(
    config: _model.Config,
    name: str,
) -> _model.LlmProfile:
    """Zwraca profil o podanej nazwie; nieznana nazwa daje `_ProbeError` z listą profili."""
    if name not in config.llm.profiles:
        raise _ProbeError(f"Nieznany profil '{name}'. Profile w configu: {', '.join(config.llm.profiles)}.")
    profile = config.llm.profiles[name]
    return profile


# --- Wyświetlanie ---

def _show_line(
    text: str,
) -> None:
    """Wypisuje linię logu wywołania modelu."""
    print(f"  {text}", flush=True)


def _show_header(
    profile: _model.LlmProfile,
) -> None:
    """Wypisuje, który profil i model jest sprawdzany (bez wartości klucza i adresu)."""
    print(f"Diagnostyka profilu '{profile.name}': model {profile.model}, "
          f"klucz z {profile.api_key_env}, adres z {profile.base_url_env}", flush=True)


def _show_results(
    results: list[tuple[str, bool, str]],
    profile: _model.LlmProfile,
    usage_line: str,
) -> None:
    """Wypisuje wynik każdego sprawdzenia, zużycie i podsumowanie z podpowiedzią przy błędzie."""
    print("\nWyniki:")
    for name, ok, detail in results:
        print(f"  [{'OK' if ok else 'BŁĄD'}] {name}: {detail}")
    print(f"\nZużycie - {usage_line}")
    passed = sum(1 for _, ok, _ in results if ok)
    if passed == len(results):
        print(f"\nPodsumowanie: OK ({passed}/{len(results)})")
    else:
        print(f"\nPodsumowanie: BŁĄD ({passed}/{len(results)} OK)")
        print(f"Podpowiedź: sprawdź zmienne {profile.api_key_env} i {profile.base_url_env}, nazwę modelu "
              f"'{profile.model}' w profilu, dostęp sieciowy do bramki i max_tokens w params.")


def _show_error(
    message: str,
) -> None:
    """Wypisuje błąd startu diagnostyki."""
    print(f"BŁĄD: {message}", file=sys.stderr, flush=True)


# --- Program ---

def main(
    argv: list[str] | None = None,
) -> int:
    """Uruchamia diagnostykę modelu i zwraca kod wyjścia (0 - wszystko OK, 1 - błąd).

    Po co: spis treści diagnostyki - config, profil, model, sprawdzenia, podsumowanie.
    """
    args = _parse_args(argv)
    try:
        config = _config.load_config(args.config)
        profile = _select_profile(config, args.profile)
        model = _llm.make_model(profile)
    except (_config.ConfigError, _ProbeError, _llm.LlmError) as error:
        _show_error(str(error))
        return 1
    _show_header(profile)
    usage = _model.UsageStats(model=profile.model)
    results = run_checks(model, _show_line, usage)
    _show_results(results, profile, _progress.usage_total_line({profile.name: usage}, config.pricing))
    exit_code = 0 if all(ok for _, ok, _ in results) else 1
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
