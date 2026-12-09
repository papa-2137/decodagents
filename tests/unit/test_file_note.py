"""Testy `decodagents/agents/file_note.py`: `FileNote` na udawanym modelu - prompt, nagłówek od kodu, zapis, pominięcie pliku, błąd modelu."""

import datetime
import os
import re

import pytest

import decodagents.agents.file_note as _file_note
import decodagents.config as _config
import decodagents.context as _context
import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.scanner as _scanner
import decodagents.tools as _tools
import tests.fakes as _fakes
from tests.unit.test_planner import MAIN_TEXT, REPO_CONFIG, REPO_DIR, write_file


# Robot testowy: kod z frameworkiem, plik pomocniczy z hasłem w kodzie, config, zależności, sekret i pusty plik.
HELPER_TEXT = 'API_TOKEN = "abc123tajne"\n\ndef help_me():\n    return 1\n'
ROBOT_FILES_DIC = {
    "main.py": MAIN_TEXT,
    "src/helper.py": HELPER_TEXT,
    "src/__init__.py": "",
    "config.yml": "adres: https://omni\n",
    "requirements.txt": "roboforge\n",
    ".env": "HASLO=tajne\n",
}

# Sekcje notatki dla roli `kod` (wymagane) i dla roli `konfiguracja` (wymagane): bez opcjonalnych, które uzupełnia kod
CODE_NOTE_TEXT = (
    "## Cel\nStartuje robota.\n\n## Rola w przepływie\nPunkt wejścia.\n\n"
    "## Funkcje\n- `Robot` (3-5) - klasa robota.\n\n## Czynności\n1. **Start** (`Robot`:3) Uruchamia proces.\n\n"
    "## Braki wiedzy\nBrak.\n"
)
# Notatka bez odsyłaczy do linii i bez pozycji funkcji, poprawna dla każdego pliku robota (testy grafu i przebiegu)
PLAIN_NOTE_TEXT = (
    "## Cel\nOpis pliku.\n\n## Rola w przepływie\nRola pliku.\n\n## Funkcje\nBrak.\n\n"
    "## Czynności\n1. **Start** Robi coś.\n\n## Braki wiedzy\nBrak.\n"
)
CONFIG_NOTE_TEXT = "## Cel\nAdres systemu.\n\n## Rola w przepływie\nCzytany przy starcie.\n\n## Braki wiedzy\nBrak.\n"


# --- Pomocniki ---

def make_plan() -> _model.Plan:
    """Zwraca plan robota testowego: framework roboforge i jego plik wiedzy jako wiedza całego robota."""
    # Plan z frameworkiem i wiedzą frameworka; `technologie/python.md` nie jest w planie.
    plan = _model.Plan(
        summary_text="Robot testowy z frameworkiem.",
        framework_name="roboforge",
        framework_knowledge_path="frameworki/roboforge.md",
        knowledge_paths_lst=["frameworki/roboforge.md"],
    )

    return plan


def find_source_file(
    project_map: _model.ProjectMap,
    relative_path: str,
) -> _model.SourceFile:
    """Zwraca plik o ścieżce `relative_path` z mapy projektu."""
    # Plik z mapy o szukanej ścieżce
    found_file = None
    for source_file in project_map.files_lst:
        if source_file.relative_path == relative_path:
            found_file = source_file

    return found_file


def make_file_note(
    tmp_path,
    fake_chat_model: _fakes.FakeChatModel,
    relative_path: str,
    plan: _model.Plan | None = None,
) -> _file_note.FileNote:
    """Tworzy robota z `ROBOT_FILES_DIC`, skanuje go i zwraca `FileNote` dla pliku `relative_path` z prawdziwym kontekstem i udawanym modelem analityka."""
    # Pliki robota w katalogu tymczasowym.
    robot_path = os.path.join(str(tmp_path), "robot")
    for robot_relative_path, file_text in ROBOT_FILES_DIC.items():
        write_file(os.path.join(robot_path, *robot_relative_path.split("/")), file_text)

    # Prawdziwy config, katalog wyników, log bez ekranu i kontekst z promptami oraz wiedzą z repozytorium.
    config = _config.Config(REPO_CONFIG)
    config.run()
    output = _output.OutputDir(robot_path)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)
    context = _context.RunContext(config, run_log, output)
    context.run()

    # Agent `analyst` używa w configu profilu `medium`; w jego miejsce wchodzi udawany model.
    context.model_client.models_dic["medium"] = fake_chat_model

    # Mapa projektu ze skanu, plan (domyślnie `make_plan`) i plik do opisania.
    project_map = _scanner.ProjectScanner(config, robot_path, output.output_dir).run()
    robot_plan = plan if plan is not None else make_plan()
    source_file = find_source_file(project_map, relative_path)
    file_note = _file_note.FileNote(context, project_map, robot_plan, source_file)

    return file_note


