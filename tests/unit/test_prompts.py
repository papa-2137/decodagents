"""Testy `decodagents/prompts.py`: składanie wiadomości z plików promptów, wiedza ogólna, błędy brakujących plików i zmiennych."""

import os

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

import decodagents.prompts as _prompts


REPO_PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "prompts")


def write_file(
    file_path: str,
    file_text: str,
) -> None:
    """Zapisuje plik tekstowy pod `file_path` jako UTF-8, tworząc brakujące katalogi."""
    # Utworzenie katalogu pliku, jeśli jeszcze go nie ma.
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # Zapis tekstu pliku.
    with open(file_path, "w", encoding="utf-8") as written_file:
        written_file.write(file_text)


def make_prompt_builder(
    tmp_path,
    knowledge_index_text: str = "",
    user_template_text: str = "Plik: {{ plik }}\n<kod>\n{{ kod }}\n</kod>\n",
) -> _prompts.PromptBuilder:
    """Tworzy w `tmp_path` prompty agenta `analyst` i wspólne zasady formy, a zwraca `PromptBuilder` z podaną wiedzą ogólną."""
    # Pliki promptów w katalogu tymczasowym: agent `analyst` i wspólne zasady formy.
    prompts_dir = os.path.join(str(tmp_path), "prompts")
    write_file(os.path.join(prompts_dir, "analyst", "system.md"), "Jesteś analitykiem.\n")
    write_file(os.path.join(prompts_dir, "analyst", "user.md"), user_template_text)
    write_file(os.path.join(prompts_dir, "zasady_formy.md"), "Pusta sekcja to Brak.\n")

    # Budowniczy promptów czytający te pliki.
    prompt_builder = _prompts.PromptBuilder(prompts_dir, knowledge_index_text)

    return prompt_builder


# --- Wiadomości agenta ---

def test_build_returns_system_and_user_messages(tmp_path):
    """Wiadomość systemowa to prompt agenta ze wspólnymi zasadami formy, a użytkownika to `user.md` z danymi; bez wiedzy nie ma jej bloku."""
    # Złożenie wiadomości agenta bez wiedzy ogólnej.
    prompt_builder = make_prompt_builder(tmp_path)
    prompt_data_dic = {"plik": "raport.py", "kod": "print(1)"}
    messages_lst = prompt_builder.build("analyst", prompt_data_dic)

    # Sprawdzenie typów, kolejności i treści obu wiadomości.
    system_message, user_message = messages_lst
    assert isinstance(system_message, SystemMessage)
    assert isinstance(user_message, HumanMessage)
    assert system_message.content == "Jesteś analitykiem.\n\nPusta sekcja to Brak."
    assert user_message.content == "Plik: raport.py\n<kod>\nprint(1)\n</kod>\n"


def test_build_puts_knowledge_block_before_user_data(tmp_path):
    """Wiedza ogólna trafia do wiadomości użytkownika w bloku `<wiedza_ogolna>` przed danymi, a nie do wiadomości systemowej."""
    # Złożenie wiadomości przy niepustej wiedzy ogólnej (z pustymi liniami na brzegach).
    knowledge_text = "\n## Zasady ogólne\n- Nie traktuj dostępu do GIT-a jako wymaganego dostępu.\n\n"
    prompt_builder = make_prompt_builder(tmp_path, knowledge_index_text=knowledge_text)
    prompt_data_dic = {"plik": "a.py", "kod": "x"}
    system_message, user_message = prompt_builder.build("analyst", prompt_data_dic)

    # Blok z wiedzą stoi na początku wiadomości użytkownika, po nim dane agenta; wiadomość systemowa jej nie zawiera.
    expected_user_text = (
        "<wiedza_ogolna>\n## Zasady ogólne\n- Nie traktuj dostępu do GIT-a jako wymaganego dostępu.\n</wiedza_ogolna>\n\n"
        "Plik: a.py\n<kod>\nx\n</kod>\n"
    )
    assert user_message.content == expected_user_text
    assert "wiedza_ogolna" not in system_message.content


@pytest.mark.parametrize(
    "knowledge_index_text",
    ["", "  \n\n"],
    ids=["pusty tekst", "same białe znaki"],
)
def test_build_skips_knowledge_block_for_empty_index(
    tmp_path,
    knowledge_index_text: str,
) -> None:
    """Pusta wiedza ogólna (także z samych białych znaków) nie zostawia w prompcie pustego znacznika."""
    # Złożenie wiadomości przy pustej wiedzy ogólnej.
    prompt_builder = make_prompt_builder(tmp_path, knowledge_index_text=knowledge_index_text)
    prompt_data_dic = {"plik": "a.py", "kod": "x"}
    messages_lst = prompt_builder.build("analyst", prompt_data_dic)

    # Wiadomość użytkownika (druga) zaczyna się od danych agenta.
    user_message = messages_lst[1]
    assert user_message.content.startswith("Plik: a.py")


def test_build_does_not_render_knowledge_as_template(tmp_path):
    """Treść wiedzy ogólnej wchodzi do promptu dosłownie: składnia `{{ ... }}` w niej nie jest interpretowana jako Jinja2."""
    # Wiedza ogólna z fragmentem wyglądającym jak zmienna szablonu, której nikt nie podaje.
    prompt_builder = make_prompt_builder(tmp_path, knowledge_index_text="Przykład: {{ nieznana }}")
    prompt_data_dic = {"plik": "a.py", "kod": "x"}
    messages_lst = prompt_builder.build("analyst", prompt_data_dic)

    # Fragment zostaje w bloku wiadomości użytkownika bez zmian i bez błędu.
    user_message = messages_lst[1]
    assert "<wiedza_ogolna>\nPrzykład: {{ nieznana }}\n</wiedza_ogolna>" in user_message.content


