"""Testy `decodagents/agents/planner.py`: odczyt i kontrola planu (`PlanCheck`) oraz `Planner` na udawanym modelu."""

import datetime
import os

import pytest

import decodagents.agents.planner as _planner
import decodagents.config as _config
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.scanner as _scanner
import tests.fakes as _fakes


REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO_CONFIG = os.path.join(REPO_DIR, "config.yaml")

# Robot testowy: kod z frameworkiem, plik pomocniczy, config, zależności z hasłem w adresie, sekret i pusty plik.
MAIN_TEXT = 'import roboforge\n\nclass Robot:\n    def automation_process(self):\n        pass\n\nif __name__ == "__main__":\n    Robot()\n'
ROBOT_FILES_DIC = {
    "main.py": MAIN_TEXT,
    "src/helper.py": "def help_me():\n    return 1\n",
    "src/__init__.py": "",
    "config.yml": "adres: https://omni\n",
    "requirements.txt": "roboforge @ git+https://user:tajnehaslo@github.com/x/roboforge.git\nselenium\n",
    ".env": "HASLO=tajne\n",
}

# Pliki, które dostają notatkę, i pliki wiedzy z repozytorium używane w testach
NOTE_PATHS_LST = ["config.yml", "main.py", "src/helper.py"]
KNOWLEDGE_PATHS_LST = ["frameworki/roboforge.md", "technologie/python.md"]
ROBOFORGE_LINE = "roboforge - wiedza: frameworki/roboforge.md"


# --- Pomocniki ---

def write_file(
    file_path: str,
    file_text: str,
) -> None:
    """Zapisuje plik tekstowy pod `file_path` jako UTF-8, tworząc brakujące katalogi."""
    # Katalog pliku i zapis tekstu bez zmiany końców linii.
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8", newline="") as written_file:
        written_file.write(file_text)


def make_file_entry(
    note_path: str,
    hint_text: str = "Opis pliku.",
    knowledge_text: str = "brak",
) -> str:
    """Zwraca podsekcję planu dla jednego pliku: nagłówek `###`, linię `Wskazówka:` i linię `Wiedza:`."""
    # Linie `Wskazówka:` i `Wiedza:` pojawiają się tylko dla niepustych wartości.
    entry_text = f"### {note_path}\n"
    if hint_text:
        entry_text += f"Wskazówka: {hint_text}\n"
    if knowledge_text:
        entry_text += f"Wiedza: {knowledge_text}\n"

    return entry_text


def make_plan_text(
    note_paths_lst: list[str],
    framework_line: str = "brak",
    knowledge_text: str = "brak",
    order_text: str | None = None,
    files_text: str | None = None,
) -> str:
    """Zwraca poprawny plan dla plików `note_paths_lst`; `order_text` i `files_text` zastępują listę kolejności i podsekcje plików."""
    # Lista kolejności i podsekcje plików, jeśli test ich nie podał.
    if order_text is None:
        order_lines_lst = [f"{position}. `{note_path}`" for position, note_path in enumerate(note_paths_lst, 1)]
        order_text = "\n".join(order_lines_lst)
    if files_text is None:
        entries_lst = [make_file_entry(note_path, f"Opis pliku {note_path}.", knowledge_text) for note_path in note_paths_lst]
        files_text = "\n".join(entries_lst)

    # Cztery sekcje planu w kolejności szablonu.
    plan_text = (
        f"## Podsumowanie\nRobot testowy.\n\n## Framework\n{framework_line}\n\n"
        f"## Kolejność czytania\n{order_text}\n\n## Pliki\n{files_text}"
    )

    return plan_text


def make_plan_check() -> _planner.PlanCheck:
    """Tworzy kontrolę planu z szablonem z repozytorium, plikami do notatek z `NOTE_PATHS_LST` i plikami wiedzy z `KNOWLEDGE_PATHS_LST`."""
    template = _formats.Template(os.path.join(REPO_DIR, "formaty", "plan.md"))
    template.load()
    plan_check = _planner.PlanCheck(template, NOTE_PATHS_LST, KNOWLEDGE_PATHS_LST)

    return plan_check


