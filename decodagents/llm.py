"""Dostęp do modeli: klienci modeli według profili z configu i jedno wspólne wywołanie dla wszystkich agentów.

Istnieje, żeby wiedza o bibliotece modeli była w jednym miejscu: tylko ten moduł importuje `ChatOpenAI`
(reguła 7 w `AGENTS.md`), a agent prosi o odpowiedź po swojej nazwie i nie wie, jaki to model ani gdzie
stoi. Model działa w protokole OpenAI z adresem z `base_url`, więc ten sam kod obsługuje każdy serwer
zgodny z OpenAI - różnią się tylko wartości w profilu configu. Każde wywołanie kończy się tekstem albo
czytelnym błędem (ucięta odpowiedź, pusta odpowiedź, błąd połączenia). Do logu przebiegu trafia linia
z rozmiarem promptu, tokenami, `finish_reason` i czasem, a tokeny i czas trafiają też do tabeli zużycia.
Warstwa: rdzeń; używany przez agentów i diagnostykę modelu.
"""

import os
import threading
import time

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI

import decodagents.config as _config
import decodagents.progress as _progress


# --- Błąd ---

class LlmError(Exception):
    """Błąd dostępu do modelu, z komunikatem napisanym dla użytkownika programu.

    Po co: wołający dostaje jeden typ błędu z gotową podpowiedzią (brak zmiennej środowiskowej,
    ucięta odpowiedź, błąd połączenia) zamiast wyjątków biblioteki modeli.
    """


# --- ModelClient ---

