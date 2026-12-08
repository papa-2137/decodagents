"""Testy `decodagents/llm.py`: klienci modeli według profili i wywołanie modelu na udawanym modelu, bez sieci i kluczy."""

import types

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

import decodagents.llm as _llm
import decodagents.progress as _progress
import tests.fakes as _fakes


# --- Pomocnicze ---

def make_model_client(
    tmp_path,
    max_tokens: int | None = None,
) -> _llm.ModelClient:
    """Tworzy `ModelClient` z configiem z jednym profilem `small` (model `model-testowy`) przypisanym agentowi `planner`.

    Profil wskazuje zmienne środowiskowe `TEST_LLM_KEY` i `TEST_LLM_URL`; gdy podano `max_tokens`,
    trafia on do `params` profilu. Log przebiegu zapisuje w `tmp_path` i nie wypisuje niczego na ekran.
    """
    # Parametry modelu w profilu: na początku puste
    model_params_dic = {}

    # Gdy podano max_tokens, trafia do parametrów profilu
    if max_tokens is not None:
        model_params_dic["max_tokens"] = max_tokens

    # Profil testowy i przypisanie agenta `planner` do tego profilu
    small_profile_dic = {
        "provider": "openai_compatible",
        "model": "model-testowy",
        "api_key_env": "TEST_LLM_KEY",
        "base_url_env": "TEST_LLM_URL",
        "params": model_params_dic,
    }
    profiles_dic = {"small": small_profile_dic}
    agents_dic = {"planner": "small"}

    # Config udający wczytany: ModelClient czyta z niego tylko profile i przypisanie agentów
    config = types.SimpleNamespace(llm_profiles_dic=profiles_dic, llm_agents_dic=agents_dic)

    # Klient modelu z logiem w katalogu testu
    run_log = _progress.RunLog(str(tmp_path), show_on_screen=False)
    model_client = _llm.ModelClient(config, run_log)

    return model_client


def make_model_client_with_fake(
    tmp_path,
    fake_chat_model: _fakes.FakeChatModel,
) -> _llm.ModelClient:
    """Tworzy `ModelClient` z udawanym modelem w miejscu klienta profilu `small`, więc wywołania nie potrzebują sieci ani zmiennych środowiskowych."""
    # Klient modelu z podstawionym udawanym modelem w pamięci klientów
    model_client = make_model_client(tmp_path)
    model_client.models_dic["small"] = fake_chat_model

    return model_client


def make_fake_chat_model(
    *replies: object,
) -> _fakes.FakeChatModel:
    """Tworzy udawany model, który zwraca podane odpowiedzi po kolei (napis albo para `(tekst, finish_reason)`)."""
    # Odpowiedzi zebrane w listę i przekazane do modelu
    responses_lst = list(replies)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=responses_lst)

    return fake_chat_model


def set_environment(
    monkeypatch,
) -> None:
    """Ustawia testowe zmienne środowiskowe z kluczem i adresem modelu (do końca testu)."""
    # Klucz i adres, na które wskazuje profil testowy
    monkeypatch.setenv("TEST_LLM_KEY", "klucz-testowy")
    monkeypatch.setenv("TEST_LLM_URL", "http://localhost:9999/v1")


def make_messages() -> list:
    """Zwraca krótką rozmowę: instrukcja systemowa i pytanie."""
    # Dwie wiadomości: polecenie dla modelu i pytanie
    system_message = SystemMessage(content="Jesteś analitykiem.")
    question_message = HumanMessage(content="Opisz plik.")
    messages_lst = [system_message, question_message]

    return messages_lst


def invoke_planner(
    model_client: _llm.ModelClient,
) -> str:
    """Woła `invoke` agenta `planner` z krótką rozmową i celem `raport.py`, i zwraca tekst odpowiedzi."""
    # Wywołanie modelu agenta planner
    messages_lst = make_messages()
    response_text = model_client.invoke("planner", messages_lst, "raport.py")

    return response_text