def make_planner(
    tmp_path,
    fake_chat_model: _fakes.FakeChatModel,
    robot_files_dic: dict = ROBOT_FILES_DIC,
) -> _planner.Planner:
    """Tworzy robota z plików `robot_files_dic`, skanuje go i zwraca `Planner` z prawdziwym kontekstem, w którym agent `planner` używa udawanego modelu."""
    # Pliki robota w katalogu tymczasowym.
    robot_path = os.path.join(str(tmp_path), "robot")
    for relative_path, file_text in robot_files_dic.items():
        write_file(os.path.join(robot_path, *relative_path.split("/")), file_text)

    # Prawdziwy config, katalog wyników, log bez ekranu i kontekst z promptami oraz wiedzą z repozytorium.
    config = _config.Config(REPO_CONFIG)
    config.run()
    output = _output.OutputDir(robot_path)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)
    context = _context.RunContext(config, run_log, output)
    context.run()

    # Agent `planner` używa w configu profilu `medium`; w jego miejsce wchodzi udawany model.
    context.model_client.models_dic["medium"] = fake_chat_model

    # Mapa projektu ze skanu i planista.
    project_map = _scanner.ProjectScanner(config, robot_path, output.output_dir).run()
    planner = _planner.Planner(context, project_map)

    return planner


def read_robot_output(
    planner: _planner.Planner,
    relative_path: str,
) -> str:
    """Zwraca tekst pliku z katalogu wyników robota planisty (ścieżka względna z `/`)."""
    # Ścieżka pliku w katalogu wyników i jego treść.
    output_dir = planner.context.output.output_dir
    file_path = os.path.join(output_dir, *relative_path.split("/"))
    with open(file_path, encoding="utf-8") as read_file:
        file_text = read_file.read()

    return file_text


# --- PlanCheck: odczyt poprawnego planu ---

def test_plan_check_accepts_valid_plan_and_reads_it() -> None:
    """Poprawny plan nie ma problemów, a odczyt daje podsumowanie, framework, kolejność, wskazówki i wiedzę każdego pliku."""
    # Plan z frameworkiem, kolejnością jak w mapie i jedną wiedzą dla każdego pliku.
    plan_check = make_plan_check()
    plan_text = make_plan_text(NOTE_PATHS_LST, ROBOFORGE_LINE, "frameworki/roboforge.md, technologie/python.md")

    # Kontrola nie zgłasza problemów, a odczyt zwraca wszystkie dane planu.
    plan = plan_check.read(plan_text)
    assert plan_check.check(plan_text) == []
    assert plan.summary_text == "Robot testowy."
    assert plan.framework_name == "roboforge"
    assert plan.framework_knowledge_path == "frameworki/roboforge.md"
    assert plan.reading_order_lst == NOTE_PATHS_LST
    assert plan.hints_dic["main.py"] == "Opis pliku main.py."
    assert plan.knowledge_paths_dic["main.py"] == ["frameworki/roboforge.md", "technologie/python.md"]
    assert plan.plan_text == plan_text


def test_plan_check_reads_word_brak_as_no_framework_and_no_knowledge() -> None:
    """Słowo `brak` w frameworku i w liniach `Wiedza:` jest poprawne i daje puste wartości."""
    # Plan bez frameworka i bez wiedzy.
    plan_check = make_plan_check()
    plan_text = make_plan_text(NOTE_PATHS_LST)

    # Brak problemów, puste pole frameworka i puste listy wiedzy.
    plan = plan_check.read(plan_text)
    assert plan_check.check(plan_text) == []
    assert plan.framework_name == ""
    assert plan.framework_knowledge_path == ""
    assert plan.knowledge_paths_dic == {"config.yml": [], "main.py": [], "src/helper.py": []}


def test_plan_check_joins_hint_split_over_lines_and_skips_duplicate_knowledge() -> None:
    """Wskazówka w kilku liniach jest łączona spacjami, a powtórzona ścieżka wiedzy zostaje raz."""
    # Podsekcje: plik z wskazówką w dwóch liniach i powtórzoną wiedzą, pozostałe pliki zwykłe.
    split_entry = "### main.py\nWskazówka: Pierwsza część\ndruga część.\nWiedza: technologie/python.md, technologie/python.md\n"
    other_entries_lst = [make_file_entry("config.yml"), make_file_entry("src/helper.py")]
    files_text = "\n".join([split_entry] + other_entries_lst)
    plan_text = make_plan_text(NOTE_PATHS_LST, files_text=files_text)

    # Odczyt łączy wskazówkę i usuwa powtórzenie; powtórzenie nie jest problemem.
    plan_check = make_plan_check()
    plan = plan_check.read(plan_text)
    assert plan_check.check(plan_text) == []
    assert plan.hints_dic["main.py"] == "Pierwsza część druga część."
    assert plan.knowledge_paths_dic["main.py"] == ["technologie/python.md"]


