"""Testy `decodagents/generate.py`: wywołanie modelu z kontrolą formy, prośby o poprawę i kontrole dodatkowe, na udawanym modelu."""

import os
import types

import pytest

import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.llm as _llm
import decodagents.progress as _progress
import decodagents.prompts as _prompts
import tests.fakes as _fakes


GOOD_TEXT = "## Cel\nRobot liczy zamówienia.\n\n## Pliki\n- `a.py` - wejście\n"
TEXT_WITHOUT_GOAL = "## Pliki\n- `a.py` - wejście\n"
MISSING_GOAL_PROBLEM = "Brak wymaganej sekcji `## Cel`."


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


def make_template(
    tmp_path,
) -> _formats.Template:
    """Zapisuje i wczytuje mały szablon: wymagana sekcja `Cel` i opcjonalna `Pliki`."""
    # Tekst szablonu zapisany w katalogu tymczasowym.
    template_text = "## Cel\n<!-- wymagane: Jedno zdanie o celu. -->\n\n## Pliki\n<!-- opcjonalne: Lista plików. -->\n"
    template_path = os.path.join(str(tmp_path), "maly.md")
    write_file(template_path, template_text)

    # Wczytanie szablonu.
    template = _formats.Template(template_path)
    template.load()

    return template


def make_generation(
    tmp_path,
    fake_chat_model: _fakes.FakeChatModel,
    form_fix_attempts: int = 2,
) -> _generate.Generation:
    """Tworzy `Generation` z udawanym modelem agenta `planner`, promptami w `tmp_path` i podanym limitem poprawek."""
    # Pliki promptów: agent `planner`, wspólne zasady formy i prośba o poprawę.
    prompts_dir = os.path.join(str(tmp_path), "prompts")
    write_file(os.path.join(prompts_dir, "planner", "system.md"), "Jesteś planistą.\n")
    write_file(os.path.join(prompts_dir, "planner", "user.md"), "Napisz notatkę dla {{ plik }}.\n")
    write_file(os.path.join(prompts_dir, "zasady_formy.md"), "Trzymaj się formy.\n")
    fix_template_text = "Popraw:\n{% for problem in problemy -%}\n- {{ problem }}\n{% endfor %}"
    write_file(os.path.join(prompts_dir, "poprawa_formy.md"), fix_template_text)

    # Config udający wczytany (profil i przypisanie agenta) oraz log przebiegu w katalogu testu.
    small_profile_dic = {"provider": "openai_compatible", "model": "model-testowy", "api_key_env": "X", "base_url_env": "Y", "params": {}}
    profiles_dic = {"small": small_profile_dic}
    agents_dic = {"planner": "small"}
    config = types.SimpleNamespace(llm_profiles_dic=profiles_dic, llm_agents_dic=agents_dic)
    run_log = _progress.RunLog(str(tmp_path), show_on_screen=False)

    # Klient modelu z udawanym modelem w miejscu klienta profilu `small`.
    model_client = _llm.ModelClient(config, run_log)
    model_client.models_dic["small"] = fake_chat_model

    # Budowniczy promptów i wywołanie z formą.
    prompt_builder = _prompts.PromptBuilder(prompts_dir, "")
    generation = _generate.Generation(model_client, prompt_builder, run_log, form_fix_attempts)

    return generation


def make_fake_chat_model(
    *replies: object,
) -> _fakes.FakeChatModel:
    """Tworzy udawany model, który zwraca podane odpowiedzi po kolei (po ostatniej powtarza ostatnią)."""
    # Odpowiedzi zebrane w listę i przekazane do modelu.
    responses_lst = list(replies)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=responses_lst)

    return fake_chat_model


def call_generate(
    generation: _generate.Generation,
    tmp_path,
    extra_checks_lst: list[object] | None = None,
) -> tuple[str, list[str]]:
    """Woła `generate` dla agenta `planner` z małym szablonem, rolą `kod` i celem `raport.py`; zwraca tekst i problemy."""
    # Szablon, dane promptu i kontrole dodatkowe (bez podanych - pusta lista).
    template = make_template(tmp_path)
    prompt_data_dic = {"plik": "raport.py"}
    checks_lst = [] if extra_checks_lst is None else extra_checks_lst

    # Wywołanie z formą.
    generation_result = generation.generate("planner", prompt_data_dic, template, "kod", checks_lst, "raport.py")

    return generation_result


