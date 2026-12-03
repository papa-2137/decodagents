"""Testy dostępu do modeli (`decodagents/llm.py`) - na udawanym modelu, bez sieci i kluczy."""

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

import decodagents.llm as _llm
import decodagents.model as _model
import tests.fakes as _fakes


# --- Dane testowe ---

def _profile(
    params: dict | None = None,
) -> _model.LlmProfile:
    """Zwraca profil testowy wskazujący zmienne `TEST_LLM_KEY` i `TEST_LLM_URL`."""
    profile = _model.LlmProfile(
        name="small",
        provider="openai_compatible",
        model="model-testowy",
        api_key_env="TEST_LLM_KEY",
        base_url_env="TEST_LLM_URL",
        params=params or {},
    )
    return profile


def _config() -> _model.Config:
    """Zwraca config z jednym profilem przypisanym agentowi `planner`."""
    llm = _model.LlmConfig(
        profiles={"small": _profile()},
        agents={"planner": "small"},
        max_concurrency=1,
        form_fix_attempts=1,
    )
    config = _model.Config(config_dir=".", llm=llm, paths=_model.PathsConfig("p", "f", "k"), team=_model.TeamConfig("z"), scan=_model.ScanConfig([], []))
    return config


def _set_env(
    monkeypatch,
) -> None:
    """Ustawia testowe zmienne środowiskowe klucza i adresu modelu."""
    monkeypatch.setenv("TEST_LLM_KEY", "klucz-testowy")
    monkeypatch.setenv("TEST_LLM_URL", "http://localhost:9999/v1")


def _messages() -> list:
    """Zwraca krótką rozmowę: instrukcja systemowa i pytanie."""
    messages = [SystemMessage(content="Jesteś analitykiem."), HumanMessage(content="Opisz plik.")]
    return messages


def _invoke(
    model: _fakes.FakeChatModel,
) -> tuple[str, list[str]]:
    """Woła `invoke_text` na udawanym modelu i zwraca tekst oraz linie logu."""
    log_lines = []
    text = _llm.invoke_text(model, _messages(), log_lines.append, "raport.py")
    return text, log_lines


def _invoke_error(
    model: _fakes.FakeChatModel,
) -> tuple[str, list[str]]:
    """Woła `invoke_text`, który ma rzucić `LlmError`, i zwraca treść błędu oraz linie logu."""
    log_lines = []
    with pytest.raises(_llm.LlmError) as error:
        _llm.invoke_text(model, _messages(), log_lines.append, "raport.py")
    return str(error.value), log_lines


# --- Tworzenie modeli ---

def test_make_model_reads_environment_and_passes_params(
    monkeypatch,
) -> None:
    """Model dostaje nazwę z profilu, adres ze zmiennej środowiskowej i parametry z `params`."""
    _set_env(monkeypatch)

    model = _llm.make_model(_profile({"max_tokens": 123}))

    assert model.model_name == "model-testowy"
    assert model.openai_api_base == "http://localhost:9999/v1"
    assert model.max_tokens == 123


def test_make_model_passes_only_given_params(
    monkeypatch,
) -> None:
    """Parametr nieobecny w profilu nie jest ustawiany (zostaje domyślny klienta)."""
    _set_env(monkeypatch)

    model = _llm.make_model(_profile())

    assert model.max_tokens is None


@pytest.mark.parametrize("missing", ["TEST_LLM_KEY", "TEST_LLM_URL"])
def test_missing_environment_variable_is_reported(
    monkeypatch,
    missing,
) -> None:
    """Brak zmiennej środowiskowej daje błąd z jej nazwą i nazwą profilu."""
    _set_env(monkeypatch)
    monkeypatch.delenv(missing)

    with pytest.raises(_llm.LlmError) as error:
        _llm.make_model(_profile())

    assert missing in str(error.value)
    assert "small" in str(error.value)


