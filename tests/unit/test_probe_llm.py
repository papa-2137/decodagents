"""Testy diagnostyki modelu (`tests/probe_llm.py`): sprawdzenia na udawanym modelu oraz uruchomienie jako skrypt."""

import os
import subprocess
import sys

import decodagents.config as _config
import decodagents.llm as _llm
import tests.fakes as _fakes
import tests.probe_llm as _probe


# --- Pomocnicze ---

def make_probe() -> _probe.LlmProbe:
    """Tworzy `LlmProbe` na configu repozytorium i pierwszym profilu z tego configu."""
    # Config repozytorium i nazwa jego pierwszego profilu (nazwy profili może zmienić użytkownik)
    repo_config_path = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")
    config = _config.Config(repo_config_path)
    config.run()
    profile_names_lst = list(config.llm_profiles_dic)
    first_profile_name = profile_names_lst[0]

    # Diagnostyka tego profilu
    llm_probe = _probe.LlmProbe(first_profile_name, repo_config_path)

    return llm_probe


def use_fake_model(
    monkeypatch,
    fake_chat_model: _fakes.FakeChatModel,
) -> None:
    """Podmienia `ModelClient.for_profile` tak, żeby każdy profil dawał `fake_chat_model` (do końca testu).

    Dzięki temu diagnostyka nie potrzebuje ani sieci, ani zmiennych środowiskowych z kluczem i adresem.
    """

    # Funkcja zastępująca `for_profile`: zawsze zwraca udawany model
    def return_fake_model(
        model_client: _llm.ModelClient,
        profile_name: str,
    ) -> _fakes.FakeChatModel:
        """Zwraca udawany model niezależnie od profilu."""
        return fake_chat_model

    # Podmiana metody na poziomie klasy
    monkeypatch.setattr(_llm.ModelClient, "for_profile", return_fake_model)


def make_answering_model(
    markdown_entries: int,
) -> _fakes.FakeChatModel:
    """Tworzy udawany model, który odpowiada poprawnie na trzy pytania diagnostyki, a w Markdown daje `markdown_entries` pozycji."""

    # Funkcja dobierająca odpowiedź do pytania z ostatniej wiadomości
    def answer_question(
        messages: list,
    ) -> str:
        """Zwraca odpowiedź pasującą do pytania: proste, o stolicę albo długi Markdown."""
        question_text = messages[-1].text

        # Proste pytanie: jedno słowo
        if "jednym słowem" in question_text:
            answer_text = "OK"

        # Pytanie o stolicę Polski
        elif "stolicą" in question_text:
            answer_text = "Stolicą Polski jest Warszawa."

        # Pozostałe pytanie to długi Markdown według szablonu
        else:
            answer_text = make_markdown(markdown_entries)

        return answer_text

    fake_chat_model = _fakes.FakeChatModel(respond_function=answer_question)

    return fake_chat_model


def make_markdown(
    entries: int,
) -> str:
    """Zwraca odpowiedź Markdown zgodną z szablonem diagnostyki, z podaną liczbą pozycji w sekcji Funkcje."""
    # Nagłówek, sekcja Cel i początek sekcji Funkcje
    markdown_lines_lst = ["# Raport testowy", "", "## Cel", "Robot przetwarza faktury.", "", "## Funkcje"]

    # Pozycje listy funkcji
    entry_lines_lst = [f"- `funkcja_{entry_number}` - robi krok {entry_number}." for entry_number in range(1, entries + 1)]
    markdown_lines_lst += entry_lines_lst

    # Sekcja Uwagi
    closing_lines_lst = ["", "## Uwagi", "Brak uwag. Koniec."]
    markdown_lines_lst += closing_lines_lst
    markdown_text = "\n".join(markdown_lines_lst)

    return markdown_text


def capture_printed_lines(
    monkeypatch,
) -> tuple[list, list]:
    """Podmienia `print` na funkcję zbierającą wypisane linie i zwraca dwie listy: linie z ekranu i linie z ekranu błędów.

    Podmiana trwa do końca testu. Zastępuje `capsys`, bo wystarcza do sprawdzenia, co i na który ekran trafia.
    """
    # Listy na linie wypisane na ekran i na ekran błędów w czasie testu
    screen_lines_lst = []
    error_lines_lst = []

    # Funkcja zastępująca `print`: odkłada linię na liście ekranu błędów albo ekranu, zależnie od `file`
    def collect_printed_line(printed_line, file=None, flush=False):
        # Linia dla ekranu błędów trafia na jedną listę, każda inna na drugą
        if file is sys.stderr:
            error_lines_lst.append(printed_line)
        else:
            screen_lines_lst.append(printed_line)

    # Podmiana `print` na tę funkcję
    monkeypatch.setattr("builtins.print", collect_printed_line)

    return screen_lines_lst, error_lines_lst


# --- Sprawdzenia ---

def test_all_checks_pass_on_correct_answers(
    monkeypatch,
) -> None:
    """Poprawne odpowiedzi dają trzy sprawdzenia OK, kod 0, trzy linie wywołań i linię zużycia na ekranie."""
    # Udawany model odpowiadający poprawnie (40 pozycji) i podsłuch ekranu
    fake_chat_model = make_answering_model(40)
    use_fake_model(monkeypatch, fake_chat_model)
    screen_lines_lst, error_lines_lst = capture_printed_lines(monkeypatch)

    # Diagnostyka profilu
    llm_probe = make_probe()
    exit_code = llm_probe.run()

    # Kod 0, trzy wywołania modelu i brak błędów na ekranie błędów
    screen_text = "\n".join(screen_lines_lst)
    assert exit_code == 0
    assert fake_chat_model.calls_count == 3
    assert error_lines_lst == []

    # Na ekranie: linie wywołań agenta probe, linia zużycia, wyniki i podsumowanie
    assert screen_text.count("probe: ") == 3
    assert "podsumowanie: wywołania modelu: 3" in screen_text
    assert "[OK] długi Markdown według szablonu" in screen_text
    assert "Podsumowanie: OK (3/3)" in screen_text


