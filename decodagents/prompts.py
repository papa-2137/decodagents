"""Składanie wiadomości dla modelu z plików `prompts/`: prompt systemowy z zasadami formy i wiadomość użytkownika z danymi.

Istnieje, żeby cała treść rozmowy z modelem leżała w plikach Markdown w `prompts/`, a nie w kodzie: kod
tylko je czyta i wstawia dane. Prompt systemowy agenta to jego `system.md` ze wspólnymi zasadami formy
(`prompts/zasady_formy.md`). Wiadomość użytkownika to `user.md` (szablon Jinja2) wypełniony danymi agenta,
poprzedzony blokiem `<wiedza_ogolna>` z `wiedza/index.md`, który dostaje każdy agent. Dane z analizowanego
projektu opakowuje w znaczniki sam szablon `user.md` (ochrona przed prompt injection z kodu robota).
Warstwa: rdzeń; używany przez wspólne wywołanie modelu i agentów.
"""

import os

import jinja2
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage


# --- Błąd ---

class PromptError(Exception):
    """Błąd promptu: brak pliku promptu, brak zmiennej w szablonie albo błąd składni szablonu.

    Po co: zły prompt to błąd w repozytorium albo w kodzie agenta - zgłaszamy go czytelnie, z opisem
    agenta i pliku, zamiast wysyłać do modelu niepełny prompt.
    """


# --- PromptBuilder ---

