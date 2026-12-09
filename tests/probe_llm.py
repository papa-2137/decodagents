"""Diagnostyka modelu: czy serwer z profilu configu odpowiada i czy model trzyma formę Markdown.

Istnieje, bo po przeniesieniu kodu na nowy komputer albo po zmianie serwera modeli pierwsze pytanie
brzmi „czy model w ogóle działa”, i lepiej usłyszeć odpowiedź, zanim ruszy pełny przebieg programu.
Trzy sprawdzenia: proste wywołanie, instrukcja systemowa razem z pytaniem oraz długa odpowiedź Markdown
według krótkiego szablonu (czy forma przetrwała i czy odpowiedź nie została ucięta). Każde wywołanie
pokazuje na ekranie linię z tokenami, `finish_reason` i czasem, na końcu jest linia z łącznym zużyciem,
wynik każdego sprawdzenia i podsumowanie OK/BŁĄD z podpowiedzią.
Nie jest testem jednostkowym - pytest go nie zbiera (nazwa nie zaczyna się od `test_`).
Warstwa: narzędzie diagnostyczne.

Uruchomienie (z katalogu głównego repo; to jedyny skrypt z opcjami, bo jest narzędziem, a nie programem):
    python -m tests.probe_llm --profile small
"""

import argparse
import os
import sys
import tempfile

from langchain_core.messages import HumanMessage, SystemMessage

import decodagents.config as _config
import decodagents.llm as _llm
import decodagents.progress as _progress


# --- LlmProbe ---