class ModelClient:
    """Tworzy klientów modeli według profili z configu i wywołuje model w imieniu agenta.

    Po co: jedno miejsce, przez które agenci rozmawiają z modelem. Agent podaje swoją nazwę, wiadomości
    i krótki opis celu wywołania, a dostaje tekst odpowiedzi albo `LlmError` - nie zna profilu modelu,
    adresu serwera, `finish_reason`, liczenia tokenów ani wyjątków biblioteki.

    Uwaga: to klasa usługowa z kilkoma metodami publicznymi (`for_agent`, `for_profile`, `invoke`),
    więc nie ma `run()`. Konstruktor niczego nie czyta ze środowiska - zmienne z kluczem i adresem są
    czytane przy pierwszym użyciu profilu. Jeden obiekt jest wspólny dla wszystkich agentów i wątków:
    klient modelu powstaje raz na profil, a stan jednego wywołania żyje tylko w zmiennych lokalnych
    `invoke`, więc równoległe wywołania nie mieszają się ze sobą. Wartości klucza i adresu nie są
    nigdzie zapisywane ani logowane.
    """

    def __init__(
        self,
        config: _config.Config,
        run_log: _progress.RunLog,
    ) -> None:
        self.config = config
        self.run_log = run_log

        # Klienci modeli utworzeni do tej pory: nazwa profilu -> klient; jeden klient na profil, wspólny dla agentów
        self.models_dic = {}

        # Blokada, żeby wątki pracujące równolegle nie tworzyły klienta tego samego profilu dwa razy
        self.models_lock = threading.Lock()

    # --- Klienci modeli ---

    def for_agent(
        self,
        agent_name: str,
    ) -> BaseChatModel:
        """Zwraca klienta modelu z profilu przypisanego agentowi w `llm.agents` w configu.

        Po co: agent prosi o „swój” model po nazwie, a wybór modelu zostaje w configu.

        Uwaga: agent, którego nie ma w `llm.agents`, kończy się `LlmError` z listą agentów z configu.
        """
        # Nazwa profilu przypisanego agentowi i klient modelu tego profilu
        profile_name = self._find_profile_name(agent_name)
        chat_model = self.for_profile(profile_name)

        return chat_model

    def for_profile(
        self,
        profile_name: str,
    ) -> BaseChatModel:
        """Zwraca klienta modelu o profilu `profile_name`; przy pierwszym użyciu profilu tworzy go i zapamiętuje.

        Po co: jedyne miejsce, w którym powstaje klient modelu; kolejne prośby o ten sam profil dostają
        ten sam obiekt, więc połączenia z serwerem nie są otwierane od nowa przy każdym wywołaniu.

        Uwaga: profil, którego nie ma w `llm.profiles`, i brak zmiennej środowiskowej z kluczem albo
        adresem kończą się `LlmError`.
        """
        # Tworzenie i odczyt klienta pod blokadą, żeby dwa wątki nie utworzyły go jednocześnie
        with self.models_lock:
            # Pierwsze użycie profilu: tworzymy klienta i zapamiętujemy go pod nazwą profilu
            if profile_name not in self.models_dic:
                self.models_dic[profile_name] = self._create_model(profile_name)

            chat_model = self.models_dic[profile_name]

        return chat_model

    def _create_model(
        self,
        profile_name: str,
    ) -> BaseChatModel:
        """Tworzy klienta `ChatOpenAI` z profilu `profile_name`: model z profilu, klucz i adres ze zmiennych środowiskowych.

        Do klienta trafiają tylko te parametry, które są podane w `params` profilu.
        Czyta: `config` (profile modeli).
        """
        # Pola profilu: nazwa modelu, nazwy zmiennych środowiskowych i parametry modelu
        profile_dic = self._find_profile(profile_name)
        model_name = profile_dic["model"]
        api_key_env = profile_dic["api_key_env"]
        base_url_env = profile_dic["base_url_env"]
        model_params_dic = profile_dic["params"]

        # Wartości klucza i adresu ze zmiennych środowiskowych (brak zmiennej kończy się błędem z jej nazwą)
        api_key = self._read_environment_variable(api_key_env, profile_name)
        base_url = self._read_environment_variable(base_url_env, profile_name)

        # Klient modelu w protokole OpenAI z parametrami z profilu
        chat_model = ChatOpenAI(model=model_name, api_key=api_key, base_url=base_url, **model_params_dic)

        return chat_model

    def _read_environment_variable(
        self,
        variable_name: str,
        profile_name: str,
    ) -> str:
        """Zwraca wartość zmiennej środowiskowej `variable_name`; brak zmiennej albo pusta wartość kończy się `LlmError`.

        Komunikat błędu podaje nazwę zmiennej i nazwę profilu, w którym ją wskazano.
        """
        # Odczyt zmiennej; brak zmiennej traktujemy tak samo jak pustą wartość
        variable_value = os.getenv(variable_name, "")

        # Pusta wartość: błąd z nazwą zmiennej i profilu
        if not variable_value:
            raise LlmError(
                f"Brak zmiennej środowiskowej {variable_name} (profil modelu '{profile_name}'). "
                f"Ustaw ją w systemie albo zmień nazwę zmiennej w config.yaml."
            )

        return variable_value

    # --- Wywołanie modelu ---

    def invoke(
        self,
        agent_name: str,
        messages: list[BaseMessage],
        target: str,
    ) -> str:
        """Wywołuje model przypisany agentowi i zwraca tekst odpowiedzi albo rzuca `LlmError` z czytelnym opisem.

        Pusta odpowiedź (sam biały tekst) jest ponawiana jeden raz; druga pusta odpowiedź kończy się
        błędem. Odpowiedź ucięta na limicie tokenów (`finish_reason` równe `length` albo `max_tokens`)
        kończy się od razu, bez ponowienia, błędem z końcówką odpowiedzi i podpowiedzią o `max_tokens`.
        Wyjątek biblioteki (brak połączenia, zły klucz) kończy się błędem z nazwą jego typu i treścią.
        Każda próba to jedna linia w logu przebiegu, a każda odpowiedź modelu - także pusta i ucięta -
        jest doliczana do zużycia agenta.

        Po co: wszyscy agenci wołają model tak samo i nie muszą znać `finish_reason`, tokenów ani
        wyjątków biblioteki, a log pozwala zdiagnozować każde wywołanie po fakcie.

        Uwaga: `target` to krótki opis celu wywołania (np. ścieżka analizowanego pliku); trafia do linii
        logu i do komunikatów błędów, a nazwa agenta jest nazwą etapu w logu.
        """
        # Klient modelu agenta, nazwa tego modelu do tabeli zużycia i rozmiar promptu wspólny dla obu prób
        chat_model = self.for_agent(agent_name)
        model_name = self._read_model_name(agent_name)
        prompt_chars = self._count_prompt_chars(messages)

        # Limit prób (pierwsza i jedno ponowienie po pustej odpowiedzi) oraz powody ucięcia odpowiedzi zgłaszane przez serwer
        max_attempts = 2
        truncation_reasons_lst = ["length", "max_tokens"]
        finish_reason = "brak"

        # Kolejne próby, aż model zwróci niepusty tekst
        for attempt_number in range(1, max_attempts + 1):
            # Wywołanie modelu z pomiarem czasu (wyjątek biblioteki jest tu zamieniany na LlmError)
            started_at = time.monotonic()
            response = self._call_model(chat_model, messages, agent_name, target, attempt_number)
            call_seconds = time.monotonic() - started_at

            # Odczyt odpowiedzi: tekst, powód zakończenia i zużyte tokeny (serwer może ich nie podać)
            response_text = response.text
            response_metadata_dic = response.response_metadata
            finish_reason = str(response_metadata_dic.get("finish_reason", "brak"))
            tokens_dic = dict(response.usage_metadata or {})

            # Linia o wywołaniu w logu przebiegu
            self._write_call_line(agent_name, target, prompt_chars, attempt_number, finish_reason, tokens_dic, call_seconds)

            # Doliczenie odpowiedzi do zużycia agenta; brak informacji o tokenach liczymy jako zero
            input_tokens = tokens_dic.get("input_tokens", 0)
            output_tokens = tokens_dic.get("output_tokens", 0)
            self.run_log.record_usage(agent_name, model_name, prompt_chars, input_tokens, output_tokens, call_seconds)

            # Odpowiedź ucięta na limicie tokenów: błąd bez ponowienia, bo ponowienie skończyłoby się tak samo
            if finish_reason in truncation_reasons_lst:
                raise self._build_truncated_error(target, response_text, tokens_dic, finish_reason)

            # Niepusty tekst: to jest wynik wywołania
            if response_text.strip():
                return response_text

        # Wszystkie próby dały pustą odpowiedź
        empty_response_error = LlmError(
            f"{target}: model zwrócił pustą odpowiedź {max_attempts} razy z rzędu (finish_reason={finish_reason})."
        )
        raise empty_response_error

    def _read_model_name(
        self,
        agent_name: str,
    ) -> str:
        """Zwraca nazwę modelu z profilu przypisanego agentowi; trafia ona do tabeli zużycia.

        Czyta: `config` (profile modeli i przypisanie agentów).
        """
        # Profil agenta i nazwa modelu zapisana w tym profilu
        profile_name = self._find_profile_name(agent_name)
        profile_dic = self._find_profile(profile_name)
        model_name = profile_dic["model"]

        return model_name

    def _count_prompt_chars(
        self,
        messages: list[BaseMessage],
    ) -> int:
        """Zwraca łączną liczbę znaków tekstu wszystkich wiadomości promptu."""
        # Suma długości tekstów wiadomości (treść złożona z fragmentów też daje tekst)
        prompt_chars = sum(len(message.text) for message in messages)

        return prompt_chars

    def _call_model(
        self,
        chat_model: BaseChatModel,
        messages: list[BaseMessage],
        agent_name: str,
        target: str,
        attempt_number: int,
    ) -> BaseMessage:
        """Wywołuje `chat_model` i zwraca jego odpowiedź; wyjątek biblioteki zapisuje w logu i zamienia na `LlmError`.

        Komunikat błędu zawiera nazwę typu wyjątku i jego treść. Czyta: `run_log`.
        """
        # Wywołanie modelu; błąd biblioteki (brak połączenia, zły klucz, limit zapytań) kończy się LlmError
        try:
            response = chat_model.invoke(messages)
        except Exception as library_error:
            # Opis błędu zapisany w logu przebiegu i przekazany dalej jako błąd dla użytkownika
            error_description = f"{type(library_error).__name__}: {library_error}"
            self.run_log.write(agent_name, f"{target}: model - próba {attempt_number}, błąd {error_description}")
            raise LlmError(f"{target}: błąd wywołania modelu - {error_description}") from library_error

        return response

    def _write_call_line(
        self,
        agent_name: str,
        target: str,
        prompt_chars: int,
        attempt_number: int,
        finish_reason: str,
        tokens_dic: dict,
        call_seconds: float,
    ) -> None:
        """Zapisuje w logu przebiegu linię o jednym wywołaniu: cel, numer próby, rozmiar promptu, tokeny, `finish_reason` i czas.

        Gdy serwer nie podał liczby tokenów, w linii stoi znak zapytania zamiast liczby. Czyta: `run_log`.
        """
        # Liczby tokenów z odpowiedzi; brak informacji pokazujemy jako znak zapytania
        input_tokens = tokens_dic.get("input_tokens", "?")
        output_tokens = tokens_dic.get("output_tokens", "?")

        # Złożenie linii i zapis w logu pod nazwą etapu równą nazwie agenta
        call_line = (
            f"{target}: model - próba {attempt_number}, prompt {prompt_chars} zn., "
            f"tokeny wej./wyj. {input_tokens}/{output_tokens}, finish_reason={finish_reason}, {call_seconds:.1f} s"
        )
        self.run_log.write(agent_name, call_line)

    def _build_truncated_error(
        self,
        target: str,
        response_text: str,
        tokens_dic: dict,
        finish_reason: str,
    ) -> LlmError:
        """Składa błąd uciętej odpowiedzi: powód zakończenia, liczba tokenów wyjścia, podpowiedź o `max_tokens` i końcówka odpowiedzi."""
        # Końcówka odpowiedzi pokazuje, gdzie model został ucięty, i liczba tokenów wyjścia (brak informacji to znak zapytania)
        tail_chars = 300
        response_tail = response_text[-tail_chars:]
        output_tokens = tokens_dic.get("output_tokens", "?")

        # Złożenie błędu z podpowiedzią, co poprawić w configu
        truncated_error = LlmError(
            f"{target}: odpowiedź modelu ucięta na limicie (finish_reason={finish_reason}, "
            f"tokeny wyjścia: {output_tokens}). Zwiększ max_tokens w profilu modelu "
            f"w config.yaml albo zmniejsz zadanie. Końcówka odpowiedzi: ...{response_tail}"
        )

        return truncated_error

    # --- Wyszukiwanie w configu ---

    def _find_profile_name(
        self,
        agent_name: str,
    ) -> str:
        """Zwraca nazwę profilu przypisanego agentowi w `llm.agents`; agent spoza configu kończy się `LlmError` z listą agentów.

        Czyta: `config` (przypisanie agentów do profili).
        """
        # Przypisania agentów do profili z configu
        agents_dic = self.config.llm_agents_dic

        # Agent bez przypisania: błąd z listą agentów, którzy w configu są
        if agent_name not in agents_dic:
            known_agent_names_lst = list(agents_dic)
            raise LlmError(
                f"Agent '{agent_name}' nie ma przypisanego profilu w llm.agents w config.yaml. "
                f"Agenci w configu: {', '.join(known_agent_names_lst)}."
            )

        # Nazwa profilu przypisanego agentowi
        profile_name = agents_dic[agent_name]

        return profile_name

    def _find_profile(
        self,
        profile_name: str,
    ) -> dict:
        """Zwraca profil modelu o nazwie `profile_name` z `llm.profiles`; profil spoza configu kończy się `LlmError` z listą profili.

        Czyta: `config` (profile modeli).
        """
        # Profile modeli z configu
        profiles_dic = self.config.llm_profiles_dic

        # Profil, którego nie ma w configu: błąd z listą profili, które są
        if profile_name not in profiles_dic:
            known_profile_names_lst = list(profiles_dic)
            raise LlmError(
                f"Profil modelu '{profile_name}' nie istnieje w llm.profiles w config.yaml. "
                f"Profile w configu: {', '.join(known_profile_names_lst)}."
            )

        # Profil o tej nazwie
        profile_dic = profiles_dic[profile_name]

        return profile_dic