def test_model_for_agent_uses_assigned_profile(
    monkeypatch,
) -> None:
    """Agent dostaje model z profilu przypisanego mu w configu."""
    _set_env(monkeypatch)

    model = _llm.model_for_agent(_config(), "planner")

    assert model.model_name == "model-testowy"


def test_model_for_unknown_agent_is_reported() -> None:
    """Agent bez przypisanego profilu daje błąd z listą agentów z configu."""
    with pytest.raises(_llm.LlmError) as error:
        _llm.model_for_agent(_config(), "analyst")

    assert "analyst" in str(error.value)
    assert "planner" in str(error.value)


# --- Wywołanie ---

def test_invoke_text_returns_text_and_logs_call() -> None:
    """Poprawna odpowiedź wraca jako tekst, a log ma jedną linię z celem, tokenami i `finish_reason`."""
    model = _fakes.FakeChatModel(responses=["# Notatka\nTreść."])

    text, log_lines = _invoke(model)

    assert text == "# Notatka\nTreść."
    assert model.calls == 1
    assert len(log_lines) == 1
    assert "raport.py" in log_lines[0]
    assert "próba 1" in log_lines[0]
    assert "finish_reason=stop" in log_lines[0]
    assert "tokeny wej./wyj." in log_lines[0]


def test_invoke_text_sends_messages_unchanged() -> None:
    """Model dostaje dokładnie te wiadomości, które podał wołający."""
    model = _fakes.FakeChatModel(responses=["ok"])

    _invoke(model)

    assert [message.content for message in model.last_messages] == ["Jesteś analitykiem.", "Opisz plik."]


def test_empty_response_is_retried_once() -> None:
    """Pusta odpowiedź jest ponawiana raz; druga, poprawna, wraca jako wynik."""
    model = _fakes.FakeChatModel(responses=["   ", "druga próba"])

    text, log_lines = _invoke(model)

    assert text == "druga próba"
    assert model.calls == 2
    assert "próba 2" in log_lines[1]


def test_two_empty_responses_give_error() -> None:
    """Dwie puste odpowiedzi z rzędu dają błąd po dwóch wywołaniach."""
    model = _fakes.FakeChatModel(responses=[""])

    message, log_lines = _invoke_error(model)

    assert "pustą odpowiedź" in message
    assert model.calls == 2
    assert len(log_lines) == 2


@pytest.mark.parametrize("finish_reason", ["length", "max_tokens"])
def test_truncated_response_gives_error_with_tail(
    finish_reason,
) -> None:
    """Odpowiedź ucięta na limicie daje błąd bez ponowienia, z końcówką tekstu i podpowiedzią."""
    model = _fakes.FakeChatModel(responses=[_fakes.FakeResponse("początek ... KONIEC_UCIETY", finish_reason)])

    message, log_lines = _invoke_error(model)

    assert model.calls == 1
    assert "KONIEC_UCIETY" in message
    assert "max_tokens" in message
    assert f"finish_reason={finish_reason}" in log_lines[0]


def test_library_error_becomes_llm_error() -> None:
    """Wyjątek biblioteki (np. brak połączenia) zamienia się w `LlmError` z typem i treścią."""

    def _fail(
        messages: list,
    ) -> str:
        """Symuluje błąd połączenia."""
        raise ConnectionError("odmowa połączenia")

    model = _fakes.FakeChatModel(respond=_fail)

    message, log_lines = _invoke_error(model)

    assert "ConnectionError" in message
    assert "odmowa połączenia" in message
    assert "błąd ConnectionError" in log_lines[0]


# --- Zużycie ---

def test_invoke_text_records_usage_of_every_response() -> None:
    """Każda odpowiedź modelu (także pusta przed ponowieniem) jest doliczana do zużycia."""
    model = _fakes.FakeChatModel(responses=["", "x" * 400])
    usage = _model.UsageStats(model="model-testowy")

    _llm.invoke_text(model, _messages(), [].append, "raport.py", usage)

    assert usage.calls == 2
    assert usage.output_tokens == 100
    assert usage.largest_prompt_chars == len("Jesteś analitykiem.") + len("Opisz plik.")