def read_output_file(
    file_note: _file_note.FileNote,
    relative_path: str,
) -> str:
    """Zwraca tekst pliku z katalogu wyników robota (ścieżka względna z `/`)."""
    # Ścieżka pliku w katalogu wyników i jego treść.
    output_dir = file_note.context.output.output_dir
    file_path = os.path.join(output_dir, *relative_path.split("/"))
    with open(file_path, encoding="utf-8") as read_file:
        file_text = read_file.read()

    return file_text


def read_log_text(
    file_note: _file_note.FileNote,
) -> str:
    """Zwraca treść pliku logu przebiegu."""
    # Treść pliku logu z kontekstu notatki
    with open(file_note.context.run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


def read_user_text(
    fake_chat_model: _fakes.FakeChatModel,
) -> str:
    """Zwraca treść wiadomości użytkownika z ostatniego wywołania udawanego modelu (druga wiadomość, po systemowej)."""
    # Wiadomości ostatniego wywołania: systemowa, potem użytkownika
    user_message = fake_chat_model.last_messages_lst[1]
    user_text = user_message.text

    return user_text


# --- Poprawna notatka ---

def test_file_note_writes_note_with_header_from_code_and_all_template_sections(
    tmp_path,
) -> None:
    """Notatka ma nagłówek od kodu, sekcje szablonu w jego kolejności (opcjonalne z `Brak.`) i leży w `notatki/pliki/<ścieżka>.md`."""
    # Model zwraca notatkę z samymi sekcjami wymaganymi dla kodu.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    note_result = file_note.run()

    # Zapisany plik: nagłówek od kodu z dzisiejszą datą, a pod nim sekcje modelu.
    saved_text = read_output_file(file_note, "notatki/pliki/main.py.md")
    expected_header = (
        f"# Notatka: main.py\n\nPlik: `main.py`\nRola: kod\nWygenerowano: {datetime.date.today().isoformat()}\n\n## Cel\nStartuje robota.\n"
    )
    assert saved_text.startswith(expected_header)

    # Wynik niesie pełny zapisany tekst, bez problemów i bez błędu; model wołany raz.
    assert note_result.relative_path == "main.py"
    assert note_result.note_text == saved_text
    assert note_result.problems_lst == []
    assert note_result.error_text == ""
    assert fake_chat_model.calls_count == 1

    # Sekcje opcjonalne pominięte przez model są dopisane z `Brak.`, a kolejność sekcji jest jak w szablonie.
    section_names_lst = [section_name for section_name, heading_index, end_index in _tools.find_sections(saved_text.split("\n"))]
    assert section_names_lst == list(file_note.template.sections_dic)
    assert "## Dane\nBrak.\n" in saved_text
    assert saved_text.endswith("## Niepewne\nBrak.\n")


def test_file_note_saves_note_of_nested_file_in_mirrored_directory(
    tmp_path,
) -> None:
    """Notatka pliku z podkatalogu leży w tej samej strukturze katalogów: `notatki/pliki/src/helper.py.md`."""
    # Notatka pliku `src/helper.py`.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "src/helper.py")
    file_note.run()

    # Plik notatki istnieje w odwzorowanej strukturze, a nagłówek zawiera ścieżkę z `/`.
    saved_text = read_output_file(file_note, "notatki/pliki/src/helper.py.md")
    assert saved_text.startswith("# Notatka: src/helper.py\n\nPlik: `src/helper.py`\n")


# --- Prompt ---

def test_file_note_prompt_has_numbered_masked_code_units_plan_context_and_knowledge_from_plan(
    tmp_path,
) -> None:
    """Prompt ma kod z numerami linii, jednostki z zakresami, kontekst z planu, wiedzę ogólną i tylko wiedzę z planu robota."""
    # Notatka pliku `main.py` z wiedzą frameworka z planu (`technologie/python.md` nie jest w planie).
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    file_note.run()
    user_text = read_user_text(fake_chat_model)

    # Kod z numerami linii oryginału i jednostki z zakresami.
    assert '<kod plik="main.py">\n1 | import roboforge\n2 | \n3 | class Robot:' in user_text
    assert "- `Robot` (3-5)" in user_text
    assert "- `Robot.automation_process` (4-5)" in user_text

    # Kontekst z planu: framework, podsumowanie i punkt wejścia (bez wskazówki dla pliku).
    assert "framework: roboforge" in user_text
    assert "Podsumowanie projektu: Robot testowy z frameworkiem." in user_text
    assert "Wskazówka planisty" not in user_text
    assert "- `main.py` - blok if __name__" in user_text

    # Wiedza: ogólna w swoim bloku, z planu ze swoją ścieżką, spoza planu nieobecna.
    roboforge_text = file_note.context.knowledge.read_file("frameworki/roboforge.md")
    assert "<wiedza_ogolna>" in user_text
    assert '<wiedza plik="frameworki/roboforge.md">' in user_text
    assert roboforge_text.strip() in user_text
    assert '<wiedza plik="technologie/python.md">' not in user_text

    # Szablon notatki z wymagalnością dla roli pliku.
    assert "rola: kod" in user_text
    assert "## Braki wiedzy" in user_text


def test_file_note_masks_secrets_before_numbering_code_and_never_sends_secret_file(
    tmp_path,
) -> None:
    """Wartość sekretu w kodzie jest zamaskowana (numery linii zostają), a plik-sekret nie trafia do promptu."""
    # Notatka pliku z hasłem w kodzie.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "src/helper.py")
    file_note.run()
    user_text = read_user_text(fake_chat_model)

    # Wartość zamaskowana w linii 1, a numeracja kolejnych linii bez zmian; treść `.env` nieobecna.
    assert '1 | API_TOKEN = "***"' in user_text
    assert "abc123tajne" not in user_text
    assert "3 | def help_me():" in user_text
    assert "HASLO" not in user_text


def test_file_note_marks_empty_knowledge_file_so_author_can_report_missing_knowledge(
    tmp_path,
) -> None:
    """Pusty plik wiedzy z planu trafia do promptu z adnotacją o braku wiedzy, a nie jest pomijany."""
    # Plan z pustym plikiem wiedzy o systemie.
    plan = make_plan()
    plan.knowledge_paths_lst = ["systemy/omni.md"]
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py", plan)
    file_note.run()
    user_text = read_user_text(fake_chat_model)

    # Blok wiedzy z adnotacją o pustym pliku.
    assert f'<wiedza plik="systemy/omni.md">\n{_file_note.FileNote.EMPTY_KNOWLEDGE_TEXT}\n</wiedza>' in user_text


# --- Rola pliku i kontrola formy ---

def test_file_note_checks_form_against_role_of_the_file(
    tmp_path,
) -> None:
    """Ta sama notatka bez sekcji `Funkcje` i `Czynności` jest dobra dla konfiguracji, a dla kodu kończy się poprawkami i usterkami w wyniku."""
    # Konfiguracja z notatką bez sekcji wymaganych tylko dla kodu: bez usterek, jedno wywołanie.
    config_model = _fakes.FakeChatModel(responses_lst=[CONFIG_NOTE_TEXT])
    config_note = make_file_note(tmp_path / "config", config_model, "config.yml")
    config_result = config_note.run()
    assert config_result.problems_lst == []
    assert config_model.calls_count == 1
    assert "## Funkcje\nBrak.\n" in config_result.note_text

    # Kod z taką samą notatką: pierwsza odpowiedź i poprawki, a usterki zostają w wyniku.
    code_model = _fakes.FakeChatModel(responses_lst=[CONFIG_NOTE_TEXT])
    code_note = make_file_note(tmp_path / "code", code_model, "main.py")
    code_result = code_note.run()
    assert len(code_result.problems_lst) == 2
    assert code_model.calls_count == code_note.context.config.form_fix_attempts + 1


# --- Pliki bez wywołania modelu ---

@pytest.mark.parametrize(
    "relative_path",
    ["src/__init__.py", "requirements.txt", ".env"],
    ids=["pusty plik", "zależności", "sekret"],
)
def test_file_note_skips_file_without_note_and_does_not_call_model(
    tmp_path,
    relative_path: str,
) -> None:
    """Plik bez notatki (pusty, zależności, sekret) nie jest otwierany: model nie jest wołany, wynik ma powód, a plik notatki nie powstaje."""
    # Uruchomienie dla pliku, który skaner wyłączył z notatek.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    file_note = make_file_note(tmp_path, fake_chat_model, relative_path)
    note_result = file_note.run()

    # Wynik z powodem pominięcia, bez notatki, i brak pliku notatki na dysku.
    note_path = os.path.join(file_note.context.output.output_dir, "notatki", "pliki", *relative_path.split("/"))
    assert note_result.note_text == ""
    assert note_result.error_text.startswith("plik nie dostaje notatki (rola: ")
    assert fake_chat_model.calls_count == 0
    assert not os.path.exists(note_path + ".md")
    assert f"{relative_path}: pominięty - plik nie dostaje notatki" in read_log_text(file_note)


def test_file_note_skips_file_larger_than_size_limit(
    tmp_path,
) -> None:
    """Plik większy niż `analysis.max_file_size_kb` nie idzie do modelu; wynik wskazuje rozmiar i limit."""
    # Limit zero KB, więc każdy niepusty plik jest za duży.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    file_note.context.config.max_file_size_kb = 0
    note_result = file_note.run()

    # Powód zawiera rozmiar i limit, a model nie został zawołany.
    assert note_result.note_text == ""
    assert note_result.error_text == "plik pominięty: ma 0 KB, a limit to 0 KB (analysis.max_file_size_kb)"
    assert fake_chat_model.calls_count == 0


def test_file_note_skips_unreadable_file_with_reason(
    tmp_path,
) -> None:
    """Plik, który zniknął po skanie, nie kończy się wyjątkiem: wynik ma powód, a model nie jest wołany."""
    # Plik usunięty między skanem a opisem.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    os.remove(os.path.join(file_note.project_map.project_root, "main.py"))
    note_result = file_note.run()

    # Powód z opisem błędu odczytu.
    assert note_result.note_text == ""
    assert note_result.error_text.startswith("nie udało się odczytać pliku (")
    assert fake_chat_model.calls_count == 0


# --- Długi plik i błąd modelu ---

EDITOR_NOTE_TEXT = CODE_NOTE_TEXT.replace("Startuje robota.", "Cały plik opisany przez redaktora.")


def make_chunk_respond_function(
    prompts_lst: list,
    fail_editor: bool = False,
):
    """Tworzy funkcję odpowiedzi modelu dla długiego pliku: redaktor (system z „redaktorem”) dostaje notatkę pliku, analityk notatkę kawałka z numerem w celu.

    Każde wywołanie dopisuje parę (tekst systemowy, tekst użytkownika) do `prompts_lst`. Z `fail_editor` redaktor zgłasza awarię sieci.
    """
    def respond(messages: list) -> str:
        system_text = messages[0].text
        user_text = messages[1].text
        prompts_lst.append((system_text, user_text))
        if "redaktorem" in system_text:
            if fail_editor:
                raise RuntimeError("awaria sieci")
            return EDITOR_NOTE_TEXT
        chunk_number = re.search(r"To jest kawałek (\d) z", user_text).group(1)
        return CODE_NOTE_TEXT.replace("Startuje robota.", f"Opis kawałka {chunk_number}.")

    return respond


def test_file_note_writes_long_file_in_chunks_and_editor_merges_them(
    tmp_path,
) -> None:
    """Plik dłuższy niż `analysis.chunk_lines` idzie do analityka po kawałkach (z numerami bezwzględnymi), a redaktor składa z nich notatkę pliku."""
    # Limit trzech linii przy ośmiu liniach `main.py` daje kawałki 1-3, 4-5 i 6-8.
    prompts_lst = []
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_chunk_respond_function(prompts_lst))
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    file_note.context.config.chunk_lines = 3
    note_result = file_note.run()

    # Trzy wywołania analityka i jedno redaktora, a notatka pliku pochodzi od redaktora.
    assert len(prompts_lst) == 4
    assert ["redaktorem" in system_text for system_text, user_text in prompts_lst] == [False, False, False, True]
    assert note_result.error_text == ""
    assert "## Cel\nCały plik opisany przez redaktora.\n" in note_result.note_text
    assert read_output_file(file_note, "notatki/pliki/main.py.md") == note_result.note_text

    # Pierwszy kawałek: tylko linie 1-3 z numerami oryginału, jego jednostka i brak notatek poprzednich kawałków.
    first_user_text = prompts_lst[0][1]
    assert "To jest kawałek 1 z 3: linie 1-3 z 8." in first_user_text
    assert "<kod plik=\"main.py\">\n1 | import roboforge\n2 | \n3 | class Robot:\n</kod>" in first_user_text
    assert "- `Robot` (3-5)" in first_user_text
    assert "- `Robot.automation_process` (4-5)" not in first_user_text
    assert "<notatka_kawalka" not in first_user_text

    # Drugi kawałek: linie 4-5, obie jednostki zachodzące na te linie i cel z kawałka pierwszego w kontekście.
    second_user_text = prompts_lst[1][1]
    assert "<kod plik=\"main.py\">\n4 |     def automation_process(self):\n5 |         pass\n</kod>" in second_user_text
    assert "- `Robot.automation_process` (4-5)" in second_user_text
    assert '<notatka_kawalka linie="1-3">\nCel: Opis kawałka 1.' in second_user_text

    # Trzeci kawałek zna cel, czynności i błędy dwóch poprzednich.
    third_user_text = prompts_lst[2][1]
    assert '<notatka_kawalka linie="1-3">' in third_user_text
    assert '<notatka_kawalka linie="4-5">\nCel: Opis kawałka 2.' in third_user_text
    assert "Czynności:\n1. **Start**" in third_user_text

    # Redaktor dostaje notatki wszystkich kawałków z zakresami, jednostki całego pliku i nie dostaje kodu.
    editor_user_text = prompts_lst[3][1]
    assert '<notatka_kawalka nr="1" linie="1-3">' in editor_user_text
    assert '<notatka_kawalka nr="3" linie="6-8">' in editor_user_text
    assert "Opis kawałka 3." in editor_user_text
    assert "- `Robot` (3-5)" in editor_user_text
    assert "<kod" not in editor_user_text

    # Log ma zakresy kawałków.
    assert "main.py: 8 linii - kawałki (3): 1-3, 4-5, 6-8" in read_log_text(file_note)


