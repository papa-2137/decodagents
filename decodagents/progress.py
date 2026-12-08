"""Log przebiegu programu: linie postępu na ekranie i w pliku oraz tabela zużycia modeli.

Istnieje, żeby każde uruchomienie zostawiało ślad od pierwszej minuty: linia `[godzina] etap: tekst`
trafia na ekran i do pliku `notatki/_robocze/run_log.txt`, czas każdego etapu jest mierzony, a traceback
błędu ląduje tylko w pliku (na ekranie jest jedna linia z komunikatem). Plik jest dopisywany linia po linii
i zamykany po każdej z nich, więc przerwany przebieg zostawia wszystko, co zdążyło się wydarzyć.
Moduł zbiera też zużycie modeli (liczbę wywołań, tokeny, czas) i składa z niego tabelę
`notatki/_robocze/zuzycie.md` oraz linię podsumowania na koniec przebiegu. Zapisy są chronione blokadą,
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
    """Zapisuje przebieg programu: linie postępu w pliku logu i na ekranie oraz zużycie modeli.

    Po co: jedno miejsce, przez które cały program zgłasza postęp, czasy etapów, błędy i zużycie modeli,
    tak że po każdym przebiegu - także przerwanym - zostaje plik logu do diagnozy i tabela zużycia.
    Parametr `output_dir` to katalog wyników robota (`decodagents_notes`), a `show_on_screen=False`
    wyłącza wypisywanie na ekran (plik logu jest zapisywany zawsze).

    Uwaga: to klasa usługowa z kilkoma metodami publicznymi (`write`, `write_error`, `measure_stage`,
    `record_usage`, `write_usage`), więc nie ma `run()`. Konstruktor niczego nie zapisuje na dysku -
    katalog `notatki/_robocze` powstaje przy pierwszym zapisie. Plik logu jest otwierany w trybie
    dopisywania i zamykany przy każdej linii, więc nic nie czeka w buforze, gdy przebieg zostanie przerwany.
    Jedna blokada chroni zapis linii, zapis błędu z tracebackiem i dopisywanie zużycia przed mieszaniem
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
        self.usage_file_path = os.path.join(self.working_dir, "zuzycie.md")

        # Zapisane wywołania modeli: jeden słownik na wywołanie (agent, model, długość promptu, tokeny, czas)
        self.usage_calls_lst = []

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
        agent_name: str,
        model_name: str,
        prompt_chars: int,
        input_tokens: int,
        output_tokens: int,
        seconds: float,
    ) -> None:
        """Dopisuje do statystyk jedno wywołanie modelu: kto je wykonał, na jakim modelu i ile kosztowało.

        Po co: wywołanie modelu po każdej odpowiedzi zgłasza tu swój koszt (długość promptu w znakach,
        tokeny wejściowe i wyjściowe, czas w sekundach), a na końcu przebiegu `write_usage` składa z tego tabelę.

        Wypełnia: `usage_calls_lst`.
        """
        # Słownik z danymi jednego wywołania
        call_usage_dic = {
            "agent_name": agent_name,
            "model_name": model_name,
            "prompt_chars": prompt_chars,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "seconds": seconds,
        }

        # Dopisanie wywołania pod blokadą, bo agenci zgłaszają zużycie równolegle
        with self.write_lock:
            self.usage_calls_lst.append(call_usage_dic)

    def write_usage(
        self,
    ) -> None:
        """Zapisuje tabelę zużycia modeli w `notatki/_robocze/zuzycie.md` i dopisuje do logu linię z sumą.

        Po co: na końcu przebiegu widać, który agent ile razy wywołał model, ile zużył tokenów i czasu -
        to podstawa doboru profili modeli w configu.

        Uwaga: wywołać po zakończeniu pracy agentów. Wywołanie powtórzone nadpisuje plik, który zawsze
        odzwierciedla wszystkie wywołania zapisane do tej pory.
        Czyta: `usage_calls_lst`.
        """
        # Kopia listy wywołań wzięta pod blokadą, żeby tabela i linia sumy powstały z tych samych danych
        with self.write_lock:
            calls_lst = list(self.usage_calls_lst)

        # Treść pliku z tabelą i tekst linii z sumą
        usage_markdown_text = self._build_usage_markdown(calls_lst)
        usage_total_text = self._build_usage_total_text(calls_lst)

        # Katalog roboczy musi istnieć przed zapisem pliku
        self._prepare_working_dir()

        # Zapis tabeli w pliku zużycia (nadpisanie poprzedniej treści)
        with open(self.usage_file_path, "w", encoding="utf-8", newline="\n") as usage_file:
            usage_file.write(usage_markdown_text)

        # Linia z sumą zużycia na ekranie i w logu
        self.write("usage", usage_total_text)

    def _build_usage_markdown(
        self,
        calls_lst: list,
    ) -> str:
        """Składa treść `zuzycie.md`: tabelę z wierszem na agenta (w kolejności pierwszego wywołania) i wierszem sumy.

        Gdy nie zapisano żadnego wywołania, zamiast pustej tabeli zwraca krótką informację o ich braku.
        """
        # Bez wywołań modelu nie ma czego pokazać w tabeli
        if not calls_lst:
            no_calls_markdown = "# Zużycie modeli\n\nBrak wywołań modelu w tym przebiegu.\n"
            return no_calls_markdown

        # Nagłówek dokumentu i tabeli
        table_header = "| Agent | Model | Wywołania | Tokeny wej. | Tokeny wyj. | Czas [s] | Największy prompt [zn.] |"
        table_separator = "|---|---|---|---|---|---|---|"
        markdown_lines_lst = ["# Zużycie modeli", "", table_header, table_separator]

        # Podział wywołań na agentów (w kolejności pierwszego wywołania każdego z nich)
        calls_by_agent_dic = self._group_calls_by_agent(calls_lst)

        # Wiersz tabeli dla każdego agenta
        for agent_name, agent_calls_lst in calls_by_agent_dic.items():
            # Nazwy modeli użytych przez agenta i jego wiersz
            model_text = self._join_model_names(agent_calls_lst)
            agent_row = self._build_usage_row(agent_name, model_text, agent_calls_lst)
            markdown_lines_lst.append(agent_row)

        # Wiersz sumy ze wszystkich wywołań (bez nazwy modelu)
        total_row = self._build_usage_row("**razem**", "", calls_lst)
        markdown_lines_lst.append(total_row)

        # Złożenie wierszy w tekst z końcowym znakiem nowej linii
        usage_markdown = "\n".join(markdown_lines_lst) + "\n"
        return usage_markdown

    def _group_calls_by_agent(
        self,
        calls_lst: list,
    ) -> dict:
        """Dzieli wywołania na grupy według nazwy agenta; agenci są w kolejności pierwszego wywołania."""
        # Słownik: nazwa agenta -> lista jego wywołań
        calls_by_agent_dic = {}

        # Każde wywołanie trafia do listy swojego agenta
        for call_usage_dic in calls_lst:
            # Nazwa agenta, który wykonał wywołanie
            agent_name = call_usage_dic["agent_name"]

            # Pierwsze wywołanie agenta zakłada jego pustą listę
            if agent_name not in calls_by_agent_dic:
                calls_by_agent_dic[agent_name] = []

            # Dopisanie wywołania do listy agenta
            agent_calls_lst = calls_by_agent_dic[agent_name]
            agent_calls_lst.append(call_usage_dic)

        return calls_by_agent_dic

    def _join_model_names(
        self,
        calls_lst: list,
    ) -> str:
        """Zwraca nazwy modeli użytych w wywołaniach, bez powtórzeń i w kolejności użycia, oddzielone przecinkami."""
        # Nazwy modeli ze wszystkich wywołań, z usuniętymi powtórzeniami (kolejność pierwszego użycia zostaje)
        model_names_lst = self._collect_field(calls_lst, "model_name")
        unique_model_names_lst = list(dict.fromkeys(model_names_lst))

        # Złożenie nazw w jeden tekst
        model_text = ", ".join(unique_model_names_lst)
        return model_text

    def _build_usage_row(
        self,
        row_label: str,
        model_text: str,
        calls_lst: list,
    ) -> str:
        """Składa jeden wiersz tabeli zużycia z sum liczonych po wywołaniach z `calls_lst` (lista nie może być pusta)."""
        # Sumy z wywołań wzięte do osobnych zmiennych
        summary_dic = self._summarize_calls(calls_lst)
        calls_count = summary_dic["calls_count"]
        input_tokens = summary_dic["input_tokens"]
        output_tokens = summary_dic["output_tokens"]
        seconds = summary_dic["seconds"]
        largest_prompt_chars = summary_dic["largest_prompt_chars"]

        # Złożenie wiersza w tej samej kolejności kolumn, co nagłówek tabeli
        usage_row = (
            f"| {row_label} | {model_text} | {calls_count} | {input_tokens} | {output_tokens} | "
            f"{seconds:.1f} | {largest_prompt_chars} |"
        )
        return usage_row

    def _build_usage_total_text(
        self,
        calls_lst: list,
    ) -> str:
        """Składa tekst linii z sumą zużycia (liczba wywołań, tokeny wej./wyj., czas modeli) albo informację o braku wywołań."""
        # Bez wywołań modelu nie ma czego sumować
        if not calls_lst:
            no_calls_text = "wywołania modelu: brak"
            return no_calls_text

        # Sumy z wszystkich wywołań wzięte do osobnych zmiennych
        summary_dic = self._summarize_calls(calls_lst)
        calls_count = summary_dic["calls_count"]
        input_tokens = summary_dic["input_tokens"]
        output_tokens = summary_dic["output_tokens"]
        seconds = summary_dic["seconds"]

        # Złożenie linii podsumowania
        usage_total_text = (
            f"wywołania modelu: {calls_count}, tokeny wej./wyj.: {input_tokens}/{output_tokens}, "
            f"czas modeli: {seconds:.1f} s"
        )
        return usage_total_text

    def _summarize_calls(
        self,
        calls_lst: list,
    ) -> dict:
        """Sumuje wywołania modeli: ich liczbę, tokeny wejściowe i wyjściowe, czas oraz największy prompt (maksimum).

        Lista `calls_lst` nie może być pusta, bo z pustej nie da się wziąć największego promptu.
        """
        # Wartości każdego pola ze wszystkich wywołań
        input_tokens_lst = self._collect_field(calls_lst, "input_tokens")
        output_tokens_lst = self._collect_field(calls_lst, "output_tokens")
        seconds_lst = self._collect_field(calls_lst, "seconds")
        prompt_chars_lst = self._collect_field(calls_lst, "prompt_chars")

        # Sumy oraz największy prompt zebrane w jednym słowniku
        summary_dic = {
            "calls_count": len(calls_lst),
            "input_tokens": sum(input_tokens_lst),
            "output_tokens": sum(output_tokens_lst),
            "seconds": sum(seconds_lst),
            "largest_prompt_chars": max(prompt_chars_lst),
        }
        return summary_dic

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

    def _collect_field(
        self,
        calls_lst: list,
        field_name: str,
    ) -> list:
        """Zwraca listę wartości jednego pola (np. `input_tokens`) ze wszystkich wywołań z `calls_lst`, w ich kolejności."""
        # Lista wartości pola, po jednej z każdego wywołania
        field_values_lst = []

        # Wartość pola z każdego wywołania trafia do wyniku
        for call_usage_dic in calls_lst:
            # Wartość pola z tego wywołania
            field_value = call_usage_dic[field_name]

            # Dopisanie wartości do wyniku
            field_values_lst.append(field_value)

        return field_values_lst
