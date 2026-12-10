"""Wspólne pomocniki testów jednostkowych: ścieżki repozytorium, zapis plików, odczyt logu, przechwycenie ekranu, udawany model, robot testowy i kontekst przebiegu.

Istnieje, bo te same pomocniki były skopiowane w kilku plikach testów, a pliki testów importowały pomocniki z innych
plików testów (np. `test_graph.py` z `test_planner.py` i `test_file_note.py`), przez co zmiana jednego pliku testów
mogła zepsuć inny. Teraz każdy pomocnik ma jedną wersję, a pliki testów zależą tylko od tego modułu i od `fakes.py`.
Warstwa: testy. Pytest go nie zbiera (nazwa nie zaczyna się od `test_`); pliki testów importują go jako
`import tests.helpers as _helpers`.
"""

import os
import re

import decodagents.agents.file_note as _file_note
import decodagents.config as _config
import decodagents.context as _context
import decodagents.model as _model
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.scanner as _scanner
import tests.fakes as _fakes


# --- Ścieżki repozytorium ---

# Katalog główny repozytorium i config, z którym testy uruchamiają prawdziwe klasy
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_CONFIG = os.path.join(REPO_DIR, "config.yaml")


# --- Pliki ---

def write_file(
    file_path: str,
    file_text: str = "x",
) -> None:
    """Zapisuje plik tekstowy pod `file_path` w UTF-8, bez zamiany końców linii, tworząc brakujące katalogi.

    Uwaga: domyślna treść to „x”, bo testy katalogu wyników potrzebują po prostu niepustego pliku.
    """
    # Katalog pliku i zapis tekstu bez zmiany końców linii
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8", newline="") as written_file:
        written_file.write(file_text)


def write_project_file(
    project_root: str,
    relative_path: str,
    file_text: str = "",
) -> None:
    """Zapisuje plik pod ścieżką względną z `/` w katalogu `project_root` (robot, baza wiedzy); domyślnie pusty plik."""
    # Pełna ścieżka pliku zbudowana z części ścieżki względnej
    file_path = os.path.join(project_root, *relative_path.split("/"))
    write_file(file_path, file_text)


def make_project_with_files(
    tmp_path,
    robot_files_dic: dict,
) -> str:
    """Tworzy w `tmp_path` katalog `robot` z plikami z `robot_files_dic` (ścieżka względna z `/` -> tekst) i zwraca jego ścieżkę."""
    # Katalog robota, także gdy słownik plików jest pusty
    project_path = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_path, exist_ok=True)

    # Pliki robota wraz z brakującymi podkatalogami
    for relative_path, file_text in robot_files_dic.items():
        write_project_file(project_path, relative_path, file_text)

    return project_path


def read_output_text(
    context: _context.RunContext,
    relative_path: str,
) -> str:
    """Zwraca tekst pliku z katalogu wyników przebiegu (`context.output`), podanego ścieżką względną z `/`."""
    file_path = os.path.join(context.output.output_dir, *relative_path.split("/"))
    with open(file_path, encoding="utf-8") as output_file:
        output_text = output_file.read()

    return output_text


# --- Log i ekran ---

def read_log_text(
    run_log: _progress.RunLog,
) -> str:
    """Zwraca całą treść pliku `run_log.txt` danego logu przebiegu."""
    with open(run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


def read_log_lines(
    run_log: _progress.RunLog,
) -> list:
    """Zwraca linie pliku `run_log.txt` danego logu przebiegu jako listę napisów bez końców linii."""
    log_lines_lst = read_log_text(run_log).splitlines()

    return log_lines_lst


def capture_printed_lines(
    monkeypatch,
) -> list:
    """Podmienia `print` na funkcję zbierającą wypisane linie jako pary (linia, strumień) i zwraca listę tych par.

    Po co: zastępuje `capsys` i wystarcza do sprawdzenia, co i na który strumień trafia (`None` - ekran, `sys.stderr` - ekran błędów).

    Uwaga: podmiana trwa do końca testu, a lista zapełnia się w trakcie, więc test czyta ją po wykonaniu sprawdzanego kodu.
    """
    # Lista par (linia, strumień) wypisanych w czasie testu
    printed_pairs_lst = []

    # Funkcja zastępująca `print`: odkłada wypisaną linię i strumień na liście zamiast pokazać je na ekranie
    def collect_printed_line(printed_line, file=None, flush=False):
        printed_pairs_lst.append((printed_line, file))

    # Podmiana `print` na tę funkcję
    monkeypatch.setattr("builtins.print", collect_printed_line)

    return printed_pairs_lst


# --- Udawany model i jego odpowiedzi ---

# Notatka bez odsyłaczy do linii i bez pozycji funkcji, poprawna dla każdego pliku robota (testy grafu i przebiegu)
PLAIN_NOTE_TEXT = (
    "## Cel\nOpis pliku.\n\n## Rola w przepływie\nRola pliku.\n\n## Funkcje\nBrak.\n\n"
    "## Czynności\n1. **Start** Robi coś.\n\n## Braki wiedzy\nBrak.\n"
)


def make_fake_chat_model(
    *replies: object,
) -> _fakes.FakeChatModel:
    """Tworzy udawany model, który zwraca podane odpowiedzi po kolei (napis albo para `(tekst, finish_reason)`; po ostatniej powtarza ostatnią)."""
    responses_lst = list(replies)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=responses_lst)

    return fake_chat_model