class PromptBuilder:
    """Składa wiadomości dla modelu z plików `prompts/<agent>/system.md`, `prompts/<agent>/user.md` i wspólnych plików `prompts/`.

    Po co: agent podaje swoją nazwę i dane, a dostaje gotowe wiadomości - nie zna układu katalogu `prompts/`,
    wspólnych zasad formy ani wiedzy ogólnej zespołu. Zmiana zachowania agentów to zmiana plików Markdown,
    bez zmian w kodzie.

    Uwaga: to klasa usługowa z dwiema metodami publicznymi, więc nie ma `run()`. Konstruktor niczego nie
    czyta z dysku - pliki promptów są czytane przy każdym wywołaniu, a cały stan wywołania leży w zmiennych
    lokalnych, więc jeden obiekt mogą współdzielić wątki wielu agentów. Wiedza ogólna jest wstawiana po
    wypełnieniu szablonu, więc jej treść nie jest interpretowana jako Jinja2.
    """

    def __init__(
        self,
        prompts_dir: str,
        knowledge_index_text: str,
    ) -> None:
        self.prompts_dir = os.path.abspath(prompts_dir)

        # Treść `wiedza/index.md` dla każdego agenta; pusta albo złożona z białych znaków oznacza brak bloku
        self.knowledge_index_text = knowledge_index_text

    # --- Wiadomości agenta ---

    def build(
        self,
        agent_name: str,
        prompt_data_dic: dict,
    ) -> list[BaseMessage]:
        """Składa wiadomości dla agenta `agent_name`: systemową i użytkownika, w tej kolejności.

        Wiadomość systemowa to `prompts/<agent_name>/system.md`, a pod nią `prompts/zasady_formy.md`.
        Wiadomość użytkownika to `prompts/<agent_name>/user.md` wypełniony zmiennymi ze słownika
        `prompt_data_dic` (Jinja2, brak zmiennej jest błędem), poprzedzony blokiem `<wiedza_ogolna>`
        z treścią `wiedza/index.md`; gdy ta treść jest pusta, bloku nie ma.

        Po co: każdy agent dostaje te same zasady formy i tę samą wiedzę ogólną zespołu, a własne
        instrukcje i dane tylko w swoich plikach.

        Uwaga: brak któregokolwiek z trzech plików (`system.md`, `user.md`, `zasady_formy.md`), brak
        zmiennej użytej w `user.md` i błąd składni szablonu kończą się `PromptError`.
        """
        # Treść wiadomości systemowej i wiadomości użytkownika
        system_text = self._build_system_text(agent_name)
        user_text = self._build_user_text(agent_name, prompt_data_dic)

        # Wiadomości w kolejności, której oczekuje model: najpierw systemowa, potem użytkownika
        system_message = SystemMessage(content=system_text)
        user_message = HumanMessage(content=user_text)
        messages_lst = [system_message, user_message]

        return messages_lst

    def build_fix_message(
        self,
        problems_lst: list[str],
    ) -> BaseMessage:
        """Składa wiadomość z prośbą o poprawę formy: `prompts/poprawa_formy.md` z listą problemów w zmiennej `problemy`.

        Po co: wspólne wywołanie z kontrolą formy ponawia prośbę do każdego agenta tak samo, a treść
        prośby leży w pliku promptu, nie w kodzie.

        Uwaga: problemy pochodzą z kontroli formy w kodzie, nie z analizowanego projektu, więc nie są
        opakowywane w znaczniki danych. Brak pliku albo zmiennej w nim kończy się `PromptError`.
        """
        # Szablon prośby o poprawę z pliku `poprawa_formy.md`
        fix_template_path = os.path.join(self.prompts_dir, "poprawa_formy.md")
        fix_template_text = self._read_prompt_file(fix_template_path, "poprawy formy")

        # Wypełnienie szablonu listą problemów
        fix_data_dic = {"problemy": problems_lst}
        fix_text = self._render_template(fix_template_text, fix_data_dic, "poprawy formy (poprawa_formy.md)")

        fix_message = HumanMessage(content=fix_text)
        return fix_message

    # --- Składanie treści ---

    def _build_system_text(
        self,
        agent_name: str,
    ) -> str:
        """Składa prompt systemowy: `system.md` agenta, pusta linia i wspólne zasady formy z `zasady_formy.md`.

        Czyta: `prompts_dir`.
        """
        # Odczyt promptu agenta i wspólnych zasad formy
        system_path = os.path.join(self.prompts_dir, agent_name, "system.md")
        form_rules_path = os.path.join(self.prompts_dir, "zasady_formy.md")
        agent_label = f"agenta {agent_name}"
        agent_system_text = self._read_prompt_file(system_path, agent_label)
        form_rules_text = self._read_prompt_file(form_rules_path, "wspólnych zasad formy")

        # Złożenie obu części, bez pustych linii na brzegach każdej z nich
        system_text = agent_system_text.strip() + "\n\n" + form_rules_text.strip()

        return system_text

    def _build_user_text(
        self,
        agent_name: str,
        prompt_data_dic: dict,
    ) -> str:
        """Składa wiadomość użytkownika: blok wiedzy ogólnej (jeśli jest) i `user.md` wypełniony danymi agenta.

        Czyta: `prompts_dir`.
        """
        # Odczyt szablonu `user.md` agenta
        user_path = os.path.join(self.prompts_dir, agent_name, "user.md")
        agent_label = f"agenta {agent_name}"
        user_template_text = self._read_prompt_file(user_path, agent_label)

        # Wypełnienie szablonu danymi agenta
        user_label = f"agenta {agent_name} (user.md)"
        rendered_user_text = self._render_template(user_template_text, prompt_data_dic, user_label)

        # Blok wiedzy ogólnej przed danymi agenta; pusty tekst, gdy wiedzy nie ma
        knowledge_block = self._build_knowledge_block()
        user_text = knowledge_block + rendered_user_text

        return user_text

    def _build_knowledge_block(
        self,
    ) -> str:
        """Zwraca blok `<wiedza_ogolna>` z treścią `wiedza/index.md` i pustą linią na końcu albo pusty tekst, gdy treść jest pusta.

        Czyta: `knowledge_index_text`.
        """
        # Treść wiedzy bez pustych linii i spacji na brzegach
        knowledge_text = self.knowledge_index_text.strip()

        # Blok powstaje tylko dla niepustej wiedzy; pusta wiedza nie zostawia w prompcie pustego znacznika
        if knowledge_text:
            knowledge_block = f"<wiedza_ogolna>\n{knowledge_text}\n</wiedza_ogolna>\n\n"
        else:
            knowledge_block = ""

        return knowledge_block

    # --- Wspólne ---

    def _read_prompt_file(
        self,
        prompt_path: str,
        prompt_label: str,
    ) -> str:
        """Odczytuje plik promptu jako tekst UTF-8; brak pliku albo błąd odczytu kończy się `PromptError` z opisem promptu i ścieżką."""
        # Odczyt pliku; błąd systemu plików zamieniamy na błąd promptu z jego opisem
        try:
            with open(prompt_path, encoding="utf-8") as prompt_file:
                prompt_text = prompt_file.read()
        except OSError as os_error:
            raise PromptError(f"Brak promptu {prompt_label}: {prompt_path} ({os_error})") from os_error

        return prompt_text

    def _render_template(
        self,
        template_text: str,
        prompt_data_dic: dict,
        prompt_label: str,
    ) -> str:
        """Wypełnia szablon Jinja2 danymi; brak zmiennej albo błąd składni kończy się `PromptError` z opisem promptu.

        Środowisko Jinja2 zgłasza brak zmiennej błędem (`StrictUndefined`), zachowuje końcowy znak nowej linii
        szablonu i niczego nie zamienia na encje HTML.
        """
        # Środowisko Jinja2 z ostrym sprawdzaniem zmiennych
        template_environment = jinja2.Environment(
            undefined=jinja2.StrictUndefined,
            keep_trailing_newline=True,
            autoescape=False,
        )

        # Wypełnienie szablonu; błędy Jinja2 zamieniamy na błąd promptu z numerem linii albo nazwą zmiennej
        try:
            template = template_environment.from_string(template_text)
            rendered_text = template.render(**prompt_data_dic)
        except jinja2.UndefinedError as undefined_error:
            raise PromptError(f"Prompt {prompt_label}: brak danych - {undefined_error.message}") from undefined_error
        except jinja2.TemplateSyntaxError as syntax_error:
            raise PromptError(
                f"Prompt {prompt_label}, linia {syntax_error.lineno}: błąd składni - {syntax_error.message}"
            ) from syntax_error

        return rendered_text
