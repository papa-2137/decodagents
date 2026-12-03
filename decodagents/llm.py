"""Dostęp do modeli: tworzenie klienta i jedno wspólne wywołanie dla wszystkich agentów.

Istnieje, żeby wiedza o bibliotece modeli była w jednym miejscu (reguła 6 w `AGENTS.md`):
tylko ten moduł importuje `langchain_openai`. Model działa w protokole OpenAI z `base_url`,
więc ten sam kod obsługuje Kwadrat i miasto - różnią się tylko wartości w profilu configu.
Każde wywołanie kończy się tekstem albo czytelnym błędem (ucięta odpowiedź, pusta odpowiedź,
błąd połączenia), a do logu trafia linia z rozmiarem promptu, tokenami, `finish_reason` i czasem.
Warstwa: rdzeń, używany przez agentów i diagnostykę modelu.
"""

import os
import time
from collections.abc import Callable

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI

import decodagents.model as _model
import decodagents.progress as _progress


# --- Błędy ---

class LlmError(Exception):
    """Błąd dostępu do modelu z komunikatem dla użytkownika.

    Po co: agent i `main.py` dostają jeden typ błędu z gotową podpowiedzią (brak zmiennej
    środowiskowej, ucięta odpowiedź, błąd połączenia), zamiast wyjątków biblioteki.
    """


# --- Tworzenie modeli ---

def _read_env(
    name: str,
    profile: _model.LlmProfile,
) -> str:
    """Zwraca wartość zmiennej środowiskowej; brak albo pusta wartość daje `LlmError`."""
    value = os.getenv(name, "")
    if not value:
        raise LlmError(
            f"Brak zmiennej środowiskowej {name} (profil modelu '{profile.name}'). "
            f"Ustaw ją w systemie albo zmień nazwę zmiennej w config.yaml."
        )
    return value


def make_model(
    profile: _model.LlmProfile,
) -> BaseChatModel:
    """Tworzy klienta modelu w protokole OpenAI według profilu z configu.

    Klucz i adres bierze ze zmiennych środowiskowych o nazwach z profilu; do klienta
    przekazuje tylko te parametry, które są podane w `params`.

    Po co: jedyne miejsce, w którym powstaje klient modelu - agenci nie wiedzą, jaki to model
    ani gdzie stoi.

    Uwaga: wartości klucza i adresu nie są nigdzie zapisywane ani logowane.
    """
    api_key = _read_env(profile.api_key_env, profile)
    base_url = _read_env(profile.base_url_env, profile)
    model = ChatOpenAI(model=profile.model, api_key=api_key, base_url=base_url, **profile.params)
    return model


def model_for_agent(
    config: _model.Config,
    agent: str,
) -> BaseChatModel:
    """Tworzy klienta modelu z profilu przypisanego agentowi w `llm.agents`.

    Po co: agent prosi o „swój” model po nazwie, a wybór modelu zostaje w configu.
    """
    if agent not in config.llm.agents:
        raise LlmError(
            f"Agent '{agent}' nie ma przypisanego profilu w llm.agents w config.yaml. "
            f"Agenci w configu: {', '.join(config.llm.agents)}."
        )
    profile = config.llm.profiles[config.llm.agents[agent]]
    model = make_model(profile)
    return model


# --- Wywołanie ---

def _message_text(
    message: BaseMessage,
) -> str:
    """Zwraca tekst wiadomości - także gdy treść jest listą fragmentów."""
    content = message.content
    if isinstance(content, str):
        text = content
    else:
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
        text = "".join(parts)
    return text


def _call_line(
    target: str,
    prompt_chars: int,
    tokens: dict,
    finish_reason: str,
    attempt: int,
    seconds: float,
) -> str:
    """Składa linię logu o jednym wywołaniu modelu."""
    tokens_in = tokens.get("input_tokens", "?")
    tokens_out = tokens.get("output_tokens", "?")
    line = (
        f"{target}: model - próba {attempt}, prompt {prompt_chars} zn., "
        f"tokeny wej./wyj. {tokens_in}/{tokens_out}, finish_reason={finish_reason}, {seconds:.1f} s"
    )
    return line


def _truncated_error(
    target: str,
    text: str,
    tokens: dict,
    finish_reason: str,
) -> LlmError:
    """Zwraca błąd uciętej odpowiedzi z końcówką tekstu i podpowiedzią."""
    tail = text[-300:]
    error = LlmError(
        f"{target}: odpowiedź modelu ucięta na limicie (finish_reason={finish_reason}, "
        f"tokeny wyjścia: {tokens.get('output_tokens', '?')}). Zwiększ max_tokens w profilu modelu "
        f"w config.yaml albo zmniejsz zadanie. Końcówka odpowiedzi: ...{tail}"
    )
    return error


def invoke_text(
    model: BaseChatModel,
    messages: list[BaseMessage],
    log: Callable[[str], None],
    target: str,
    usage: _model.UsageStats | None = None,
) -> str:
    """Wywołuje model i zwraca tekst odpowiedzi albo rzuca `LlmError` z czytelnym opisem.

    Pusta odpowiedź - jedno ponowienie. Odpowiedź ucięta na limicie tokenów - błąd
    z końcówką odpowiedzi i podpowiedzią o `max_tokens`. Błąd biblioteki (połączenie,
    klucz) - `LlmError` z typem i treścią. Każda próba to jedna linia w `log`.

    Po co: wszyscy agenci wołają model jednakowo i nie muszą znać `finish_reason`, tokenów
    ani wyjątków biblioteki; log pozwala zdiagnozować każde wywołanie po fakcie.

    Uwaga: `target` to krótki opis celu wywołania (np. ścieżka analizowanego pliku);
    nazwę agenta dokłada funkcja `log` (etap w logu przebiegu). Gdy podano `usage`, każda
    odpowiedź modelu (także pusta i ucięta) jest doliczana do zużycia agenta.
    """
    prompt_chars = sum(len(_message_text(message)) for message in messages)
    finish_reason = "brak"
    for attempt in (1, 2):
        started = time.monotonic()
        try:
            response = model.invoke(messages)
        except Exception as error:
            log(f"{target}: model - próba {attempt}, błąd {type(error).__name__}: {error}")
            raise LlmError(f"{target}: błąd wywołania modelu - {type(error).__name__}: {error}") from error
        text = _message_text(response)
        finish_reason = str(response.response_metadata.get("finish_reason", "brak"))
        tokens = dict(response.usage_metadata or {})
        seconds = time.monotonic() - started
        log(_call_line(target, prompt_chars, tokens, finish_reason, attempt, seconds))
        if usage is not None:
            _progress.record_call(
                usage, prompt_chars, tokens.get("input_tokens", 0), tokens.get("output_tokens", 0), seconds
            )
        if finish_reason in ("length", "max_tokens"):
            raise _truncated_error(target, text, tokens, finish_reason)
        if text.strip():
            return text
    raise LlmError(f"{target}: model dwa razy zwrócił pustą odpowiedź (finish_reason={finish_reason}).")