# --- Błędy promptów ---

def test_build_reports_missing_variable(tmp_path):
    """Brak zmiennej użytej w `user.md` kończy się błędem z nazwą agenta i zmiennej."""
    # Dane bez zmiennej `kod`, której używa szablon.
    prompt_builder = make_prompt_builder(tmp_path)
    prompt_data_dic = {"plik": "a.py"}

    # Złożenie wiadomości musi zgłosić brakującą zmienną.
    with pytest.raises(_prompts.PromptError, match="agenta analyst .*'kod'"):
        prompt_builder.build("analyst", prompt_data_dic)


def test_build_reports_template_syntax_error(tmp_path):
    """Błąd składni w `user.md` kończy się błędem z numerem linii."""
    # Szablon z niedomkniętą zmienną w drugiej linii.
    prompt_builder = make_prompt_builder(tmp_path, user_template_text="Linia 1\n{{ plik \n")
    prompt_data_dic = {"plik": "a.py"}

    # Złożenie wiadomości musi zgłosić błąd składni z numerem linii.
    with pytest.raises(_prompts.PromptError, match="linia 2"):
        prompt_builder.build("analyst", prompt_data_dic)


@pytest.mark.parametrize(
    "missing_relative_path, expected_label",
    [
        (os.path.join("analyst", "system.md"), "agenta analyst"),
        (os.path.join("analyst", "user.md"), "agenta analyst"),
        ("zasady_formy.md", "wspólnych zasad formy"),
    ],
    ids=["system.md", "user.md", "zasady_formy.md"],
)
def test_build_reports_missing_prompt_file(
    tmp_path,
    missing_relative_path: str,
    expected_label: str,
) -> None:
    """Brak któregokolwiek z trzech plików promptu kończy się błędem z opisem promptu i ścieżką pliku."""
    # Usunięcie jednego z plików promptu z katalogu tymczasowego.
    prompt_builder = make_prompt_builder(tmp_path)
    missing_path = os.path.join(prompt_builder.prompts_dir, missing_relative_path)
    os.remove(missing_path)
    prompt_data_dic = {"plik": "a.py", "kod": "x"}

    # Złożenie wiadomości musi zgłosić brak pliku z jego ścieżką.
    with pytest.raises(_prompts.PromptError, match=f"Brak promptu {expected_label}: .*{os.path.basename(missing_path)}"):
        prompt_builder.build("analyst", prompt_data_dic)


# --- Prośba o poprawę formy ---

def test_build_fix_message_lists_problems(tmp_path):
    """Prośba o poprawę to `poprawa_formy.md` z problemami wstawionymi w miejsce zmiennej `problemy`."""
    # Katalog promptów z własnym, krótkim szablonem prośby o poprawę.
    prompts_dir = os.path.join(str(tmp_path), "prompts")
    fix_template_text = "Problemy:\n{% for problem in problemy -%}\n- {{ problem }}\n{% endfor %}Popraw.\n"
    write_file(os.path.join(prompts_dir, "poprawa_formy.md"), fix_template_text)

    # Złożenie prośby z dwoma problemami.
    prompt_builder = _prompts.PromptBuilder(prompts_dir, "")
    problems_lst = ["Brak sekcji A.", "Zła kolejność."]
    fix_message = prompt_builder.build_fix_message(problems_lst)

    # Wiadomość użytkownika z każdym problemem w osobnej linii listy.
    assert isinstance(fix_message, HumanMessage)
    assert fix_message.content == "Problemy:\n- Brak sekcji A.\n- Zła kolejność.\nPopraw.\n"


def test_build_fix_message_uses_repo_prompt():
    """Prośba o poprawę z pliku w repozytorium zawiera wszystkie problemy i polecenie poprawy tylko ich."""
    # Złożenie prośby z promptu z repozytorium.
    prompt_builder = _prompts.PromptBuilder(REPO_PROMPTS_DIR, "")
    problems_lst = ["Brak wymaganej sekcji `## Cel`.", "Sekcja spoza szablonu: `## Historia`."]
    fix_message = prompt_builder.build_fix_message(problems_lst)

    # Każdy problem jest w osobnej linii listy, a po liście stoi polecenie poprawy.
    fix_text = fix_message.content
    assert "- Brak wymaganej sekcji `## Cel`.\n- Sekcja spoza szablonu: `## Historia`.\n" in fix_text
    assert "Popraw tylko te problemy" in fix_text


def test_build_fix_message_reports_missing_file(tmp_path):
    """Brak `poprawa_formy.md` kończy się błędem z opisem promptu."""
    # Katalog promptów bez pliku `poprawa_formy.md`.
    prompt_builder = _prompts.PromptBuilder(str(tmp_path), "")
    problems_lst = ["Brak sekcji A."]

    # Złożenie prośby musi zgłosić brak pliku.
    with pytest.raises(_prompts.PromptError, match="Brak promptu poprawy formy: .*poprawa_formy.md"):
        prompt_builder.build_fix_message(problems_lst)