# --- PlanCheck: usterki ---

@pytest.mark.parametrize(
    "framework_line, expected_problem_part",
    [
        ("roboforge - wiedza: frameworki/nie_ma.md", "plik wiedzy `frameworki/nie_ma.md` nie istnieje"),
        ("roboforge", "ma mieć postać"),
        ("", "brak linii"),
        ("brak\nroboforge - wiedza: frameworki/roboforge.md", "dokładnie jedna linia"),
    ],
)
def test_plan_check_reports_bad_framework_and_reads_no_framework(
    framework_line: str,
    expected_problem_part: str,
) -> None:
    """Zła linia frameworka (nieznany plik wiedzy, zła postać, brak linii, dwie linie) jest zgłoszona, a odczyt traktuje robota jak bez frameworka."""
    # Plan ze złą sekcją Framework i poprawnymi pozostałymi.
    plan_check = make_plan_check()
    plan_text = make_plan_text(NOTE_PATHS_LST, framework_line)

    # Jeden problem z oczekiwanym opisem; framework pusty.
    problems_lst = plan_check.check(plan_text)
    plan = plan_check.read(plan_text)
    assert len(problems_lst) == 1
    assert expected_problem_part in problems_lst[0]
    assert plan.framework_name == ""
    assert plan.framework_knowledge_path == ""


@pytest.mark.parametrize(
    "order_text, expected_problem_part, expected_order_lst",
    [
        ("1. `main.py`\n2. `main.py`\n3. `config.yml`\n4. `src/helper.py`", "`main.py` występuje dwa razy", ["main.py", "config.yml", "src/helper.py"]),
        ("1. `main.py`\n2. `nie_ma.py`\n3. `config.yml`\n4. `src/helper.py`", "`nie_ma.py` nie jest na liście", ["main.py", "config.yml", "src/helper.py"]),
        ("1. main.py\n2. `config.yml`\n3. `src/helper.py`", "linia `1. main.py` ma mieć postać", ["config.yml", "src/helper.py", "main.py"]),
        ("1. `main.py`", "brak pliku `config.yml`", ["main.py", "config.yml", "src/helper.py"]),
    ],
)
def test_plan_check_reports_bad_reading_order_and_reads_it_tolerantly(
    order_text: str,
    expected_problem_part: str,
    expected_order_lst: list[str],
) -> None:
    """Powtórzony, obcy i źle zapisany plik oraz brak plików w kolejności są zgłoszone, a odczyt zostawia każdy plik z notatką raz (brakujące na końcu)."""
    # Plan ze złą kolejnością czytania.
    plan_check = make_plan_check()
    plan_text = make_plan_text(NOTE_PATHS_LST, order_text=order_text)

    # Co najmniej jeden problem z oczekiwanym opisem; kolejność poprawiona tolerancyjnie.
    problems_lst = plan_check.check(plan_text)
    plan = plan_check.read(plan_text)
    assert any(expected_problem_part in problem_text for problem_text in problems_lst)
    assert plan.reading_order_lst == expected_order_lst


