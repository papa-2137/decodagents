"""Log przebiegu programu: linie postępu na ekranie i w pliku oraz sumy zużycia modeli.

Istnieje, żeby każde uruchomienie zostawiało ślad od pierwszej minuty: linia `[godzina] etap: tekst`
trafia na ekran i do pliku `notatki/_robocze/run_log.txt`, czas każdego etapu jest mierzony, a traceback
błędu ląduje tylko w pliku (na ekranie jest jedna linia z komunikatem). Plik jest dopisywany linia po linii
i zamykany po każdej z nich, więc przerwany przebieg zostawia wszystko, co zdążyło się wydarzyć.
Moduł zbiera też sumy zużycia modeli (liczbę wywołań, tokeny, czas) i pokazuje je w jednej linii
podsumowania na koniec przebiegu. Zapisy są chronione blokadą,
bo agenci pracują równolegle w wielu wątkach. To zwykły zapis do pliku, bez modułu `logging`.
Warstwa: rdzeń; używany przez `main.py`, graf i wywołania modelu.
"""

import collections.abc
import contextlib
import datetime
import os
import threading
import time
import traceback


# --- RunLog ---

class RunLog:
    """Zapisuje przebieg programu: linie postępu w pliku logu i na ekranie oraz sumy zużycia modeli.

    Po co: jedno miejsce, przez które cały program zgłasza postęp, czasy etapów, błędy i sumy zużycia modeli,
    tak że po każdym przebiegu - także przerwanym - zostaje plik logu do diagnozy.
    Parametr `output_dir` to katalog wyników robota (`decodagents_notes`), a `show_on_screen=False`
    wyłącza wypisywanie na ekran (plik logu jest zapisywany zawsze).

    Uwaga: to klasa usługowa z kilkoma metodami publicznymi (`write`, `write_error`, `measure_stage`,
    `record_usage`, `write_usage`), więc nie ma `run()`. Konstruktor niczego nie zapisuje na dysku -
    katalog `notatki/_robocze` powstaje przy pierwszym zapisie. Plik logu jest otwierany w trybie
    dopisywania i zamykany przy każdej linii, więc nic nie czeka w buforze, gdy przebieg zostanie przerwany.
    Jedna blokada chroni zapis linii, zapis błędu z tracebackiem i doliczanie zużycia przed mieszaniem
    się wpisów z równoległych wątków.
    """

    def __init__(
        self,
        output_dir: str,
        show_on_screen: bool = True,
    ) -> None:
        self.output_dir = output_dir
        self.show_on_screen = show_on_screen

        # Ścieżki plików w katalogu roboczym `notatki/_robocze` wewnątrz katalogu wyników; katalog powstaje przy pierwszym zapisie
        self.working_dir = os.path.join(output_dir, "notatki", "_robocze")
        self.log_file_path = os.path.join(self.working_dir, "run_log.txt")

        # Sumy zużycia modeli w całym przebiegu: liczba wywołań, tokeny wejściowe i wyjściowe, czas w sekundach
        self.calls_count = 0
        self.input_tokens_sum = 0
        self.output_tokens_sum = 0
        self.seconds_sum = 0.0

        # Blokada, żeby wątki pracujące równolegle nie mieszały wpisów w pliku i na ekranie
        self.write_lock = threading.RLock()

    # --- Linie postępu ---

    def write(
        self,
        stage_name: str,
        message: str,
    ) -> None:
        """Zapisuje linię `[gg:mm:ss] etap: tekst` w pliku logu i pokazuje ją na ekranie, jeśli ekran jest włączony.

        Po co: podstawowy sposób zgłaszania postępu przez każdy etap programu; linia trafia do pliku
        od razu, więc po przerwaniu przebiegu widać, co zdążyło się wydarzyć.
        """
        # Złożenie linii z aktualną godziną, nazwą etapu i komunikatem
        current_moment = datetime.datetime.now()
        log_line = self._format_line(stage_name, message, current_moment)

        # Zapis linii pod blokadą, żeby linie z różnych wątków nie mieszały się w pliku i na ekranie
        with self.write_lock:
            # Dopisanie linii do pliku logu
            self._append_to_file(log_line)

            # Wypisanie tej samej linii na ekran, gdy ekran jest włączony
            if self.show_on_screen:
                print(log_line, flush=True)

    def write_error(
        self,
        stage_name: str,
        raised_error: BaseException,
    ) -> None:
        """Zapisuje błąd: linię z typem i treścią na ekranie i w pliku, a pełny traceback tylko w pliku.

        Po co: użytkownik widzi na ekranie jeden czytelny komunikat, a szczegóły do diagnozy zostają w logu.
        """
        # Linia z nazwą typu błędu i jego treścią (ta idzie też na ekran)
        error_message = f"BŁĄD: {type(raised_error).__name__}: {raised_error}"

        # Pełny traceback złożony w jeden tekst bez końcowego znaku nowej linii (ten trafia tylko do pliku)
        traceback_lines_lst = traceback.format_exception(raised_error)
        traceback_text = "".join(traceback_lines_lst).rstrip("\n")

        # Linia błędu i traceback zapisane jednym ciągiem, żeby inny wątek nie wcisnął się między nie
        with self.write_lock:
            # Linia błędu na ekranie i w pliku, a pod nią sam traceback tylko w pliku
            self.write(stage_name, error_message)
            self._append_to_file(traceback_text)

    @contextlib.contextmanager
    def measure_stage(
        self,
        stage_name: str,
    ) -> collections.abc.Iterator[None]:
        """Mierzy czas etapu: zapisuje linię początku, a na końcu czas trwania albo informację o przerwaniu.

        Po co: każdy etap w logu ma początek i koniec z czasem, bez ręcznego mierzenia w każdym miejscu
        programu: `with run_log.measure_stage("scan"): ...`.

        Uwaga: przy wyjątku zapisuje tylko linię o przerwaniu i przepuszcza wyjątek dalej; traceback
        zapisuje ten, kto wyjątek obsługuje (`write_error`), żeby nie powtarzał się w zagnieżdżonych etapach.
        """
        # Linia początku etapu i start stopera
        self.write(stage_name, "start")
        started_at = time.monotonic()

        # Wykonanie etapu przez kod wywołujący; błąd zapisujemy jako przerwanie i przepuszczamy dalej
        try:
            yield
        except BaseException:
            # Zapis przerwania z czasem, który upłynął od startu etapu, i przekazanie błędu dalej
            interrupted_duration = self._format_duration(time.monotonic() - started_at)
            self.write(stage_name, f"przerwany po {interrupted_duration}")
            raise

        # Linia końca etapu z czasem jego trwania
        finished_duration = self._format_duration(time.monotonic() - started_at)
        self.write(stage_name, f"koniec ({finished_duration})")

    def _format_line(
        self,
        stage_name: str,
        message: str,
        moment: datetime.datetime,
    ) -> str:
        """Składa linię logu `[gg:mm:ss] etap: tekst` z godziny `moment`, nazwy etapu i komunikatu."""
        # Złożenie linii: godzina, nazwa etapu, komunikat
        log_line = f"[{moment:%H:%M:%S}] {stage_name}: {message}"
        return log_line

    def _format_duration(
        self,
        seconds: float,
    ) -> str:
        """Zwraca czas trwania jako tekst w sekundach z jednym miejscem po przecinku, np. `3.5 s`."""
        # Zaokrąglenie do jednej dziesiątej sekundy i dopisanie jednostki
        duration_text = f"{seconds:.1f} s"
        return duration_text

    # --- Zużycie modeli ---

    def record_usage(
        self,
        input_tokens: int,
        output_tokens: int,
        seconds: float,
    ) -> None:
        """Dolicza do sum przebiegu jedno wywołanie modelu: jego tokeny wejściowe i wyjściowe oraz czas w sekundach.

        Po co: wywołanie modelu po każdej odpowiedzi zgłasza tu swój koszt, a `write_usage` na końcu
        przebiegu pokazuje sumy. Szczegóły każdego wywołania są w jego własnej linii logu.

        Wypełnia: `calls_count`, `input_tokens_sum`, `output_tokens_sum`, `seconds_sum`.
        """
        # Dopisanie wywołania do sum pod blokadą, bo agenci zgłaszają zużycie równolegle
        with self.write_lock:
            self.calls_count += 1
            self.input_tokens_sum += input_tokens
            self.output_tokens_sum += output_tokens
            self.seconds_sum += seconds

    def write_usage(
        self,
    ) -> None:
        """Zapisuje w logu i na ekranie jedną linię z sumą zużycia: liczba wywołań modelu, tokeny wej./wyj. i czas modeli.

        Po co: na końcu przebiegu widać, ile model kosztował, bez osobnego pliku; szczegóły każdego
        wywołania są w liniach logu.

        Uwaga: wywołać po zakończeniu pracy agentów. Czyta: `calls_count`, `input_tokens_sum`,
        `output_tokens_sum`, `seconds_sum`.
        """
        # Linia z sumami zapisana pod nazwą etapu podsumowania
        usage_line = (
            f"wywołania modelu: {self.calls_count}, tokeny wej./wyj.: {self.input_tokens_sum}/{self.output_tokens_sum}, "
            f"czas modeli: {self.seconds_sum:.1f} s"
        )
        self.write("podsumowanie", usage_line)

    # --- Metody używane przez kilka innych ---

    def _prepare_working_dir(
        self,
    ) -> None:
        """Tworzy katalog roboczy `notatki/_robocze` razem z katalogami nadrzędnymi, jeśli jeszcze nie istnieje.

        Jest wywoływana przed każdym zapisem pliku, dzięki czemu konstruktor nie dotyka dysku,
        a pierwszy zapis zawsze ma gdzie trafić.
        Czyta: `working_dir`.
        """
        # Utworzenie katalogu; już istniejący katalog nie jest błędem
        os.makedirs(self.working_dir, exist_ok=True)

    def _append_to_file(
        self,
        text_to_append: str,
    ) -> None:
        """Dopisuje tekst z końcem linii na końcu pliku logu i od razu zamyka plik, więc nic nie zostaje w buforze.

        Czyta: `log_file_path`.
        """
        # Katalog roboczy musi istnieć przed pierwszym zapisem
        self._prepare_working_dir()

        # Dopisanie tekstu w trybie dopisywania, z końcem linii `\n` także na Windows
        with open(self.log_file_path, "a", encoding="utf-8", newline="\n") as log_file:
            log_file.write(text_to_append + "\n")
