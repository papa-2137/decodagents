"""Testy `decodagents/agents/examiner.py`: kontrola miejsc odpowiedzi (`QuestionCheck`) i `Examiner` na udawanym modelu, z kontekstem z repozytorium."""

import os

import pytest

import decodagents.agents.examiner as _examiner
import decodagents.formats as _formats
import tests.fakes as _fakes
from tests.unit.test_file_note import make_file_note
from tests.unit.test_planner import REPO_DIR


# Plik pomocniczy robota testowego ma cztery linie kodu; jego miejsca odpowiedzi muszą mieścić się w linii 1-4
HELPER_PATH = "src/helper.py"
HELPER_LINE_COUNT = 4


# --- Pomocniki ---

def make_questions_part(
    places_lst: list[tuple[str, int]],
) -> str:
    """Zwraca część pytań w formie szablonu: po jednym pytaniu na miejsce (plik, linia) z linią `Gdzie w kodzie`."""
    questions_text = "## Pytania\n"
    for number, (place_path, place_line) in enumerate(places_lst, start=1):
        questions_text += f"{number}. Pytanie {number}?\n   Gdzie w kodzie: `{place_path}`:{place_line}\n"

    return questions_text


def make_question_check() -> _examiner.QuestionCheck:
    """Tworzy `QuestionCheck` dla `src/helper.py` (4 linie) z szablonem części pytań z repozytorium."""
    template = _formats.Template(os.path.join(REPO_DIR, "formaty", "pytania_kontrolne.md"))
    template.load()
    question_check = _examiner.QuestionCheck(template, HELPER_PATH, HELPER_LINE_COUNT)

    return question_check


def make_examiner(
    tmp_path,
    respond_function,
) -> _examiner.Examiner:
    """Tworzy `Examiner` dla `src/helper.py` robota testowego; agent `examiner` ma w configu profil `small`, w którego miejsce wchodzi udawany model."""
    # Robot, kontekst i mapa projektu z pomocnika testów `FileNote`; model analityka nie jest tu używany
    file_note = make_file_note(tmp_path, _fakes.FakeChatModel(responses_lst=[""]), HELPER_PATH)
    file_note.context.model_client.models_dic["small"] = _fakes.FakeChatModel(respond_function=respond_function)
    examiner = _examiner.Examiner(file_note.context, file_note.project_map, file_note.source_file)

    return examiner


# --- Kontrola miejsc ---

@pytest.mark.parametrize(
    "places_lst, expected_fragment",
    [
        ([(HELPER_PATH, 1), (HELPER_PATH, 3), (HELPER_PATH, 4)], None),
        ([(HELPER_PATH, 4), (HELPER_PATH, 4), (HELPER_PATH, 4)], None),
        ([(HELPER_PATH, 1), (HELPER_PATH, 3)], "jest pytań: 2, miejsc: 2"),
        ([(HELPER_PATH, 1)] * 4, "jest pytań: 4, miejsc: 4"),
        ([(HELPER_PATH, 1), ("main.py", 2), (HELPER_PATH, 3)], "miejsce `main.py`:2 - wskazuj tylko plik `src/helper.py`"),
        ([(HELPER_PATH, 0), (HELPER_PATH, 1), (HELPER_PATH, 2)], "linia 0 poza plikiem"),
        ([(HELPER_PATH, 1), (HELPER_PATH, 2), (HELPER_PATH, 5)], "linia 5 poza plikiem `src/helper.py` (ma 4 linii)"),
    ],
    ids=["poprawne", "ostatnia linia", "dwa pytania", "cztery pytania", "inny plik", "linia 0", "linia za plikiem"],
)
def test_question_check_accepts_three_questions_with_places_inside_the_file(
    places_lst: list,
    expected_fragment: str | None,
) -> None:
    """Kontrola przepuszcza dokładnie trzy pytania z miejscem w liniach badanego pliku i zgłasza resztę z opisem usterki."""
    problems_lst = make_question_check().check(make_questions_part(places_lst))

    # Poprawne pytania bez usterek, błędne z jedną usterką o oczekiwanej treści
    if expected_fragment is None:
        assert problems_lst == []
    else:
        assert len(problems_lst) == 1
        assert expected_fragment in problems_lst[0]


def test_question_check_reports_question_without_place_line() -> None:
    """Pytanie bez linii `Gdzie w kodzie` daje usterkę z liczbą pytań i miejsc."""
    # Trzy pytania, tylko dwa miejsca odpowiedzi
    questions_text = make_questions_part([(HELPER_PATH, 1), (HELPER_PATH, 2)]) + "3. Pytanie 3?\n"
    problems_lst = make_question_check().check(questions_text)

    assert len(problems_lst) == 1
    assert "jest pytań: 3, miejsc: 2" in problems_lst[0]


# --- Examiner ---