@pytest.mark.parametrize(
    "files_text, expected_problem_part",
    [
        ("### config.yml\nWskazówka: A.\nWiedza: brak\n\n### main.py\nWskazówka: B.\nWiedza: brak\n", "brak podsekcji `### src/helper.py`"),
        ("### config.yml\nWskazówka: A.\nWiedza: brak\n\n### main.py\nWskazówka: B.\nWiedza: brak\n\n### src/helper.py\nWskazówka: C.\nWiedza: brak\n\n### obcy.py\nWskazówka: D.\nWiedza: brak\n", "podsekcja `### obcy.py` nie dotyczy"),
        ("### config.yml\nWskazówka: A.\nWiedza: brak\n\n### config.yml\nWskazówka: A.\nWiedza: brak\n\n### main.py\nWskazówka: B.\nWiedza: brak\n\n### src/helper.py\nWskazówka: C.\nWiedza: brak\n", "podsekcja `### config.yml` występuje dwa razy"),
        ("### config.yml\nWiedza: brak\n\n### main.py\nWskazówka: B.\nWiedza: brak\n\n### src/helper.py\nWskazówka: C.\nWiedza: brak\n", "`### config.yml` nie ma linii `Wskazówka:`"),
        ("### config.yml\nWskazówka: A.\n\n### main.py\nWskazówka: B.\nWiedza: brak\n\n### src/helper.py\nWskazówka: C.\nWiedza: brak\n", "`### config.yml` nie ma linii `Wiedza:`"),
        ("### config.yml\nWskazówka: A.\nWiedza: frameworki/nie_ma.md\n\n### main.py\nWskazówka: B.\nWiedza: brak\n\n### src/helper.py\nWskazówka: C.\nWiedza: brak\n", "plik wiedzy `frameworki/nie_ma.md` nie istnieje"),
    ],
)
def test_plan_check_reports_file_section_problems(
    files_text: str,
    expected_problem_part: str,
) -> None:
    """Brak i nadmiar podsekcji, powtórzenie, brak linii `Wskazówka:` albo `Wiedza:` i nieznany plik wiedzy są zgłoszone, a odczyt ma wpis dla każdego pliku."""
    # Plan ze złą sekcją Pliki.
    plan_check = make_plan_check()
    plan_text = make_plan_text(NOTE_PATHS_LST, files_text=files_text)

    # Dokładnie jeden problem z oczekiwanym opisem; każdy plik z notatką ma wskazówkę i listę wiedzy (może pustą).
    problems_lst = plan_check.check(plan_text)
    plan = plan_check.read(plan_text)
    assert len(problems_lst) == 1
    assert expected_problem_part in problems_lst[0]
    assert sorted(plan.hints_dic) == NOTE_PATHS_LST
    assert sorted(plan.knowledge_paths_dic) == NOTE_PATHS_LST


def test_plan_check_drops_unknown_knowledge_path_but_keeps_known_one() -> None:
    """Nieznana ścieżka wiedzy znika z planu, a znana z tej samej linii zostaje."""
    # Linia wiedzy z jedną znaną i jedną nieznaną ścieżką dla pliku `config.yml`.
    config_entry = make_file_entry("config.yml", "A.", "frameworki/nie_ma.md, technologie/python.md")
    other_entries_lst = [make_file_entry("main.py"), make_file_entry("src/helper.py")]
    files_text = "\n".join([config_entry] + other_entries_lst)
    plan_text = make_plan_text(NOTE_PATHS_LST, files_text=files_text)

    # Zgłoszona jedna nieznana ścieżka; w planie zostaje znana.
    plan_check = make_plan_check()
    plan = plan_check.read(plan_text)
    assert len(plan_check.check(plan_text)) == 1
    assert plan.knowledge_paths_dic["config.yml"] == ["technologie/python.md"]


# --- Planner ---

def test_planner_writes_plan_file_and_returns_plan(
    tmp_path,
) -> None:
    """Planista woła model raz, zapisuje plan z nagłówkiem od kodu w `notatki/_robocze/plan.md` i zwraca odczytany plan bez usterek."""
    # Model zwraca poprawny plan z frameworkiem.
    plan_text = make_plan_text(NOTE_PATHS_LST, ROBOFORGE_LINE, "frameworki/roboforge.md")
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[plan_text])
    planner = make_planner(tmp_path, fake_chat_model)
    plan = planner.run()

    # Plik planu: nagłówek z nazwą robota i dzisiejszą datą, potem sekcje modelu; ten sam tekst jest w planie.
    saved_text = read_robot_output(planner, "notatki/_robocze/plan.md")
    expected_header = f"# Plan: robot\n\nWygenerowano: {datetime.date.today().isoformat()}\n\n## Podsumowanie\n"
    assert saved_text.startswith(expected_header)
    assert plan.plan_text == saved_text

    # Plan: framework, kolejność i wskazówki; bez usterek, jedno wywołanie modelu i wpis w logu.
    assert plan.framework_name == "roboforge"
    assert plan.reading_order_lst == NOTE_PATHS_LST
    assert plan.hints_dic["src/helper.py"] == "Opis pliku src/helper.py."
    assert planner.problems_lst == []
    assert fake_chat_model.calls_count == 1
    assert "planner: plan zapisany: " in read_robot_output(planner, "notatki/_robocze/run_log.txt")


