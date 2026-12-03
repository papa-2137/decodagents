"""Postęp przebiegu: linie na ekranie i w pliku logu.

Istnieje, żeby każde uruchomienie zostawiało ślad od pierwszej minuty: linia
`[godzina] etap: tekst` trafia na ekran i do `_robocze/run_log.txt`, czas każdego etapu
jest mierzony, a traceback błędu ląduje w pliku (na ekranie tylko jedna linia).
Plik jest zapisywany linia po linii, więc przerwany przebieg zostawia wszystko,
co zdążyło się wydarzyć. Zwykły zapis do pliku, bez modułu `logging`.
Moduł zbiera też zużycie modeli (wywołania, tokeny, czas) i składa z niego tabelę
`_robocze/zuzycie.md` oraz linię podsumowania na koniec przebiegu.
Warstwa: rdzeń, używany przez `main.py`, graf i wywołania modelu.
"""

import contextlib
import datetime
import os
import time
import traceback
from collections.abc import Iterator

import decodagents.model as _model


# --- Formatowanie ---

def _format_line(
    stage: str,
    text: str,
    now: datetime.datetime,
) -> str:
    """Składa linię `[godzina] etap: tekst`."""
    line = f"[{now:%H:%M:%S}] {stage}: {text}"
    return line


def _format_duration(
    seconds: float,
) -> str:
    """Zwraca czas trwania jako tekst w sekundach z jednym miejscem po przecinku."""
    duration = f"{seconds:.1f} s"
    return duration


# --- Wyświetlanie ---

def _show(
    line: str,
) -> None:
    """Wypisuje linię postępu na ekran."""
    print(line, flush=True)


# --- Log przebiegu ---

class RunLog:
    """Log przebiegu: każda linia idzie do pliku i (opcjonalnie) na ekran.

    Po co: jedno miejsce, przez które cały program zgłasza postęp, czasy etapów i błędy,
    tak że po każdym przebiegu - także przerwanym - zostaje plik do diagnozy.

    Uwaga: plik jest otwierany w trybie dopisywania i zamykany przy każdej linii,
    więc nic nie czeka w buforze, gdy przebieg zostanie przerwany.
    """

    def __init__(
        self,
        path: str,
        show_on_screen: bool = True,
    ) -> None:
        self.path = path
        self.show_on_screen = show_on_screen
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def _append(
        self,
        text: str,
    ) -> None:
        """Dopisuje tekst z końcem linii do pliku logu."""
        with open(self.path, "a", encoding="utf-8", newline="\n") as file:
            file.write(text + "\n")

    def write(
        self,
        stage: str,
        text: str,
    ) -> None:
        """Zapisuje linię `[godzina] etap: tekst` w pliku i pokazuje ją na ekranie.

        Po co: podstawowy sposób zgłaszania postępu przez każdy etap programu.
        """
        line = _format_line(stage, text, datetime.datetime.now())
        self._append(line)
        if self.show_on_screen:
            _show(line)

    def error(
        self,
        stage: str,
        error: BaseException,
    ) -> None:
        """Zapisuje błąd: jedna linia na ekranie i w pliku, pełny traceback tylko w pliku.

        Po co: użytkownik widzi czytelny komunikat, a szczegóły do diagnozy zostają w logu.
        """
        self.write(stage, f"BŁĄD: {type(error).__name__}: {error}")
        details = "".join(traceback.format_exception(error)).rstrip("\n")
        self._append(details)

    @contextlib.contextmanager
    def stage(
        self,
        name: str,
    ) -> Iterator[None]:
        """Mierzy czas etapu: zapisuje początek, a na końcu czas trwania albo przerwanie.

        Po co: każdy etap w logu ma początek i koniec z czasem, bez ręcznego mierzenia
        w każdym miejscu programu (`with run_log.stage("scan"): ...`).

        Uwaga: przy wyjątku zapisuje tylko linię o przerwaniu i przepuszcza wyjątek dalej;
        traceback zapisuje ten, kto wyjątek obsługuje (`error`), żeby nie powtarzał się
        w zagnieżdżonych etapach.
        """
        self.write(name, "start")
        started = time.monotonic()
        try:
            yield
        except BaseException:
            self.write(name, f"przerwany po {_format_duration(time.monotonic() - started)}")
            raise
        self.write(name, f"koniec ({_format_duration(time.monotonic() - started)})")


# --- Zużycie modeli ---