def invoke_planner_expecting_error(
    model_client: _llm.ModelClient,
) -> str:
    """Woła `invoke` agenta `planner`, który ma rzucić `LlmError`, i zwraca treść tego błędu."""
    # Rozmowa do wysłania modelowi
    messages_lst = make_messages()

    # Wywołanie, które musi skończyć się LlmError
    with pytest.raises(_llm.LlmError) as raised_error:
        model_client.invoke("planner", messages_lst, "raport.py")

    # Treść błędu
    error_message = str(raised_error.value)

    return error_message


def read_log_lines(
    model_client: _llm.ModelClient,
) -> list:
    """Zwraca linie pliku `run_log.txt` danego klienta modelu jako listę napisów bez końców linii."""
    # Odczyt pliku logu klienta
    with open(model_client.run_log.log_file_path, encoding="utf-8") as log_file:
        log_lines_lst = log_file.read().splitlines()

    return log_lines_lst


# --- Klienci modeli ---

def test_for_profile_reads_environment_and_passes_params(
    tmp_path,
    monkeypatch,
) -> None:
    """Klient dostaje nazwę modelu z profilu, adres ze zmiennej środowiskowej i parametry z `params`."""
    # Zmienne środowiskowe i klient modelu z profilem, który ma max_tokens
    set_environment(monkeypatch)
    model_client = make_model_client(tmp_path, max_tokens=123)

    # Prośba o klienta profilu small
    chat_model = model_client.for_profile("small")

    # Ustawienia klienta pochodzą z profilu i ze zmiennych środowiskowych
    assert chat_model.model_name == "model-testowy"
    assert chat_model.openai_api_base == "http://localhost:9999/v1"
    assert chat_model.max_tokens == 123


def test_for_profile_passes_only_given_params(
    tmp_path,
    monkeypatch,
) -> None:
    """Parametr nieobecny w profilu nie jest ustawiany i zostaje domyślny dla klienta."""
    # Zmienne środowiskowe i klient modelu z profilem bez params
    set_environment(monkeypatch)
    model_client = make_model_client(tmp_path)

    # Prośba o klienta profilu small
    chat_model = model_client.for_profile("small")

    # max_tokens nie został ustawiony
    assert chat_model.max_tokens is None


def test_for_profile_returns_the_same_client_for_the_same_profile(
    tmp_path,
    monkeypatch,
) -> None:
    """Dwie prośby o ten sam profil dają ten sam obiekt, więc klient nie jest tworzony od nowa."""
    # Zmienne środowiskowe i klient modelu
    set_environment(monkeypatch)
    model_client = make_model_client(tmp_path)

    # Dwie prośby o klienta tego samego profilu
    first_chat_model = model_client.for_profile("small")
    second_chat_model = model_client.for_profile("small")

    # Obie prośby dostały jeden obiekt
    assert first_chat_model is second_chat_model


@pytest.mark.parametrize("missing_variable", ["TEST_LLM_KEY", "TEST_LLM_URL"])
def test_for_profile_reports_missing_environment_variable(
    tmp_path,
    monkeypatch,
    missing_variable,
) -> None:
    """Brak zmiennej środowiskowej z kluczem albo adresem kończy się błędem z nazwą zmiennej i profilu."""
    # Obie zmienne ustawione, a potem jedna usunięta
    set_environment(monkeypatch)
    monkeypatch.delenv(missing_variable)
    model_client = make_model_client(tmp_path)

    # Prośba o klienta, która musi się nie udać
    with pytest.raises(_llm.LlmError) as raised_error:
        model_client.for_profile("small")

    # Komunikat wskazuje brakującą zmienną i profil
    error_message = str(raised_error.value)
    assert missing_variable in error_message
    assert "small" in error_message


def test_for_profile_reports_unknown_profile(
    tmp_path,
) -> None:
    """Profil spoza `llm.profiles` kończy się błędem z nazwą profilu i listą profili z configu."""
    # Klient modelu z jednym profilem small
    model_client = make_model_client(tmp_path)

    # Prośba o nieistniejący profil
    with pytest.raises(_llm.LlmError) as raised_error:
        model_client.for_profile("giant")

    # Komunikat podaje nieznany profil i profile, które są w configu
    error_message = str(raised_error.value)
    assert "giant" in error_message
    assert "small" in error_message