def test_planner_prompt_has_map_masked_dependencies_and_knowledge_paths_without_code(
    tmp_path,
) -> None:
    """Prompt zawiera mapę z jednostkami, punkty wejścia, zależności z zamaskowanym hasłem, ścieżki wiedzy i wiedzę ogólną, a nie zawiera kodu ani sekretów."""
    # Uruchomienie planisty z poprawnym planem.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[make_plan_text(NOTE_PATHS_LST)])
    planner = make_planner(tmp_path, fake_chat_model)
    planner.run()

    # Wiadomości pierwszego i jedynego wywołania: systemowa i użytkownika.
    system_text = fake_chat_model.last_messages_lst[0].text
    user_text = fake_chat_model.last_messages_lst[1].text
    assert "Jesteś planistą" in system_text

    # Mapa: plik z rolą, liczbą linii i jednostkami, punkt wejścia, pominięte pliki z rolami (sekret tylko jako metadana).
    assert "- `main.py` - rola: kod - linii: 8 - jednostki: Robot, Robot.automation_process" in user_text
    assert "- `main.py` - blok if __name__" in user_text
    assert "- `src/__init__.py` - rola: kod" in user_text
    assert "- `.env` - rola: sekret" in user_text

    # Zależności z zamaskowanym hasłem w adresie; sekret i kod robota nie trafiają do promptu.
    assert "roboforge @ git+https://user:***@github.com/x/roboforge.git" in user_text
    assert "tajnehaslo" not in user_text
    assert "HASLO" not in user_text
    assert "def automation_process" not in user_text

    # Spis plików wiedzy, wiedza ogólna i szablon planu.
    assert "- frameworki/roboforge.md" in user_text
    assert "<wiedza_ogolna>" in user_text
    assert "## Kolejność czytania" in user_text


def test_planner_skips_dependency_content_above_size_limit(
    tmp_path,
) -> None:
    """Plik zależności większy niż `analysis.max_file_size_kb` trafia do promptu bez treści, z adnotacją."""
    # Limit zmniejszony do zera, więc każdy niepusty plik zależności jest za duży.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[make_plan_text(NOTE_PATHS_LST)])
    planner = make_planner(tmp_path, fake_chat_model)
    planner.context.config.max_file_size_kb = 0
    planner.run()

    # Adnotacja zamiast treści zależności.
    user_text = fake_chat_model.last_messages_lst[1].text
    assert "Plik `requirements.txt`:\n(treść pominięta: plik ma 0 KB, a limit to 0 KB)" in user_text
    assert "roboforge @" not in user_text


def test_planner_asks_for_fix_when_plan_has_problems(
    tmp_path,
) -> None:
    """Plan z brakującą podsekcją wraca do modelu z opisem problemu, a poprawiony plan kończy bez usterek."""
    # Pierwsza odpowiedź bez podsekcji pliku `src/helper.py`, druga poprawna.
    bad_files_text = make_file_entry("config.yml") + "\n" + make_file_entry("main.py")
    bad_plan_text = make_plan_text(NOTE_PATHS_LST, files_text=bad_files_text)
    good_plan_text = make_plan_text(NOTE_PATHS_LST)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[bad_plan_text, good_plan_text])
    planner = make_planner(tmp_path, fake_chat_model)
    plan = planner.run()

    # Dwa wywołania; prośba o poprawę zawiera opis problemu; plan kompletny, bez usterek.
    fix_request_text = fake_chat_model.last_messages_lst[-1].text
    assert fake_chat_model.calls_count == 2
    assert "brak podsekcji `### src/helper.py`" in fix_request_text
    assert plan.hints_dic["src/helper.py"] == "Opis pliku src/helper.py."
    assert planner.problems_lst == []


