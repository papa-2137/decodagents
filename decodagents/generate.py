"""Wspólne wywołanie modelu z kontrolą formy: odpowiedź, kontrola nagłówków i kontrole dodatkowe, prośby o poprawę.

Istnieje jako jedyna implementacja zasady 4 z `AGENTS.md`: model pisze Markdown według szablonu z `formaty/`,
kod sprawdza formę i przy problemach prosi o poprawę z listą problemów, najwyżej tyle razy, ile pozwala
`llm.form_fix_attempts`. Każdy agent dostaje tekst w założonej formie albo najlepszy tekst z jasną listą
problemów, które zostały - przebieg idzie dalej, a decyzję o skutkach podejmuje agent.
Warstwa: rdzeń; używany przez agentów.
"""

from langchain_core.messages import AIMessage, BaseMessage

import decodagents.formats as _formats
import decodagents.llm as _llm
import decodagents.progress as _progress
import decodagents.prompts as _prompts


# --- Generation ---

class Generation:
    """Wywołuje model agenta, sprawdza formę odpowiedzi i przy problemach prosi o poprawę, do limitu z configu.

    Po co: każdy agent idzie tą samą, przetestowaną drogą do tekstu w założonej formie, a linie logu
    o problemach formy powstają w jednym miejscu. Agent podaje swoją nazwę, dane do promptu, szablon
    i rolę pliku, a dostaje tekst i listę problemów, które zostały.

    Uwaga: to klasa usługowa z jedną metodą publiczną, więc nie ma `run()`. Cały stan wywołania leży
    w zmiennych lokalnych `generate`, więc jeden obiekt mogą współdzielić wątki wielu agentów. Zużycie
    tokenów zapisuje `ModelClient` przy każdej odpowiedzi, także przy prośbach o poprawę.
    """

    def __init__(
        self,
        model_client: _llm.ModelClient,
        prompt_builder: _prompts.PromptBuilder,
        run_log: _progress.RunLog,
        form_fix_attempts: int,
    ) -> None:
        self.model_client = model_client
        self.prompt_builder = prompt_builder
        self.run_log = run_log

        # Ile razy po pierwszej odpowiedzi wolno poprosić model o poprawę formy (0 oznacza jedno wywołanie)
        self.form_fix_attempts = form_fix_attempts

    # --- Wywołanie ---

    def generate(
        self,
        agent_name: str,
        prompt_data_dic: dict,
        template: _formats.Template,
        role: str,
        extra_checks_lst: list[object],
        target: str,
    ) -> tuple[str, list[str]]:
        """Wywołuje model agenta `agent_name` i zwraca parę: tekst w formie szablonu `template` oraz listę problemów, które w nim zostały.

        Każda odpowiedź przechodzi kolejno: uzupełnienie pustych i pominiętych sekcji opcjonalnych słowem `Brak.`
        (`Template.fill_empty_sections`), kontrola nagłówków (`Template.check_headings`) i kontrole
        dodatkowe z `extra_checks_lst` (każdy element ma metodę `check(text)` zwracającą listę problemów,
        np. kontrola numerów linii). Przy problemach model dostaje te same wiadomości, swoją ostatnią
        odpowiedź i prośbę o poprawę z listą problemów (`prompts/poprawa_formy.md`); poprawek jest
        najwyżej `form_fix_attempts`. `role` to rola pliku (np. `kod`), od której zależy wymagalność
        sekcji, a `target` to krótki opis wywołania w logu (np. ścieżka pliku).

        Po co: wołający dostaje tekst, który ma wszystkie wymagane nagłówki w kolejności szablonu,
        albo najlepszy możliwy tekst z jawną listą usterek, a nie wyjątek po pierwszej niedoskonałej odpowiedzi.

        Uwaga: wynikiem jest wersja z najmniejszą liczbą problemów (przy remisie późniejsza), więc gorsza
        poprawka nie psuje lepszej wersji. Pusta lista problemów oznacza dobrą formę. Błąd modelu (`LlmError`,
        np. ucięta odpowiedź) przechodzi do wołającego - także po wcześniejszych odpowiedziach.
        """
        # Wiadomości pierwszego wywołania złożone z promptów agenta
        first_messages_lst = self.prompt_builder.build(agent_name, prompt_data_dic)

        # Limit odpowiedzi (pierwsza i poprawki) oraz stan najlepszej dotąd wersji
        answers_limit = self.form_fix_attempts + 1
        request_messages_lst = list(first_messages_lst)
        best_text = ""
        best_problems_lst = None
        answers_count = 0

        # Kolejne odpowiedzi modelu, aż forma będzie dobra albo skończy się limit
        for answer_number in range(1, answers_limit + 1):
            # Odpowiedź modelu z uzupełnionymi pustymi i pominiętymi sekcjami opcjonalnymi i problemy jej formy
            answer_label = self._build_answer_label(target, answer_number)
            model_text = self.model_client.invoke(agent_name, request_messages_lst, answer_label)
            answer_text = template.fill_empty_sections(model_text, role)
            problems_lst = self._find_problems(answer_text, template, role, extra_checks_lst)
            answers_count = answer_number

            # Wersja z nie większą liczbą problemów niż dotychczasowa najlepsza zastępuje ją (przy remisie późniejsza)
            if best_problems_lst is None or len(problems_lst) <= len(best_problems_lst):
                best_text = answer_text
                best_problems_lst = problems_lst

            # Dobra forma kończy wywołania
            if not problems_lst:
                break

            # Dopóki zostały poprawki, problemy trafiają do logu i do prośby o poprawę
            if answer_number < answers_limit:
                fix_title = f"{target}: forma - problemów: {len(problems_lst)}, poprawka {answer_number}/{self.form_fix_attempts}"
                self._write_problems(agent_name, fix_title, problems_lst)
                request_messages_lst = self._build_fix_request(first_messages_lst, answer_text, problems_lst)

        # Problemy, które zostały w najlepszej wersji po wyczerpaniu poprawek, zapisane w logu
        if best_problems_lst:
            left_title = f"{target}: forma nie została poprawiona - odpowiedzi: {answers_count}, problemów: {len(best_problems_lst)}"
            self._write_problems(agent_name, left_title, best_problems_lst)

        generation_result = (best_text, best_problems_lst)
        return generation_result

    def _build_answer_label(
        self,
        target: str,
        answer_number: int,
    ) -> str:
        """Zwraca opis wywołania do logu: sam `target` dla pierwszej odpowiedzi, a dla kolejnych `target` z numerem poprawki.

        Czyta: `form_fix_attempts`.
        """
        # Pierwsza odpowiedź ma sam opis celu, kolejne są oznaczone numerem poprawki
        if answer_number == 1:
            answer_label = target
        else:
            answer_label = f"{target} (poprawka {answer_number - 1}/{self.form_fix_attempts})"

        return answer_label

    def _find_problems(
        self,
        answer_text: str,
        template: _formats.Template,
        role: str,
        extra_checks_lst: list[object],
    ) -> list[str]:
        """Zwraca problemy formy odpowiedzi: najpierw z kontroli nagłówków szablonu, potem z każdej kontroli dodatkowej po kolei."""
        # Problemy z nagłówków sekcji według szablonu
        problems_lst = template.check_headings(answer_text, role)

        # Problemy z kontroli dodatkowych, w kolejności ich podania
        for extra_check in extra_checks_lst:
            extra_problems_lst = extra_check.check(answer_text)
            problems_lst = problems_lst + extra_problems_lst

        return problems_lst

    def _write_problems(
        self,
        agent_name: str,
        title: str,
        problems_lst: list[str],
    ) -> None:
        """Zapisuje w logu pod nazwą agenta linię `title`, a pod nią każdy problem formy w osobnej linii z wcięciem.

        Czyta: `run_log`.
        """
        # Linia tytułu
        self.run_log.write(agent_name, title)

        # Każdy problem w osobnej linii pod tytułem
        for problem in problems_lst:
            self.run_log.write(agent_name, f"  - {problem}")

    def _build_fix_request(
        self,
        first_messages_lst: list[BaseMessage],
        answer_text: str,
        problems_lst: list[str],
    ) -> list[BaseMessage]:
        """Składa wiadomości prośby o poprawę: pierwotne wiadomości agenta, jego ostatnia odpowiedź i prośba z listą problemów.

        Czyta: `prompt_builder`.
        """
        # Ostatnia odpowiedź modelu i prośba o poprawę z problemami
        answer_message = AIMessage(content=answer_text)
        fix_message = self.prompt_builder.build_fix_message(problems_lst)

        # Rozmowa: pierwotne wiadomości, odpowiedź, prośba
        fix_messages_lst = list(first_messages_lst) + [answer_message, fix_message]

        return fix_messages_lst