def test_file_note_does_not_chunk_file_not_longer_than_chunk_lines(
    tmp_path,
) -> None:
    """Plik, który mieści się w `analysis.chunk_lines`, idzie w jednym wywołaniu, a prompt nie ma opisu kawałka."""
    # Plik `main.py` (8 linii) przy limicie 8.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    file_note.context.config.chunk_lines = 8
    note_result = file_note.run()

    # Jedno wywołanie, bez opisu kawałka w prompcie i bez linii o kawałkach w logu.
    assert note_result.error_text == ""
    assert fake_chat_model.calls_count == 1
    assert "Plik jest długi" not in read_user_text(fake_chat_model)
    assert "kawałki (" not in read_log_text(file_note)


def test_file_note_returns_wrong_line_range_to_model_and_saves_corrected_note(
    tmp_path,
) -> None:
    """Zły zakres linii funkcji wraca do modelu jako usterka, a poprawiona notatka jest zapisana bez usterek."""
    # Pierwsza odpowiedź ma zły zakres klasy `Robot` (w kodzie 3-5), druga jest poprawna.
    wrong_note_text = CODE_NOTE_TEXT.replace("- `Robot` (3-5)", "- `Robot` (6-7)")
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[wrong_note_text, CODE_NOTE_TEXT])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    note_result = file_note.run()

    # Dwa wywołania, usterka w prośbie o poprawkę i poprawna notatka w wyniku
    assert fake_chat_model.calls_count == 2
    fix_request_text = "\n".join(message.text for message in fake_chat_model.last_messages_lst)
    assert "[Funkcje] `Robot`: w kodzie ma linie 3-5, a w notatce 6-7." in fix_request_text
    assert note_result.problems_lst == []
    assert "- `Robot` (3-5)" in read_output_file(file_note, "notatki/pliki/main.py.md")