def test_for_agent_uses_profile_assigned_to_agent(
    tmp_path,
    monkeypatch,
) -> None:
    """Agent dostaje klienta modelu z profilu przypisanego mu w `llm.agents`."""
    # Zmienne środowiskowe i klient modelu
    set_environment(monkeypatch)
    model_client = make_model_client(tmp_path)

    # Prośba o klienta agenta planner
    chat_model = model_client.for_agent("planner")

    # To klient profilu small
    assert chat_model.model_name == "model-testowy"
    assert chat_model is model_client.for_profile("small")


def test_for_agent_reports_unknown_agent(
    tmp_path,
) -> None:
    """Agent spoza `llm.agents` kończy się błędem z jego nazwą i listą agentów z configu."""
    # Klient modelu z jednym agentem planner
    model_client = make_model_client(tmp_path)

    # Prośba o klienta nieznanego agenta
    with pytest.raises(_llm.LlmError) as raised_error:
        model_client.for_agent("analyst")

    # Komunikat podaje nieznanego agenta i agentów, którzy są w configu
    error_message = str(raised_error.value)
    assert "analyst" in error_message
    assert "planner" in error_message


# --- Wywołanie modelu ---

def test_invoke_returns_text_and_logs_call(
    tmp_path,
) -> None:
    """Poprawna odpowiedź wraca jako tekst, model dostaje wiadomości bez zmian, a log ma jedną linię z agentem, celem, próbą, tokenami i `finish_reason`."""
    # Udawany model z jedną poprawną odpowiedzią
    fake_chat_model = make_fake_chat_model("# Notatka\nTreść.")
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie modelu agenta planner
    response_text = invoke_planner(model_client)

    # Tekst odpowiedzi, jedno wywołanie modelu i wiadomości przekazane modelowi bez zmian
    sent_texts_lst = [message.content for message in fake_chat_model.last_messages_lst]
    assert response_text == "# Notatka\nTreść."
    assert fake_chat_model.calls_count == 1
    assert sent_texts_lst == ["Jesteś analitykiem.", "Opisz plik."]

    # Jedna linia logu z nazwą agenta jako etapem i opisem wywołania
    log_lines_lst = read_log_lines(model_client)
    first_log_line = log_lines_lst[0]
    assert len(log_lines_lst) == 1
    assert "planner: raport.py: model - próba 1" in first_log_line
    assert "finish_reason=stop" in first_log_line
    assert "tokeny wej./wyj." in first_log_line


def test_invoke_retries_empty_response_once(
    tmp_path,
) -> None:
    """Pusta odpowiedź jest ponawiana raz, a druga, poprawna odpowiedź wraca jako wynik."""
    # Udawany model, który najpierw zwraca sam biały tekst, a potem poprawną odpowiedź
    fake_chat_model = make_fake_chat_model("   ", "druga próba")
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie modelu agenta planner
    response_text = invoke_planner(model_client)

    # Wynik z drugiej próby i dwie linie logu
    log_lines_lst = read_log_lines(model_client)
    second_log_line = log_lines_lst[1]
    assert response_text == "druga próba"
    assert fake_chat_model.calls_count == 2
    assert "próba 2" in second_log_line


def test_invoke_reports_two_empty_responses(
    tmp_path,
) -> None:
    """Dwie puste odpowiedzi z rzędu kończą się błędem po dwóch wywołaniach modelu."""
    # Udawany model, który zawsze zwraca pustą odpowiedź
    fake_chat_model = make_fake_chat_model("")
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie, które musi się nie udać
    error_message = invoke_planner_expecting_error(model_client)

    # Błąd mówi o pustej odpowiedzi, model był wołany dwa razy, a log ma dwie linie
    log_lines_lst = read_log_lines(model_client)
    assert "pustą odpowiedź" in error_message
    assert fake_chat_model.calls_count == 2
    assert len(log_lines_lst) == 2