class LlmProbe:
    """Sprawdza jeden profil modelu z configu trzema wywołaniami i pokazuje wynik na ekranie.

    Po co: szybka odpowiedź, czy kod, config i serwer modeli współpracują, zanim zacznie się kosztowny
    przebieg. Diagnostyka używa tego samego `ModelClient` co program, więc sprawdza dokładnie tę drogę
    do modelu, którą pójdą agenci.

    Uwaga: `ModelClient` wywołuje model po nazwie agenta, więc diagnostyka dopisuje w swojej kopii
    configu agenta `probe` przypisanego do badanego profilu (plik `config.yaml` pozostaje bez zmian).
    Log wywołań idzie na ekran, a plik logu leży w katalogu tymczasowym, który znika po sprawdzeniach.
    Atrybutów (poza wynikiem `run()`) nie czytamy z zewnątrz.
    """

    def __init__(
        self,
        profile_name: str,
        config_path: str,
    ) -> None:
        self.profile_name = profile_name
        self.config_path = os.path.abspath(config_path)

        # Nazwa agenta, pod którą diagnostyka woła model (przypisana do badanego profilu)
        self.probe_agent_name = "probe"

        # Obiekty powstające w trakcie diagnostyki: ustawienia, badany profil, log i klient modelu
        self.config = None
        self.profile_dic = None
        self.run_log = None
        self.model_client = None

        # Wyniki sprawdzeń: lista trójek (nazwa sprawdzenia, czy się udało, opis wyniku)
        self.check_results_lst = []

        # Kod wyjścia: 0 - wszystkie sprawdzenia OK, 1 - błąd startu albo któreś sprawdzenie nie przeszło
        self.exit_code = 0

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> int:
        """Sprawdza profil modelu i zwraca kod wyjścia: 0 - wszystkie sprawdzenia OK, 1 - błąd.

        Po kolei wczytuje config, otwiera log w katalogu tymczasowym, tworzy klienta modelu badanego
        profilu, pokazuje nagłówek, wykonuje trzy sprawdzenia i zapisuje zużycie. Błąd startu (błąd
        w configu, nieznany profil, brak zmiennej środowiskowej z kluczem albo adresem) kończy
        diagnostykę jedną linią na ekranie błędów. Na końcu pokazuje wyniki i podsumowanie.
        """
        # Przygotowania, po których błąd startu kończy diagnostykę jedną linią.
        try:
            self._load_config()

            # Log w katalogu tymczasowym, który znika po sprawdzeniach (diagnostyka nie zostawia plików).
            with tempfile.TemporaryDirectory() as temporary_dir_path:
                self._open_log(temporary_dir_path)
                self._open_model_client()
                self._show_header()
                self._run_checks()
                self._write_usage()
        except (_config.ConfigError, _llm.LlmError) as start_error:
            # Komunikat na ekranie błędów i zakończenie z kodem błędu.
            self._show_start_error(start_error)
            start_error_exit_code = self.exit_code
            return start_error_exit_code

        # Wyniki sprawdzeń i podsumowanie.
        self._show_results()

        exit_code = self.exit_code
        return exit_code

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_config(
        self,
    ) -> None:
        """Wczytuje i sprawdza plik configu; błąd w configu kończy się `ConfigError` z opisem miejsca błędu.

        Wypełnia: `config`. Czyta: `config_path`.
        """
        # Wczytanie pliku configu i sprawdzenie wszystkich jego wartości.
        self.config = _config.Config(self.config_path)
        self.config.run()

    def _open_log(
        self,
        temporary_dir_path: str,
    ) -> None:
        """Otwiera log w katalogu tymczasowym `temporary_dir_path`: linie wywołań na ekranie, plik w katalogu, który zniknie.

        Wypełnia: `run_log`.
        """
        # Log z liniami na ekranie; jego pliki powstają w katalogu tymczasowym.
        self.run_log = _progress.RunLog(temporary_dir_path)

    def _open_model_client(
        self,
    ) -> None:
        """Dopisuje agenta `probe` do badanego profilu, tworzy klienta modelu i prosi o klienta tego profilu.

        Prośba o klienta od razu sprawdza profil: nieznany profil i brak zmiennej środowiskowej z kluczem
        albo adresem kończą się `LlmError` z jednym czytelnym komunikatem, zamiast trzech takich samych
        błędów w trzech sprawdzeniach.
        Wypełnia: `model_client`, `profile_dic`. Zmienia: `config` (agent `probe`). Czyta: `profile_name`, `run_log`.
        """
        # Nieznany profil to błąd startu z listą profili z configu (`ModelClient` już tego nie sprawdza).
        profile_names_lst = list(self.config.llm_profiles_dic)
        if self.profile_name not in profile_names_lst:
            raise _llm.LlmError(
                f"Profil modelu '{self.profile_name}' nie istnieje w llm.profiles w config.yaml. "
                f"Profile w configu: {', '.join(profile_names_lst)}."
            )

        # Agent `probe` przypisany do badanego profilu (zmiana tylko w tej kopii configu, w pamięci).
        self.config.llm_agents_dic[self.probe_agent_name] = self.profile_name

        # Klient modelu i prośba o model badanego profilu (sprawdza profil i zmienne środowiskowe).
        self.model_client = _llm.ModelClient(self.config, self.run_log)
        self.model_client.for_profile(self.profile_name)

        # Ustawienia badanego profilu do pokazania w nagłówku i w podpowiedzi.
        self.profile_dic = self.config.llm_profiles_dic[self.profile_name]

    def _show_header(
        self,
    ) -> None:
        """Pokazuje na ekranie, który profil i model jest sprawdzany, oraz z jakich zmiennych środowiskowych idą klucz i adres.

        Wartości klucza i adresu nie są pokazywane, tylko nazwy zmiennych. Czyta: `profile_name`, `profile_dic`.
        """
        # Pola profilu: nazwa modelu i nazwy zmiennych środowiskowych.
        model_name = self.profile_dic["model"]
        api_key_env = self.profile_dic["api_key_env"]
        base_url_env = self.profile_dic["base_url_env"]

        # Linia nagłówka.
        print(
            f"Diagnostyka profilu '{self.profile_name}': model {model_name}, klucz z {api_key_env}, adres z {base_url_env}",
            flush=True,
        )

    def _run_checks(
        self,
    ) -> None:
        """Wykonuje trzy sprawdzenia modelu i zapisuje wynik każdego jako trójkę (nazwa, czy OK, opis).

        Błąd wywołania modelu (`LlmError`) w jednym sprawdzeniu zapisuje się jako jego niepowodzenie z treścią
        błędu i nie przerywa pozostałych sprawdzeń.
        Wypełnia: `check_results_lst`.
        """
        # Sprawdzenia w kolejności wykonania: nazwa pokazywana w wynikach i metoda sprawdzająca.
        checks_lst = [
            ("proste wywołanie", self._check_simple),
            ("system + user", self._check_system),
            ("długi Markdown według szablonu", self._check_markdown),
        ]

        # Każde sprawdzenie jest wykonywane osobno, żeby błąd jednego nie ukrył wyniku pozostałych.
        for check_name, check_method in checks_lst:
            # Wynik sprawdzenia albo, gdy model zgłosił błąd, niepowodzenie z treścią błędu.
            try:
                check_ok, check_detail = check_method()
            except _llm.LlmError as llm_error:
                check_ok = False
                check_detail = str(llm_error)

            # Zapis wyniku tego sprawdzenia.
            check_result = (check_name, check_ok, check_detail)
            self.check_results_lst.append(check_result)

    def _check_simple(
        self,
    ) -> tuple[bool, str]:
        """Sprawdza, czy model odpowiada na najprostsze pytanie `Odpowiedz jednym słowem: OK`.

        Sprawdzenie udaje się, gdy model zwraca niepustą odpowiedź (pustą odpowiedź `ModelClient` odrzuca
        błędem). Błąd wywołania modelu przechodzi do `_run_checks`. Czyta: `model_client`, `probe_agent_name`.
        """
        # Pytanie jako jedna wiadomość użytkownika.
        question_message = HumanMessage(content="Odpowiedz jednym słowem: OK")
        messages_lst = [question_message]

        # Wywołanie modelu i opis odpowiedzi.
        response_text = self.model_client.invoke(self.probe_agent_name, messages_lst, "proste wywołanie")
        check_detail = f"odpowiedź: {self._shorten_text(response_text)}"

        # Wynik: każda niepusta odpowiedź jest sukcesem.
        check_ok = True
        check_result = (check_ok, check_detail)
        return check_result

    def _check_system(
        self,
    ) -> tuple[bool, str]:
        """Sprawdza, czy model przyjmuje instrukcję systemową razem z pytaniem i odpowiada na pytanie o stolicę Polski.

        Sprawdzenie udaje się, gdy odpowiedź zawiera rdzeń słowa „Warszawa” (`warszaw`, w dowolnej odmianie
        i wielkości liter). Błąd wywołania modelu przechodzi do `_run_checks`.
        Czyta: `model_client`, `probe_agent_name`.
        """
        # Instrukcja systemowa i pytanie.
        system_message = SystemMessage(content="Odpowiadasz wyłącznie po polsku, jednym krótkim zdaniem.")
        question_message = HumanMessage(content="Jakie miasto jest stolicą Polski?")
        messages_lst = [system_message, question_message]

        # Wywołanie modelu i opis odpowiedzi.
        response_text = self.model_client.invoke(self.probe_agent_name, messages_lst, "system + user")
        check_detail = f"odpowiedź: {self._shorten_text(response_text)}"

        # Sprawdzenie, czy odpowiedź zawiera rdzeń słowa „Warszawa”.
        check_ok = "warszaw" in response_text.lower()

        # Przy braku słowa opis podpowiada możliwą przyczynę.
        if not check_ok:
            check_detail += " - brak słowa „Warszawa”: model mógł zignorować instrukcję albo pytanie"

        # Wynik sprawdzenia.
        check_result = (check_ok, check_detail)
        return check_result

    def _check_markdown(
        self,
    ) -> tuple[bool, str]:
        """Sprawdza długą odpowiedź Markdown według krótkiego szablonu: nagłówki, liczbę pozycji listy i brak ucięcia.

        Model ma opisać wymyślony moduł robota według szablonu z sekcjami `Cel`, `Funkcje` i `Uwagi` i podać
        w sekcji `Funkcje` dokładnie 40 pozycji. Sprawdzenie udaje się, gdy nagłówki są dokładnie takie jak
        w szablonie, a pozycji jest co najmniej 40. Odpowiedź opakowana w blok kodu przechodzi, ale opis
        zawiera uwagę. Ucięcie odpowiedzi kończy się `LlmError`, który przechodzi do `_run_checks`.
        Czyta: `model_client`, `probe_agent_name`.
        """
        # Wymagania wobec odpowiedzi: liczba pozycji w sekcji Funkcje i nagłówki w kolejności szablonu.
        expected_entries = 40
        expected_headers_lst = ["# Raport testowy", "## Cel", "## Funkcje", "## Uwagi"]

        # Szablon pokazany modelowi.
        template_text = (
            "# Raport testowy\n\n## Cel\n<jedno zdanie>\n\n## Funkcje\n"
            "- `funkcja_1` - <opis w jednym zdaniu>\n- `funkcja_2` - <opis w jednym zdaniu>\n...\n\n"
            "## Uwagi\n<dwa zdania>"
        )

        # Instrukcja systemowa i polecenie z szablonem.
        system_message = SystemMessage(
            content="Piszesz dokumenty Markdown dokładnie według podanego szablonu, bez wstępu i komentarzy."
        )
        task_text = (
            f"Wymyśl moduł robota RPA, który przetwarza faktury, i opisz go według szablonu. "
            f"W sekcji Funkcje podaj dokładnie {expected_entries} pozycji.\n\n<szablon>\n{template_text}\n</szablon>"
        )
        task_message = HumanMessage(content=task_text)
        messages_lst = [system_message, task_message]

        # Wywołanie modelu i porównanie odpowiedzi z wymaganiami.
        response_text = self.model_client.invoke(self.probe_agent_name, messages_lst, "długi Markdown")
        problems_lst = self._find_markdown_problems(response_text, expected_headers_lst, expected_entries)

        # Opis: długość odpowiedzi i zgodność z szablonem albo lista rozbieżności.
        if problems_lst:
            form_description = "; ".join(problems_lst)
        else:
            form_description = "forma zgodna z szablonem"

        check_detail = f"{len(response_text)} znaków, {form_description}"

        # Odpowiedź opakowana w blok kodu nie jest błędem, ale warto o tym wiedzieć.
        if response_text.lstrip().startswith("```"):
            check_detail += " (uwaga: odpowiedź opakowana w blok kodu ```, do usunięcia przy kontroli formy)"

        # Wynik: sprawdzenie udaje się, gdy nie ma żadnych rozbieżności z szablonem.
        check_ok = not problems_lst
        check_result = (check_ok, check_detail)
        return check_result

    def _find_markdown_problems(
        self,
        response_text: str,
        expected_headers_lst: list,
        expected_entries: int,
    ) -> list:
        """Zwraca listę rozbieżności odpowiedzi z szablonem: inne nagłówki niż oczekiwane i za mało pozycji listy.

        Nagłówkiem jest każda linia zaczynająca się od `#`, a pozycją listy każda linia zaczynająca się
        od znaków `- ` i grawisa. Pusta lista oznacza, że odpowiedź jest zgodna z szablonem.
        """
        # Linie odpowiedzi bez białych znaków na brzegach tekstu.
        response_lines_lst = response_text.strip().splitlines()

        # Nagłówki i pozycje listy znalezione w odpowiedzi.
        found_headers_lst = [response_line.strip() for response_line in response_lines_lst if response_line.startswith("#")]
        entry_lines_lst = [response_line for response_line in response_lines_lst if response_line.startswith("- `")]
        problems_lst = []

        # Nagłówki muszą być dokładnie takie jak w szablonie i w tej samej kolejności.
        if found_headers_lst != expected_headers_lst:
            problems_lst.append(f"nagłówki: oczekiwano {expected_headers_lst}, są {found_headers_lst}")

        # Pozycji listy musi być co najmniej tyle, ile zażądano.
        entries_count = len(entry_lines_lst)
        if entries_count < expected_entries:
            problems_lst.append(f"pozycji listy: {entries_count}, oczekiwano {expected_entries}")

        return problems_lst

    def _shorten_text(
        self,
        response_text: str,
    ) -> str:
        """Zwraca odpowiedź w jednej linii i skróconą do 80 znaków (z trzema kropkami na końcu, gdy była dłuższa)."""
        # Odpowiedź w jednej linii: białe znaki, w tym końce linii, zamienione na pojedyncze spacje.
        one_line_text = " ".join(response_text.split())

        # Skrócenie do 80 znaków, jeśli odpowiedź jest dłuższa.
        max_chars = 80
        if len(one_line_text) > max_chars:
            shortened_text = one_line_text[: max_chars - 3] + "..."
        else:
            shortened_text = one_line_text

        return shortened_text

    def _write_usage(
        self,
    ) -> None:
        """Zapisuje zużycie modelu w trzech wywołaniach: linia z liczbą wywołań, tokenami i czasem na ekranie.

        Czyta: `run_log`.
        """
        # Linia z sumą zużycia (tabela zużycia trafia do katalogu tymczasowego i znika razem z nim).
        self.run_log.write_usage()

    def _show_start_error(
        self,
        start_error: Exception,
    ) -> None:
        """Pokazuje błąd startu jedną linią na ekranie błędów (bez tracebacku) i ustawia kod wyjścia 1.

        Zmienia: `exit_code`.
        """
        # Jedna linia z komunikatem błędu na ekranie błędów.
        print(f"BŁĄD: {start_error}", file=sys.stderr, flush=True)

        # Kod wyjścia oznaczający błąd.
        self.exit_code = 1

    def _show_results(
        self,
    ) -> None:
        """Pokazuje wynik każdego sprawdzenia i podsumowanie OK/BŁĄD; przy błędzie dodaje podpowiedź, co sprawdzić.

        Zmienia: `exit_code` (0, gdy wszystkie sprawdzenia przeszły, w przeciwnym razie 1).
        Czyta: `check_results_lst`, `profile_dic`.
        """
        # Nagłówek wyników.
        print("\nWyniki:")

        # Wynik każdego sprawdzenia i liczba sprawdzeń, które się udały.
        passed_count = 0
        for check_name, check_ok, check_detail in self.check_results_lst:
            # Etykieta wyniku i zliczenie udanych sprawdzeń.
            if check_ok:
                status_label = "OK"
                passed_count += 1
            else:
                status_label = "BŁĄD"

            # Wiersz z wynikiem tego sprawdzenia.
            print(f"  [{status_label}] {check_name}: {check_detail}")

        # Podsumowanie: przy wszystkich udanych sprawdzeniach OK, w przeciwnym razie BŁĄD z podpowiedzią.
        total_count = len(self.check_results_lst)
        if passed_count == total_count:
            print(f"\nPodsumowanie: OK ({passed_count}/{total_count})")
            self.exit_code = 0
        else:
            print(f"\nPodsumowanie: BŁĄD ({passed_count}/{total_count} OK)")
            print(self._build_hint())
            self.exit_code = 1

    def _build_hint(
        self,
    ) -> str:
        """Składa podpowiedź, co sprawdzić, gdy któreś sprawdzenie nie przeszło: zmienne środowiskowe, nazwa modelu, sieć i `max_tokens`.

        Czyta: `profile_dic`.
        """
        # Pola profilu, o których mówi podpowiedź.
        model_name = self.profile_dic["model"]
        api_key_env = self.profile_dic["api_key_env"]
        base_url_env = self.profile_dic["base_url_env"]

        # Złożenie podpowiedzi.
        hint_text = (
            f"Podpowiedź: sprawdź zmienne {api_key_env} i {base_url_env}, nazwę modelu '{model_name}' w profilu, "
            f"dostęp sieciowy do serwera modeli i max_tokens w params."
        )
        return hint_text


# Diagnostyka uruchamia się tylko jako skrypt, nie przy imporcie.
if __name__ == "__main__":
    # Domyślny plik configu: `config.yaml` w katalogu głównym repozytorium (nad katalogiem `tests`).
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_config_path = os.path.join(repo_dir, "config.yaml")

    # Opcje wiersza poleceń: badany profil i plik configu.
    argument_parser = argparse.ArgumentParser(
        prog="python -m tests.probe_llm",
        description="Diagnostyka modelu z profilu configu.",
    )
    argument_parser.add_argument("--profile", default="small", help="nazwa profilu z llm.profiles (domyślnie small)")
    argument_parser.add_argument("--config", default=default_config_path, help="plik konfiguracyjny")
    command_line_options = argument_parser.parse_args()

    # Diagnostyka wybranego profilu i zakończenie z jej kodem wyjścia.
    llm_probe = LlmProbe(command_line_options.profile, command_line_options.config)
    exit_code = llm_probe.run()
    sys.exit(exit_code)