def test_planner_keeps_going_with_leftover_problems(
    tmp_path,
) -> None:
    """Gdy usterka zostaje po wszystkich poprawkach, planista zwraca plan z pustą wskazówką i zapisuje usterkę w `problems_lst`."""
    # Model zawsze zwraca plan bez podsekcji pliku `src/helper.py` (pierwsza odpowiedź i dwie poprawki).
    bad_files_text = make_file_entry("config.yml") + "\n" + make_file_entry("main.py")
    bad_plan_text = make_plan_text(NOTE_PATHS_LST, files_text=bad_files_text)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[bad_plan_text])
    planner = make_planner(tmp_path, fake_chat_model)
    plan = planner.run()

    # Trzy odpowiedzi, plan z pustą wskazówką brakującego pliku, usterka na liście i plik planu zapisany.
    assert fake_chat_model.calls_count == 3
    assert plan.hints_dic["src/helper.py"] == ""
    assert plan.hints_dic["main.py"] == "Opis pliku."
    assert planner.problems_lst == ["Pliki: brak podsekcji `### src/helper.py`."]
    assert os.path.isfile(os.path.join(planner.context.output.output_dir, "notatki", "_robocze", "plan.md"))


def test_planner_stops_with_clear_error_when_model_fails(
    tmp_path,
) -> None:
    """Błąd modelu po wyczerpaniu ponowień kończy się `PlannerError` z wyjaśnieniem skutku, a pliku planu nie ma."""
    # Model, którego każde wywołanie kończy się błędem połączenia.
    def fail_with_connection_error(messages: list) -> str:
        raise RuntimeError("awaria sieci")

    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    planner = make_planner(tmp_path, fake_chat_model)

    # Planista zatrzymuje przebieg komunikatem z przyczyną i skutkiem.
    with pytest.raises(_planner.PlannerError) as error_info:
        planner.run()
    assert "Plan robota nie powstał" in str(error_info.value)
    assert "awaria sieci" in str(error_info.value)
    assert "fałszywe braki wiedzy" in str(error_info.value)

    # Plik planu nie powstał.
    plan_path = os.path.join(planner.context.output.output_dir, "notatki", "_robocze", "plan.md")
    assert not os.path.exists(plan_path)


def test_planner_does_not_call_model_without_note_files(
    tmp_path,
) -> None:
    """Robot bez plików do notatek (tylko pusty plik kodu) dostaje pusty plan bez wywołania modelu i z wpisem w logu."""
    # Robot z jednym pustym plikiem `main.py`.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    empty_robot_files_dic = {"main.py": ""}
    planner = make_planner(tmp_path, fake_chat_model, empty_robot_files_dic)
    plan = planner.run()

    # Model nie był wołany, plan jest pusty, a log mówi dlaczego.
    log_text = read_robot_output(planner, "notatki/_robocze/run_log.txt")
    assert fake_chat_model.calls_count == 0
    assert plan.hints_dic == {}
    assert plan.reading_order_lst == []
    assert "planner: brak plików do notatek - plan nie jest pisany" in log_text


# --- Zgodność z szablonem ---

def test_planner_header_and_plan_check_markers_match_repo_template() -> None:
    """Linie nagłówka planisty i znaczniki linii planu są dokładnie takie jak w `formaty/plan.md`."""
    # Surowy tekst szablonu z komentarzami `dev:`.
    template_path = os.path.join(REPO_DIR, "formaty", "plan.md")
    with open(template_path, encoding="utf-8") as template_file:
        template_text = template_file.read()
    template_lines_lst = template_text.split("\n")

    # Nagłówek pisany przez kod to dwie linie szablonu, a znaczniki linii planu są w opisach sekcji.
    assert _planner.Planner.TITLE_TEMPLATE in template_lines_lst
    assert _planner.Planner.GENERATED_TEMPLATE in template_lines_lst
    assert f"\n{_planner.PlanCheck.HINT_MARKER} " in template_text
    assert f"\n{_planner.PlanCheck.KNOWLEDGE_MARKER} " in template_text
    assert _planner.PlanCheck.FRAMEWORK_KNOWLEDGE_MARKER in template_text
    assert f"słowo: {_planner.PlanCheck.NO_VALUE}" in template_text