def test_too_few_entries_fail_markdown_check(
    monkeypatch,
) -> None:
    """Za mało pozycji w liście daje błąd sprawdzenia formy z liczbą pozycji, kod 1 i podpowiedź."""
    # Udawany model, który w Markdown daje tylko 12 pozycji
    fake_chat_model = make_answering_model(12)
    use_fake_model(monkeypatch, fake_chat_model)
    screen_lines_lst, error_lines_lst = capture_printed_lines(monkeypatch)

    # Diagnostyka profilu
    llm_probe = make_probe()
    exit_code = llm_probe.run()

    # Kod 1, a na ekranie błąd sprawdzenia Markdown z liczbą pozycji, podsumowanie i podpowiedź
    screen_text = "\n".join(screen_lines_lst)
    assert exit_code == 1
    assert "[BŁĄD] długi Markdown według szablonu" in screen_text
    assert "pozycji listy: 12" in screen_text
    assert "Podsumowanie: BŁĄD (2/3 OK)" in screen_text
    assert "Podpowiedź: sprawdź zmienne" in screen_text


def test_wrong_answer_about_capital_fails_system_check(
    monkeypatch,
) -> None:
    """Odpowiedź bez słowa „Warszawa” daje błąd sprawdzenia z instrukcją systemową."""
    # Udawany model, który odpowiada tylko na proste pytanie, a na pozostałe podaje inne miasto
    wrong_answers_lst = ["OK", "Stolicą jest Kraków.", "# Raport testowy"]
    fake_chat_model = _fakes.FakeChatModel(responses_lst=wrong_answers_lst)
    use_fake_model(monkeypatch, fake_chat_model)
    screen_lines_lst, error_lines_lst = capture_printed_lines(monkeypatch)

    # Diagnostyka profilu
    llm_probe = make_probe()
    exit_code = llm_probe.run()

    # Kod 1, a na ekranie błąd sprawdzenia z opisem przyczyny
    screen_text = "\n".join(screen_lines_lst)
    assert exit_code == 1
    assert "[BŁĄD] system + user" in screen_text
    assert "brak słowa „Warszawa”" in screen_text


def test_model_error_does_not_stop_other_checks(
    monkeypatch,
) -> None:
    """Ucięta odpowiedź w każdym sprawdzeniu daje trzy błędy z podpowiedzią o `max_tokens`, a nie przerwanie diagnostyki."""
    # Udawany model, który zawsze zwraca odpowiedź ucięta na limicie
    truncated_reply = ("ucięte", "length")
    truncated_replies_lst = [truncated_reply]
    fake_chat_model = _fakes.FakeChatModel(responses_lst=truncated_replies_lst)
    use_fake_model(monkeypatch, fake_chat_model)
    screen_lines_lst, error_lines_lst = capture_printed_lines(monkeypatch)

    # Diagnostyka profilu
    llm_probe = make_probe()
    exit_code = llm_probe.run()

    # Kod 1, wszystkie trzy sprawdzenia wykonane i każde z błędem o max_tokens
    screen_text = "\n".join(screen_lines_lst)
    assert exit_code == 1
    assert fake_chat_model.calls_count == 3
    assert screen_text.count("[BŁĄD]") == 3
    assert "max_tokens" in screen_text
    assert "Podsumowanie: BŁĄD (0/3 OK)" in screen_text


def test_unknown_profile_is_reported_in_one_line(
    monkeypatch,
) -> None:
    """Nieznany profil kończy diagnostykę kodem 1 i jedną linią na ekranie błędów, bez wyników sprawdzeń."""
    # Diagnostyka profilu, którego nie ma w configu, i podsłuch ekranu
    screen_lines_lst, error_lines_lst = capture_printed_lines(monkeypatch)
    repo_config_path = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")
    llm_probe = _probe.LlmProbe("nie_ma_takiego", repo_config_path)
    exit_code = llm_probe.run()

    # Kod 1, jedna linia błędu z nazwą profilu i nic poza tym na ekranie
    assert exit_code == 1
    assert len(error_lines_lst) == 1
    assert error_lines_lst[0].startswith("BŁĄD: Profil modelu 'nie_ma_takiego'")
    assert screen_lines_lst == []


# --- Uruchomienie jako skrypt ---

def test_script_reports_unknown_profile_in_one_line() -> None:
    """`python -m tests.probe_llm --profile <nieznany>` kończy się kodem 1 i jedną linią błędu bez tracebacku."""
    # Katalog główny repozytorium, z którego uruchamia się moduły przez `-m`, i środowisko z wyjściem w UTF-8
    repo_dir = os.path.join(os.path.dirname(__file__), "..", "..")
    child_environment = dict(os.environ, PYTHONIOENCODING="utf-8")

    # Polecenie: ten sam interpreter, moduł diagnostyki i nieistniejący profil
    command_lst = [sys.executable, "-m", "tests.probe_llm", "--profile", "nie_ma_takiego"]

    # Uruchomienie procesu z ograniczeniem czasu
    completed_process = subprocess.run(
        command_lst,
        cwd=repo_dir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=child_environment,
        timeout=60,
    )

    # Kod 1 i jedna linia błędu z nazwą profilu
    assert completed_process.returncode == 1
    assert "BŁĄD: Profil modelu 'nie_ma_takiego'" in completed_process.stderr
    assert "Traceback" not in completed_process.stderr