def test_run_sends_masked_numbered_code_without_notes_and_returns_questions(
    tmp_path,
) -> None:
    """Egzaminator dostaje kod pliku z numerami linii i zamaskowanym sekretem, bez notatek i wiedzy, a zwraca część pytań z modelu."""
    # Model zwraca poprawną część pytań i zapamiętuje obie wiadomości
    prompts_lst = []
    questions_text = make_questions_part([(HELPER_PATH, 1), (HELPER_PATH, 3), (HELPER_PATH, 4)])

    def respond(messages: list) -> str:
        prompts_lst.append((messages[0].text, messages[1].text))
        return questions_text

    examiner = make_examiner(tmp_path, respond)
    result_text = examiner.run()

    # Pytania z modelu, bez usterek; jedno wywołanie
    assert result_text == questions_text
    assert examiner.problems_lst == []
    assert len(prompts_lst) == 1

    # Prompt: kod z numerami linii i zamaskowanym sekretem, szablon pytań, brak notatek i wiedzy
    system_text, user_text = prompts_lst[0]
    assert "egzaminatorem" in system_text
    assert '<kod plik="src/helper.py">' in user_text
    assert '1 | API_TOKEN = "***"' in user_text
    assert "3 | def help_me():" in user_text
    assert "abc123tajne" not in user_text
    assert "Gdzie w kodzie:" in user_text
    assert "<notatk" not in user_text
    assert "<wiedza plik=" not in user_text


def test_run_asks_model_to_fix_place_outside_file_and_returns_corrected_questions(
    tmp_path,
) -> None:
    """Pytania z linią poza plikiem wracają do modelu jako usterka formy, a poprawiona odpowiedź jest wynikiem bez usterek na liście."""
    # Pierwsza odpowiedź ma linię 99, druga poprawną; model zapamiętuje, co dostał
    bad_text = make_questions_part([(HELPER_PATH, 1), (HELPER_PATH, 2), (HELPER_PATH, 99)])
    good_text = make_questions_part([(HELPER_PATH, 1), (HELPER_PATH, 2), (HELPER_PATH, 3)])
    answers_lst = [bad_text, good_text]
    requests_lst = []

    def respond(messages: list) -> str:
        requests_lst.append(messages)
        return answers_lst[len(requests_lst) - 1]

    examiner = make_examiner(tmp_path, respond)
    result_text = examiner.run()

    # Poprawiona wersja, dwa wywołania, a prośba o poprawę wymienia zły numer linii
    assert result_text == good_text
    assert examiner.problems_lst == []
    assert len(requests_lst) == 2
    assert "linia 99 poza plikiem" in requests_lst[1][-1].text


def test_run_returns_questions_with_remaining_problems_reported(
    tmp_path,
) -> None:
    """Gdy model do końca wskazuje inny plik, pytania są zwracane, a usterka trafia do `problems_lst` z prefiksem agenta i ścieżką pliku."""
    # Model za każdym razem wskazuje plik spoza badanego
    wrong_text = make_questions_part([("main.py", 1), (HELPER_PATH, 2), (HELPER_PATH, 3)])
    examiner = make_examiner(tmp_path, lambda messages: wrong_text)
    result_text = examiner.run()

    # Pytania zachowane, usterka zgłoszona
    assert result_text == wrong_text
    assert len(examiner.problems_lst) == 1
    assert examiner.problems_lst[0].startswith("[examiner] src/helper.py: [Pytania] miejsce `main.py`:1")


def test_run_returns_empty_text_and_reports_problem_when_model_fails(
    tmp_path,
) -> None:
    """Błąd modelu daje pusty tekst (plik bez pytań), linię błędu w logu i wpis w `problems_lst`, bez wyjątku."""
    # Model, który za każdym razem zgłasza awarię sieci
    def respond(messages: list) -> str:
        raise RuntimeError("awaria sieci")

    examiner = make_examiner(tmp_path, respond)
    result_text = examiner.run()

    # Pusty wynik, wpis z agentem, plikiem i przyczyną, linia w logu
    assert result_text == ""
    assert len(examiner.problems_lst) == 1
    assert examiner.problems_lst[0].startswith("[examiner] src/helper.py: LlmError")
    assert "awaria sieci" in examiner.problems_lst[0]
    with open(examiner.context.run_log.log_file_path, encoding="utf-8") as log_file:
        assert "awaria sieci" in log_file.read()


def test_run_returns_empty_text_when_file_cannot_be_read(
    tmp_path,
) -> None:
    """Plik, którego nie da się odczytać (znikł po skanie), daje pusty tekst i wpis w `problems_lst`, a model nie jest wołany."""
    # Plik usunięty z dysku po skanie
    prompts_lst = []

    def respond(messages: list) -> str:
        prompts_lst.append(messages)
        return ""

    examiner = make_examiner(tmp_path, respond)
    os.remove(os.path.join(examiner.project_map.project_root, "src", "helper.py"))
    result_text = examiner.run()

    # Bez wywołania modelu; błąd odczytu zgłoszony
    assert result_text == ""
    assert prompts_lst == []
    assert len(examiner.problems_lst) == 1
    assert examiner.problems_lst[0].startswith("[examiner] src/helper.py: ")