def record_call(
    usage: _model.UsageStats,
    prompt_chars: int,
    input_tokens: int,
    output_tokens: int,
    seconds: float,
) -> None:
    """Dolicza jedno wywołanie modelu do zużycia agenta.

    Po co: `invoke_text` po każdej odpowiedzi modelu dopisuje tu jej koszt, a na końcu
    przebiegu powstaje z tego tabela zużycia.
    """
    usage.calls += 1
    usage.input_tokens += input_tokens
    usage.output_tokens += output_tokens
    usage.seconds += seconds
    usage.largest_prompt_chars = max(usage.largest_prompt_chars, prompt_chars)


def _cost(
    usage: _model.UsageStats,
    pricing: dict[str, _model.Pricing],
) -> float | None:
    """Zwraca koszt zużycia według cennika albo `None`, gdy modelu nie ma w cenniku."""
    if usage.model not in pricing:
        cost = None
    else:
        prices = pricing[usage.model]
        cost = usage.input_tokens / 1_000_000 * prices.input_per_mtok
        cost += usage.output_tokens / 1_000_000 * prices.output_per_mtok
    return cost


def _format_cost(
    cost: float | None,
) -> str:
    """Zwraca koszt z czterema miejscami po przecinku albo `-`, gdy nieznany."""
    text = "-" if cost is None else f"{cost:.4f}"
    return text


def _total(
    usage: dict[str, _model.UsageStats],
) -> _model.UsageStats:
    """Sumuje zużycie wszystkich agentów (największy prompt - maksimum)."""
    total = _model.UsageStats(model="razem")
    for stats in usage.values():
        total.calls += stats.calls
        total.input_tokens += stats.input_tokens
        total.output_tokens += stats.output_tokens
        total.seconds += stats.seconds
        total.largest_prompt_chars = max(total.largest_prompt_chars, stats.largest_prompt_chars)
    return total


def _total_cost(
    usage: dict[str, _model.UsageStats],
    pricing: dict[str, _model.Pricing],
) -> float | None:
    """Zwraca łączny koszt albo `None`, gdy któregoś modelu nie ma w cenniku."""
    costs = [_cost(stats, pricing) for stats in usage.values()]
    total = None if None in costs else sum(costs)
    return total


def _usage_row(
    name: str,
    stats: _model.UsageStats,
    cost: str,
) -> str:
    """Składa jeden wiersz tabeli zużycia."""
    model = "" if stats.model == "razem" else stats.model
    row = (
        f"| {name} | {model} | {stats.calls} | {stats.input_tokens} | {stats.output_tokens} | "
        f"{stats.seconds:.1f} | {stats.largest_prompt_chars} | {cost} |"
    )
    return row


def usage_markdown(
    usage: dict[str, _model.UsageStats],
    pricing: dict[str, _model.Pricing],
) -> str:
    """Składa tabelę zużycia modeli per agent z wierszem sumy (treść `_robocze/zuzycie.md`).

    Po co: po przebiegu widać, który agent ile kosztuje i trwa - podstawa doboru profili.

    Uwaga: koszt `-` oznacza model bez wpisu w sekcji `pricing` configu; suma kosztu jest
    wtedy też nieznana.
    """
    lines = ["# Zużycie modeli", ""]
    if not usage:
        lines.append("Brak wywołań modelu w tym przebiegu.")
    else:
        lines.append("| Agent | Model | Wywołania | Tokeny wej. | Tokeny wyj. | Czas [s] | Największy prompt [zn.] | Koszt |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for agent, stats in usage.items():
            lines.append(_usage_row(agent, stats, _format_cost(_cost(stats, pricing))))
        lines.append(_usage_row("**razem**", _total(usage), _format_cost(_total_cost(usage, pricing))))
    text = "\n".join(lines) + "\n"
    return text


def usage_total_line(
    usage: dict[str, _model.UsageStats],
    pricing: dict[str, _model.Pricing],
) -> str:
    """Zwraca jedną linię podsumowania zużycia wszystkich agentów do konsoli i logu.

    Po co: na końcu przebiegu od razu widać łączną liczbę wywołań, tokenów, czas i koszt.
    """
    total = _total(usage)
    line = (
        f"zużycie: {total.calls} wywołań modelu, tokeny wej./wyj. {total.input_tokens}/{total.output_tokens}, "
        f"czas modeli {total.seconds:.1f} s, koszt {_format_cost(_total_cost(usage, pricing))}"
    )
    return line