def make_plan_text(
    framework_line: str = "brak",
    knowledge_text: str = "brak",
) -> str:
    """Zwraca poprawny plan robota: podsumowanie „Robot testowy.”, linia frameworka i sekcja wiedzy (`knowledge_text` to cała jej treść)."""
    plan_text = f"## Podsumowanie\nRobot testowy.\n\n## Framework\n{framework_line}\n\n## Wiedza\n{knowledge_text}\n"

    return plan_text


def make_questions_part(
    places_lst: list[tuple[str, int]],
) -> str:
    """Zwraca część pytań egzaminatora w formie szablonu: po jednym pytaniu na miejsce (plik, linia) z linią `Gdzie w kodzie`."""
    # Pytania numerowane od 1, każde z miejscem odpowiedzi
    questions_text = "## Pytania\n"
    for question_number, (place_path, place_line) in enumerate(places_lst, start=1):
        questions_text += f"{question_number}. Pytanie {question_number}?\n   Gdzie w kodzie: `{place_path}`:{place_line}\n"

    return questions_text


def make_questions_text(
    file_path: str,
) -> str:
    """Zwraca poprawną część pytań egzaminatora dla pliku `file_path`: trzy pytania z miejscem odpowiedzi w linii 1 tego pliku."""
    first_line_places_lst = [(file_path, 1)] * 3
    questions_text = make_questions_part(first_line_places_lst)

    return questions_text


def make_flow_text(
    user_text: str,
) -> str:
    """Zwraca poprawny przebieg dla promptu `user_text` agenta `flow_writer`: każda sekcja szablonu z promptu z jednym zdaniem treści."""
    # Nagłówki sekcji szablonu przebiegu stoją w prompcie pod linią „Szablon odpowiedzi”
    template_text = user_text.split("Szablon odpowiedzi")[1]
    headings_lst = re.findall(r"^## (.+)$", template_text, flags=re.M)
    flow_text = "".join(f"## {heading_text}\nTekst sekcji.\n\n" for heading_text in headings_lst)

    return flow_text


def make_respond_function(
    plan_text: str,
    failing_paths_lst: list | None = None,
    calls_lst: list | None = None,
):
    """Tworzy funkcję odpowiedzi udawanego modelu: plan dla planisty, poprawny przebieg dla autora przebiegów, poprawne pytania dla egzaminatora, poprawna notatka dla analityka, `Brak uwag.` dla recenzenta, błąd analityka dla plików z `failing_paths_lst`.

    Po co: testy grafu, przebiegu programu i technologii uruchamiają wszystkich agentów jednym udawanym modelem.

    Uwaga: planista jest rozpoznawany po bloku `<mapa_projektu>` w prompcie, autor przebiegów po bloku `<notatki>`,
    egzaminator i recenzent po „egzaminatorem” i „recenzentem” w instrukcji systemowej, a plik po bloku `<kod plik="...">`.
    Każde wywołanie dopisuje do `calls_lst` wpis `plan`, `przebieg`, `pytania:<ścieżka>`, `recenzja:<ścieżka>` albo samą
    ścieżkę pliku (analityk); dopisywanie do listy jest bezpieczne przy równoległych wywołaniach.
    """
    failing_paths_lst = failing_paths_lst or []
    calls_lst = calls_lst if calls_lst is not None else []

    def respond(messages: list) -> str:
        # Planista i autor przebiegów nie dostają kodu pliku
        user_text = messages[1].text
        if "<mapa_projektu>" in user_text:
            calls_lst.append("plan")
            return plan_text
        if "<notatki>" in user_text:
            calls_lst.append("przebieg")
            return make_flow_text(user_text)

        # Egzaminator, recenzent i analityk dostają kod jednego pliku
        file_path = user_text.split('<kod plik="')[1].split('"')[0]
        if "egzaminatorem" in messages[0].text:
            calls_lst.append(f"pytania:{file_path}")
            return make_questions_text(file_path)
        if "recenzentem" in messages[0].text:
            calls_lst.append(f"recenzja:{file_path}")
            return "## Uwagi\nBrak uwag.\n"
        calls_lst.append(file_path)
        if file_path in failing_paths_lst:
            raise RuntimeError("awaria sieci")
        return PLAIN_NOTE_TEXT

    return respond