@pytest.mark.parametrize("finish_reason", ["length", "max_tokens"])
def test_invoke_reports_truncated_response_with_tail(
    tmp_path,
    finish_reason,
) -> None:
    """Odpowiedź ucięta na limicie kończy się błędem bez ponowienia, z końcówką tekstu i podpowiedzią o `max_tokens`."""
    # Udawany model, który zwraca odpowiedź ucięta z podanym powodem zakończenia
    truncated_reply = ("początek ... KONIEC_UCIETY", finish_reason)
    fake_chat_model = make_fake_chat_model(truncated_reply)
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie, które musi się nie udać
    error_message = invoke_planner_expecting_error(model_client)

    # Model wołany raz; błąd ma końcówkę odpowiedzi i podpowiedź, a log powód zakończenia
    log_lines_lst = read_log_lines(model_client)
    first_log_line = log_lines_lst[0]
    assert fake_chat_model.calls_count == 1
    assert "KONIEC_UCIETY" in error_message
    assert "max_tokens" in error_message
    assert f"finish_reason={finish_reason}" in first_log_line


def test_invoke_turns_library_error_into_llm_error(
    tmp_path,
) -> None:
    """Wyjątek biblioteki (np. brak połączenia) zamienia się w `LlmError` z nazwą typu i treścią, a log ma linię o błędzie."""

    # Funkcja symulująca błąd połączenia przy każdym wywołaniu modelu
    def fail_with_connection_error(
        messages: list,
    ) -> str:
        """Rzuca błąd połączenia zamiast zwracać odpowiedź."""
        raise ConnectionError("odmowa połączenia")

    # Udawany model, który zawsze rzuca błąd połączenia
    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie, które musi się nie udać
    error_message = invoke_planner_expecting_error(model_client)

    # Błąd i log zawierają typ wyjątku i jego treść
    log_lines_lst = read_log_lines(model_client)
    first_log_line = log_lines_lst[0]
    assert "ConnectionError" in error_message
    assert "odmowa połączenia" in error_message
    assert "błąd ConnectionError" in first_log_line


# --- Zużycie ---

def test_invoke_records_usage_of_every_response(
    tmp_path,
) -> None:
    """Każda odpowiedź modelu, także pusta przed ponowieniem, jest doliczana do zużycia pod nazwą agenta i modelu z profilu."""
    # Udawany model, który najpierw zwraca pustą odpowiedź, a potem odpowiedź o 400 znakach, czyli 100 tokenach wyjścia
    fake_chat_model = make_fake_chat_model("", "x" * 400)
    model_client = make_model_client_with_fake(tmp_path, fake_chat_model)

    # Wywołanie modelu agenta planner
    invoke_planner(model_client)

    # Dwa zapisane wywołania: pusta odpowiedź (0 tokenów wyjścia) i właściwa (100 tokenów wyjścia)
    usage_calls_lst = model_client.run_log.usage_calls_lst
    empty_call_dic = usage_calls_lst[0]
    final_call_dic = usage_calls_lst[1]
    empty_output_tokens = empty_call_dic["output_tokens"]
    assert len(usage_calls_lst) == 2
    assert empty_output_tokens == 0

    # Właściwe wywołanie ma agenta, model z profilu, rozmiar promptu i tokeny
    final_agent_name = final_call_dic["agent_name"]
    final_model_name = final_call_dic["model_name"]
    final_prompt_chars = final_call_dic["prompt_chars"]
    final_input_tokens = final_call_dic["input_tokens"]
    final_output_tokens = final_call_dic["output_tokens"]
    expected_prompt_chars = len("Jesteś analitykiem.") + len("Opisz plik.")
    assert final_agent_name == "planner"
    assert final_model_name == "model-testowy"
    assert final_prompt_chars == expected_prompt_chars
    assert final_input_tokens == expected_prompt_chars // 4
    assert final_output_tokens == 100
