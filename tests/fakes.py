"""Udawany model czatu do testów: bez sieci, bez kluczy, z przewidywalnymi odpowiedziami.

Istnieje, bo testy jednostkowe nie wołają prawdziwego modelu, a kod wołający model trzeba sprawdzić
na odpowiedziach dobrze uformowanych, źle uformowanych, pustych i uciętych. Udawany model jest
prawdziwym modelem LangChain (`BaseChatModel`), więc kod produkcyjny woła go tak samo jak `ChatOpenAI`.
Warstwa: testy.
"""

from collections.abc import Callable

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


# --- Model ---

class FakeChatModel(BaseChatModel):
    """Model czatu zwracający przygotowane odpowiedzi i zapamiętujący wywołania.

    Odpowiedzi bierze z listy `responses_lst` po kolei (po jej końcu powtarza ostatnią) albo z funkcji
    `respond_function(messages)`. Odpowiedź to napis (poprawna odpowiedź z `finish_reason` równym `stop`)
    albo para `(tekst, finish_reason)`, np. `("początek", "length")` dla odpowiedzi uciętej na limicie.
    Funkcja może też rzucić wyjątek, żeby zasymulować błąd połączenia.

    Po co: test sprawdza zachowanie kodu (ponowienia, kontrolę formy, treść promptu) bez sieci.

    Uwaga: to model LangChain oparty na pydantic, więc jego pola są zadeklarowane na poziomie klasy,
    a nie w `__init__`. Liczba wywołań i ostatnie wiadomości są dostępne w polach `calls_count`
    i `last_messages_lst`. Tokeny są liczone umownie (liczba znaków / 4) - wystarczą do testów logu i zużycia.
    """

    responses_lst: list = []
    respond_function: Callable | None = None
    calls_count: int = 0
    last_messages_lst: list = []

    @property
    def _llm_type(
        self,
    ) -> str:
        """Zwraca nazwę typu modelu wymaganą przez LangChain."""
        # Stała nazwa typu, wspólna dla wszystkich udawanych modeli
        llm_type_name = "fake"

        return llm_type_name

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: object = None,
        **kwargs: object,
    ) -> ChatResult:
        """Zapamiętuje wywołanie i zwraca następną przygotowaną odpowiedź wraz z umownymi tokenami i `finish_reason`.

        Zmienia: `calls_count`, `last_messages_lst`.
        """
        # Zapamiętanie wywołania: licznik i wiadomości, które dostał model
        self.calls_count += 1
        self.last_messages_lst = list(messages)

        # Następna odpowiedź: jej tekst i powód zakończenia
        reply_text, finish_reason = self._next_reply(messages)

        # Umowne zużycie tokenów: liczba znaków promptu i odpowiedzi podzielona przez 4
        prompt_chars = sum(len(message.text) for message in messages)
        input_tokens = prompt_chars // 4
        output_tokens = len(reply_text) // 4
        usage_dic = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        }

        # Odpowiedź w formie, jakiej oczekuje LangChain: wiadomość z metadanymi owinięta w wynik
        response_metadata_dic = {"finish_reason": finish_reason}
        reply_message = AIMessage(content=reply_text, response_metadata=response_metadata_dic, usage_metadata=usage_dic)
        chat_generation = ChatGeneration(message=reply_message)
        generations_lst = [chat_generation]
        chat_result = ChatResult(generations=generations_lst)

        return chat_result

    def _next_reply(
        self,
        messages: list[BaseMessage],
    ) -> tuple[str, str]:
        """Zwraca następną odpowiedź jako parę (tekst, `finish_reason`).

        Odpowiedź pochodzi z funkcji `respond_function`, jeśli ją podano, a w przeciwnym razie z listy
        `responses_lst` (po jej końcu powtarzana jest ostatnia). Czyta: `respond_function`,
        `responses_lst`, `calls_count`.
        """
        # Odpowiedź z funkcji, gdy ją podano, a w przeciwnym razie kolejna z listy
        if self.respond_function is not None:
            reply = self.respond_function(messages)
        else:
            reply_index = min(self.calls_count, len(self.responses_lst)) - 1
            reply = self.responses_lst[reply_index]

        # Sam napis oznacza poprawną odpowiedź, a para jest już gotowa
        if isinstance(reply, str):
            reply_pair = (reply, "stop")
        else:
            reply_pair = reply

        return reply_pair