# --- Kontekst przebiegu ---

def make_graph_context(
    project_root: str,
    fake_chat_model: _fakes.FakeChatModel,
    technologies_lst: list | None = None,
) -> _context.RunContext:
    """Tworzy prawdziwy kontekst przebiegu robota `project_root` (config repozytorium, katalog wyników, log bez ekranu), w którym profile `medium` i `small` używają udawanego modelu.

    Po co: agenci dostają prawdziwe prompty, szablony i wiedzę z repozytorium, a test nie potrzebuje sieci ani kluczy.

    Uwaga: obie nazwy profili dostają ten sam udawany model, więc test nie zależy od przypisania agentów do profili
    w configu. Gdy podano `technologies_lst`, zastępuje ona listę technologii z configu (np. dla technologii testowej).
    """
    # Config repozytorium (z własną listą technologii, jeśli podano), katalog wyników i log, który nie pisze na ekran
    config = _config.Config(REPO_CONFIG)
    config.run()
    if technologies_lst:
        config.technologies_lst = technologies_lst

    output = _output.OutputDir(project_root)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)

    # Kontekst z wiedzą, promptami i `Generation`; oba profile modeli zastąpione udawanym modelem
    graph_context = _context.RunContext(config, run_log, output)
    graph_context.run()
    graph_context.model_client.models_dic["medium"] = fake_chat_model
    graph_context.model_client.models_dic["small"] = fake_chat_model

    return graph_context


# --- Robot testowy agentów ---

# Robot testowy: kod z frameworkiem, plik pomocniczy z hasłem w kodzie, config, zależności, sekret i pusty plik
MAIN_TEXT = 'import roboforge\n\nclass Robot:\n    def automation_process(self):\n        pass\n\nif __name__ == "__main__":\n    Robot()\n'
HELPER_TEXT = 'API_TOKEN = "abc123tajne"\n\ndef help_me():\n    return 1\n'
AGENT_ROBOT_FILES_DIC = {
    "main.py": MAIN_TEXT,
    "src/helper.py": HELPER_TEXT,
    "src/__init__.py": "",
    "config.yml": "adres: https://omni\n",
    "requirements.txt": "roboforge\n",
    ".env": "HASLO=tajne\n",
}


def make_plan() -> _model.Plan:
    """Zwraca plan robota testowego: framework roboforge i jego plik wiedzy jako wiedza całego robota (bez `technologie/python.md`)."""
    roboforge_knowledge_lst = ["frameworki/roboforge.md"]
    plan = _model.Plan(
        summary_text="Robot testowy z frameworkiem.",
        framework_name="roboforge",
        framework_knowledge_path="frameworki/roboforge.md",
        knowledge_paths_lst=roboforge_knowledge_lst,
    )

    return plan


def find_source_file(
    project_map: _model.ProjectMap,
    relative_path: str,
) -> _model.SourceFile:
    """Zwraca plik o ścieżce `relative_path` z mapy projektu albo `None`, gdy go tam nie ma."""
    found_file = next((source_file for source_file in project_map.files_lst if source_file.relative_path == relative_path), None)

    return found_file


def make_file_note(
    tmp_path,
    fake_chat_model: _fakes.FakeChatModel,
    relative_path: str,
    plan: _model.Plan | None = None,
) -> _file_note.FileNote:
    """Tworzy robota z `AGENT_ROBOT_FILES_DIC`, skanuje go i zwraca `FileNote` dla pliku `relative_path` z prawdziwym kontekstem i udawanym modelem.

    Po co: testy agentów pracujących na jednym pliku (`FileNote`, `Examiner`) potrzebują tego samego robota, kontekstu i mapy projektu.
    """
    # Robot w katalogu tymczasowym i kontekst z udawanym modelem w obu profilach
    robot_path = make_project_with_files(tmp_path, AGENT_ROBOT_FILES_DIC)
    context = make_graph_context(robot_path, fake_chat_model)

    # Mapa projektu ze skanu, plan (domyślnie `make_plan`) i plik do opisania
    project_map = _scanner.ProjectScanner(context.config, robot_path, context.output.output_dir).run()
    robot_plan = plan if plan is not None else make_plan()
    source_file = find_source_file(project_map, relative_path)
    file_note = _file_note.FileNote(context, project_map, robot_plan, source_file)

    return file_note