def read_log(
    generation: _generate.Generation,
) -> str:
    """Zwraca treść pliku logu przebiegu, do którego pisze `Generation`."""
    # Odczyt pliku logu.
    with open(generation.run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


# --- Dobra forma ---

def test_generate_returns_good_answer_with_single_call(tmp_path):
    """Dobra forma od razu: jedno wywołanie z promptami agenta, tekst bez zmian i pusta lista problemów."""
    # Wywołanie z udawanym modelem, który od razu odpowiada poprawnie.
    fake_chat_model = make_fake_chat_model(GOOD_TEXT)
    generation = make_generation(tmp_path, fake_chat_model)
    answer_text, problems_lst = call_generate(generation, tmp_path)

    # Tekst bez zmian, brak problemów, jedno wywołanie z dwiema wiadomościami: systemową (z zasadami formy) i użytkownika.
    system_message, user_message = fake_chat_model.last_messages_lst
    assert (answer_text, problems_lst, fake_chat_model.calls_count) == (GOOD_TEXT, [], 1)
    assert system_message.content == "Jesteś planistą.\n\nTrzymaj się formy."
    assert user_message.content == "Napisz notatkę dla raport.py.\n"


def test_generate_fills_empty_optional_section_without_fix_call(tmp_path):
    """Pustą sekcję opcjonalną uzupełnia kod słowem `Brak.`, bez prośby o poprawę."""
    # Odpowiedź z pustą sekcją opcjonalną `Pliki`.
    fake_chat_model = make_fake_chat_model("## Cel\nOpis.\n\n## Pliki\n")
    generation = make_generation(tmp_path, fake_chat_model)
    answer_text, problems_lst = call_generate(generation, tmp_path)

    # Sekcja dostała `Brak.`, nie ma problemów i było jedno wywołanie.
    assert answer_text == "## Cel\nOpis.\n\n## Pliki\nBrak.\n"
    assert (problems_lst, fake_chat_model.calls_count) == ([], 1)


# --- Poprawki ---

def test_generate_asks_for_fix_with_previous_answer_and_problems(tmp_path):
    """Zła forma, potem dobra: prośba o poprawę niesie pierwotne wiadomości, poprzednią odpowiedź i listę problemów; log opisuje poprawkę."""
    # Pierwsza odpowiedź bez wymaganej sekcji, druga poprawna.
    fake_chat_model = make_fake_chat_model(TEXT_WITHOUT_GOAL, GOOD_TEXT)
    generation = make_generation(tmp_path, fake_chat_model)
    answer_text, problems_lst = call_generate(generation, tmp_path)

    # Wynik to poprawiona wersja, a drugie wywołanie dostało cztery wiadomości: dwie pierwotne, odpowiedź i prośbę z problemem.
    system_message, user_message, answer_message, fix_message = fake_chat_model.last_messages_lst
    assert (answer_text, problems_lst, fake_chat_model.calls_count) == (GOOD_TEXT, [], 2)
    assert answer_message.content == TEXT_WITHOUT_GOAL
    assert fix_message.content == f"Popraw:\n- {MISSING_GOAL_PROBLEM}\n"

    # Log zawiera opis poprawki, problem w osobnej linii i oznaczone wywołanie poprawki.
    log_text = read_log(generation)
    assert "planner: raport.py: forma - problemów: 1, poprawka 1/2" in log_text
    assert f"planner:   - {MISSING_GOAL_PROBLEM}" in log_text
    assert "planner: raport.py (poprawka 1/2): model - próba 1" in log_text


@pytest.mark.parametrize(
    "form_fix_attempts, expected_calls_count",
    [(2, 3), (0, 1)],
    ids=["dwie poprawki", "bez poprawek"],
)
def test_generate_returns_remaining_problems_after_limit(
    tmp_path,
    form_fix_attempts: int,
    expected_calls_count: int,
) -> None:
    """Zła forma po limicie poprawek: pierwsza odpowiedź i wszystkie poprawki (przy limicie 0 tylko pierwsza), tekst z problemami i wpis w logu."""
    # Model, który za każdym razem odpowiada bez wymaganej sekcji.
    fake_chat_model = make_fake_chat_model(TEXT_WITHOUT_GOAL)
    generation = make_generation(tmp_path, fake_chat_model, form_fix_attempts=form_fix_attempts)
    answer_text, problems_lst = call_generate(generation, tmp_path)

    # Liczba wywołań to pierwsza odpowiedź plus poprawki, a tekst zostaje z problemami, które nie zniknęły.
    assert (answer_text, problems_lst, fake_chat_model.calls_count) == (TEXT_WITHOUT_GOAL, [MISSING_GOAL_PROBLEM], expected_calls_count)
    assert f"forma nie została poprawiona - odpowiedzi: {expected_calls_count}, problemów: 1" in read_log(generation)


def test_generate_keeps_better_version_when_fix_is_worse(tmp_path):
    """Poprawka z większą liczbą problemów nie zastępuje lepszej wersji."""
    # Druga odpowiedź ma dodatkowo sekcję spoza szablonu, więc ma dwa problemy zamiast jednego.
    worse_text = TEXT_WITHOUT_GOAL + "\n## Obcy\nTreść.\n"
    fake_chat_model = make_fake_chat_model(TEXT_WITHOUT_GOAL, worse_text)
    generation = make_generation(tmp_path, fake_chat_model, form_fix_attempts=1)
    answer_text, problems_lst = call_generate(generation, tmp_path)

    # Wynikiem jest pierwsza wersja z jednym problemem, mimo dwóch wywołań.
    assert (answer_text, problems_lst, fake_chat_model.calls_count) == (TEXT_WITHOUT_GOAL, [MISSING_GOAL_PROBLEM], 2)


# --- Kontrole dodatkowe i błędy modelu ---

def test_generate_adds_problems_from_extra_checks(tmp_path):
    """Kontrola dodatkowa dokłada swoje problemy do kontroli nagłówków i wymusza poprawkę."""
    # Kontrola dodatkowa zgłaszająca nieistniejący plik `b.py`.
    def find_missing_file(
        answer_text: str,
    ) -> list[str]:
        """Zgłasza problem, gdy odpowiedź wspomina nieistniejący plik `b.py`."""
        missing_file_problems_lst = []

        # Wzmianka o `b.py` w odpowiedzi to problem.
        if "b.py" in answer_text:
            missing_file_problems_lst.append("Plik `b.py` nie istnieje w projekcie.")

        return missing_file_problems_lst

    missing_file_check = types.SimpleNamespace(check=find_missing_file)
    extra_checks_lst = [missing_file_check]

    # Pierwsza odpowiedź wspomina `b.py`, druga jest poprawna.
    fake_chat_model = make_fake_chat_model(GOOD_TEXT.replace("a.py", "b.py"), GOOD_TEXT)
    generation = make_generation(tmp_path, fake_chat_model)
    answer_text, problems_lst = call_generate(generation, tmp_path, extra_checks_lst)

    # Poprawka została wymuszona problemem z kontroli dodatkowej i dała dobry tekst.
    fix_message = fake_chat_model.last_messages_lst[3]
    assert (answer_text, problems_lst, fake_chat_model.calls_count) == (GOOD_TEXT, [], 2)
    assert fix_message.content == "Popraw:\n- Plik `b.py` nie istnieje w projekcie.\n"


def test_generate_passes_model_error_on(tmp_path):
    """Błąd modelu (ucięta odpowiedź) przechodzi do wołającego, a `generate` go nie ukrywa."""
    # Model, który ucina odpowiedź na limicie.
    fake_chat_model = make_fake_chat_model(("## Cel\nRo", "length"))
    generation = make_generation(tmp_path, fake_chat_model)

    # Wywołanie musi zgłosić błąd uciętej odpowiedzi.
    with pytest.raises(_llm.LlmError, match="ucięta"):
        call_generate(generation, tmp_path)
