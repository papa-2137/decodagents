"""Postęp przebiegu: linie na ekranie i w pliku logu.

Istnieje, żeby każde uruchomienie zostawiało ślad od pierwszej minuty: linia
`[godzina] etap: tekst` trafia na ekran i do `_robocze/run_log.txt`, czas każdego etapu
jest mierzony, a traceback błędu ląduje w pliku (na ekranie tylko jedna linia).
Plik jest zapisywany linia po linii, więc przerwany przebieg zostawia wszystko,
co zdążyło się wydarzyć. Zwykły zapis do pliku, bez modułu `logging`.
Warstwa: rdzeń, używany przez `main.py`, graf i wywołania modelu.
"""

import contextlib
import datetime
import os
import time
import traceback
from collections.abc import Iterator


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