def test_file_note_keeps_line_problems_in_result_when_model_does_not_fix_them(
    tmp_path,
) -> None:
    """Zła linia, której model nie poprawia po wszystkich ponowieniach, zostaje w `problems_lst` wyniku, a notatka jest zapisana."""
    # Model za każdym razem odsyła czynność z linią spoza pliku (`main.py` ma 8 linii).
    wrong_note_text = CODE_NOTE_TEXT.replace("(`Robot`:3)", "(`Robot`:99)")
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[wrong_note_text])
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    note_result = file_note.run()

    # Wywołanie pierwsze i dwa ponowienia, usterka w wyniku, notatka zapisana
    assert fake_chat_model.calls_count == 3
    assert note_result.problems_lst == ["[Czynności] `Robot`:99: linia 99 jest poza plikiem - plik ma 8 linii."]
    assert os.path.isfile(os.path.join(file_note.context.output.output_dir, "notatki", "pliki", "main.py.md"))


def test_file_note_passes_editor_error_through_when_merging_chunks_fails(
    tmp_path,
) -> None:
    """Awaria redaktora po poprawnych kawałkach przechodzi jako `LlmError`, a plik notatki nie powstaje."""
    # Kawałki przechodzą, redaktor zgłasza awarię sieci przy każdej próbie.
    prompts_lst = []
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_chunk_respond_function(prompts_lst, fail_editor=True))
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    file_note.context.config.chunk_lines = 3
    with pytest.raises(_llm.LlmError):
        file_note.run()

    # Nic nie zapisano w katalogu notatek plików.
    notes_dir = os.path.join(file_note.context.output.output_dir, "notatki", "pliki")
    assert not os.path.exists(os.path.join(notes_dir, "main.py.md"))


