"""Udawany model czatu do testów - bez sieci, bez kluczy, z przewidywalnymi odpowiedziami.

Istnieje, bo testy jednostkowe nie wołają prawdziwego modelu (`AGENTS.md`, sekcja „Testy”),
a agentów i wspólne wywołanie trzeba sprawdzić na odpowiedziach dobrze i źle uformowanych,
pustych i uciętych. Model jest prawdziwym modelem LangChain (`BaseChatModel`), więc kod
produkcyjny woła go tak samo jak `ChatOpenAI`. Warstwa: testy.
"""

from collections.abc import Callable
from dataclasses import dataclass

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


# --- Odpowiedź ---

@dataclass
class FakeResponse:
    """Odpowiedź udawanego modelu z wybranym `finish_reason`.

    Po co: pozwala zasymulować odpowiedź uciętą (`finish_reason="length"`) albo pustą;
    zwykły tekst w `responses` oznacza poprawną odpowiedź (`finish_reason="stop"`).
    """

    text: str
    finish_reason: str = "stop"


# --- Model ---

class FakeChatModel(BaseChatModel):
    """Model czatu zwracający przygotowane odpowiedzi i zapamiętujący wywołania.

    Odpowiedzi bierze z `responses` po kolei (po końcu listy powtarza ostatnią) albo z funkcji
    `respond(messages)`. Element odpowiedzi to tekst albo `FakeResponse`. Funkcja może też
    rzucić wyjątek, żeby zasymulować błąd połączenia.

    Po co: test sprawdza zachowanie kodu (ponowienia, kontrolę formy, treść promptu) bez sieci.

    Uwaga: tokeny są liczone umownie (znaki / 4) - wystarczą do testów logu i zużycia.
    """

    responses: list = []
    respond: Callable | None = None
    calls: int = 0
    last_messages: list = []

    @property
    def _llm_type(
        self,
    ) -> str:
        """Nazwa typu modelu wymagana przez LangChain."""
        return "fake"

    def _next_reply(
        self,
        messages: list[BaseMessage],
    ) -> FakeResponse:
        """Zwraca następną odpowiedź jako `FakeResponse`."""
        if self.respond is not None:
            reply = self.respond(messages)
        else:
            reply = self.responses[min(self.calls, len(self.responses)) - 1]
        if isinstance(reply, str):
            reply = FakeResponse(reply)
        return reply

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: object = None,
        **kwargs: object,
    ) -> ChatResult:
        """Zapamiętuje wywołanie i zwraca następną przygotowaną odpowiedź."""
        self.calls += 1
        self.last_messages = list(messages)
        reply = self._next_reply(messages)
        prompt_chars = sum(len(str(message.content)) for message in messages)
        usage = {
            "input_tokens": prompt_chars // 4,
            "output_tokens": len(reply.text) // 4,
            "total_tokens": prompt_chars // 4 + len(reply.text) // 4,
        }
        message = AIMessage(
            content=reply.text,
            response_metadata={"finish_reason": reply.finish_reason},
            usage_metadata=usage,
        )
        result = ChatResult(generations=[ChatGeneration(message=message)])
        return result