def test_file_note_passes_model_error_through_and_writes_no_note(
    tmp_path,
) -> None:
    """Błąd modelu przechodzi do wołającego jako `LlmError`, a plik notatki nie powstaje."""
    # Model, którego każde wywołanie kończy się błędem połączenia.
    def fail_with_connection_error(messages: list) -> str:
        raise RuntimeError("awaria sieci")

    # Uruchomienie kończy się błędem modelu.
    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    file_note = make_file_note(tmp_path, fake_chat_model, "main.py")
    with pytest.raises(_llm.LlmError):
        file_note.run()

    # Katalog notatek plików nie istnieje (nic nie zapisano).
    notes_dir = os.path.join(file_note.context.output.output_dir, "notatki", "pliki")
    assert not os.path.exists(notes_dir)


# --- Zgodność z szablonem ---

def test_file_note_header_lines_match_repo_template() -> None:
    """Linie nagłówka notatki pisane przez kod są dokładnie takie jak w `formaty/notatka.md`."""
    # Surowy tekst szablonu z komentarzami `dev:`.
    template_path = os.path.join(REPO_DIR, "formaty", "notatka.md")
    with open(template_path, encoding="utf-8") as template_file:
        template_lines_lst = template_file.read().split("\n")

    # Cztery linie nagłówka stoją w szablonie bez zmian.
    assert _file_note.FileNote.TITLE_TEMPLATE in template_lines_lst
    assert _file_note.FileNote.FILE_LINE_TEMPLATE in template_lines_lst
    assert _file_note.FileNote.ROLE_LINE_TEMPLATE in template_lines_lst
    assert _file_note.FileNote.GENERATED_LINE_TEMPLATE in template_lines_lst
