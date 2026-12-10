"""Testy `decodagents/run.py`: pełny przebieg na małym robocie, błędy użytkownika na starcie, błąd w trakcie i Ctrl+C."""

import os
import shutil
import sys

import yaml

import decodagents.llm as _llm
import decodagents.run as _run
import decodagents.tools as _tools
import tests.fakes as _fakes
from tests.unit.test_file_note import PLAIN_NOTE_TEXT
from tests.unit.test_graph import make_flow_text, make_questions_text
from tests.unit.test_planner import make_plan_text


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


def make_project(
    tmp_path,
) -> str:
    """Tworzy w `tmp_path` mały katalog robota z jednym plikiem i zwraca jego ścieżkę."""
    project_path = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_path)
    with open(os.path.join(project_path, "main.py"), "w", encoding="utf-8") as robot_file:
        robot_file.write("print('robot')\n")

    return project_path


def make_project_with_files(
    tmp_path,
    robot_files_dic: dict,
) -> str:
    """Tworzy w `tmp_path` katalog robota z plikami z `robot_files_dic` (ścieżka względna z `/` -> tekst) i zwraca jego ścieżkę."""
    # Katalog robota.
    project_path = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_path)

    # Pliki robota wraz z brakującymi podkatalogami.
    for relative_path, file_text in robot_files_dic.items():
        file_path = os.path.join(project_path, *relative_path.split("/"))
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8", newline="") as robot_file:
            robot_file.write(file_text)

    return project_path


def read_log_lines(
    project_path: str,
) -> list:
    """Zwraca linie pliku `run_log.txt` z katalogu wyników robota `project_path`."""
    log_file_path = os.path.join(project_path, "decodagents_notes", "notatki", "_robocze", "run_log.txt")
    with open(log_file_path, encoding="utf-8") as log_file:
        log_lines_lst = log_file.read().splitlines()

    return log_lines_lst


def capture_printed_lines(
    monkeypatch,
) -> list:
    """Podmienia `print` na funkcję zbierającą wypisane linie jako pary (linia, strumień) i zwraca listę tych par.

    Podmiana trwa do końca testu. Zastępuje `capsys`, bo wystarcza do sprawdzenia, co i na który strumień trafia.
    """
    # Lista par (linia, strumień) wypisanych w czasie testu
    printed_lines_lst = []

    # Funkcja zastępująca `print`: odkłada wypisaną linię i strumień na liście zamiast pokazać je na ekranie
    def collect_printed_line(printed_line, file=None, flush=False):
        printed_pair = (printed_line, file)
        printed_lines_lst.append(printed_pair)

    # Podmiana `print` na tę funkcję
    monkeypatch.setattr("builtins.print", collect_printed_line)

    return printed_lines_lst


def use_fake_planner_model(
    monkeypatch,
) -> _fakes.FakeChatModel:
    """Podmienia tworzenie klientów modeli na udawany model, który zwraca poprawny plan robota i poprawne notatki plików, i zwraca ten model.

    Podmiana trwa do końca testu. Przebieg woła model planisty i analityka, a test nie ma kluczy ani sieci.
    Planista jest rozpoznawany po bloku `<mapa_projektu>` w prompcie, autor przebiegów po bloku `<notatki>`, egzaminator po „egzaminatorem” w systemie (trzy pytania), recenzent po „recenzentem” w systemie (`Brak uwag.`); każde inne wywołanie dostaje notatkę.
    """
    # Udawany model: plan robota bez frameworka dla planisty, notatka bez odsyłaczy dla analityka, brak uwag dla recenzenta.
    plan_text = make_plan_text()

    def respond(messages):
        if "<mapa_projektu>" in messages[1].text:
            reply_text = plan_text
        elif "<notatki>" in messages[1].text:
            reply_text = make_flow_text(messages[1].text)
        elif "egzaminatorem" in messages[0].text:
            reply_text = make_questions_text(messages[1].text.split('<kod plik="')[1].split('"')[0])
        elif "recenzentem" in messages[0].text:
            reply_text = "## Uwagi\nBrak uwag.\n"
        else:
            reply_text = PLAIN_NOTE_TEXT
        return reply_text

    fake_chat_model = _fakes.FakeChatModel(respond_function=respond)

    # Funkcja zastępująca tworzenie klienta modelu: każdy profil dostaje ten sam udawany model.
    def create_fake_model(self, profile_name):
        return fake_chat_model

    # Podmiana na czas testu.
    monkeypatch.setattr(_llm.ModelClient, "_create_model", create_fake_model)

    return fake_chat_model


# --- Poprawny przebieg ---

def test_run_creates_output_and_log_for_valid_project(tmp_path, monkeypatch):
    # Uruchomienie programu na małym robocie z domyślnym configiem repozytorium i udawanym modelem plannera.
    project_path = make_project(tmp_path)
    use_fake_planner_model(monkeypatch)
    decodagents_run = _run.DecodagentsRun(project_path)
    exit_code = decodagents_run.run()

    # Sprawdzenie, czy program zakończył się sukcesem i użył configu leżącego obok `main.py`.
    assert exit_code == 0
    assert os.path.samefile(decodagents_run.config_path, REPO_CONFIG)

    # Sprawdzenie układu wyników: znacznik w `notatki/`, log w `_robocze/` i brak osobnej tabeli zużycia.
    notes_dir = os.path.join(project_path, "decodagents_notes", "notatki")
    assert os.path.isfile(os.path.join(notes_dir, ".decodagents_output"))
    assert os.path.isfile(os.path.join(notes_dir, "_robocze", "run_log.txt"))
    assert not os.path.exists(os.path.join(notes_dir, "_robocze", "zuzycie.md"))
    assert os.path.isfile(os.path.join(notes_dir, "pliki", "main.py.md"))

    # Sprawdzenie logu: etap `main` z początkiem i końcem, parametry przebiegu i miejsce wyników.
    log_lines_lst = read_log_lines(project_path)
    assert log_lines_lst[0].endswith("main: start")
    assert any(f"main: robot: {project_path}, config: " in log_line and ", wyniki: " in log_line for log_line in log_lines_lst)
    assert any("main: koniec (" in log_line for log_line in log_lines_lst)

    # Sprawdzenie logu: etap `scan` z początkiem i końcem oraz technologia robota i liczby plików w podsumowaniu.
    assert any(log_line.endswith("scan: start") for log_line in log_lines_lst)
    assert any("scan: koniec (" in log_line for log_line in log_lines_lst)
    assert any(log_line.endswith("podsumowanie: technologia: python, pliki: 1 (do notatek 1, sekrety 0, puste 0)") for log_line in log_lines_lst)

    # Sprawdzenie logu: etap `planner` z początkiem i końcem oraz podsumowanie planu (robot bez frameworka, bez usterek).
    assert any(log_line.endswith("planner: start") for log_line in log_lines_lst)
    assert any("planner: koniec (" in log_line for log_line in log_lines_lst)
    assert any(log_line.endswith("podsumowanie: framework: brak") for log_line in log_lines_lst)
    assert any(log_line.endswith("podsumowanie: notatki: 1 z 1 plików, bez notatki: 0 (powody: index.md, sekcja Pokrycie)") for log_line in log_lines_lst)
    assert any("podsumowanie: wywołania modelu: 5, tokeny wej./wyj.: " in log_line for log_line in log_lines_lst)

    # Sprawdzenie logu: etap `flows` z końcem; robot bez frameworka ma jeden przebieg.
    assert any("flows: koniec (" in log_line for log_line in log_lines_lst)
    assert os.path.isfile(os.path.join(notes_dir, "przebieg.md"))

    # Sprawdzenie logu i plików: etap `index` z końcem, indeks na górze wyników i pytania kontrolne w `notatki/`.
    assert any("index: koniec (" in log_line for log_line in log_lines_lst)
    assert os.path.isfile(os.path.join(project_path, "decodagents_notes", "index.md"))
    assert os.path.isfile(os.path.join(notes_dir, "pytania_kontrolne.md"))
    assert log_lines_lst[-1].endswith(f"podsumowanie: gotowe - wyniki: {os.path.join(project_path, 'decodagents_notes')}")


def test_run_copies_starting_prompt_to_output_top(tmp_path, monkeypatch):
    # Uruchomienie programu na małym robocie z domyślnym configiem repozytorium i udawanym modelem plannera.
    project_path = make_project(tmp_path)
    use_fake_planner_model(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Odczyt szablonu z repozytorium i jego kopii z katalogu wyników.
    template_path = os.path.join(os.path.dirname(REPO_CONFIG), "formaty", "starting_prompt.md")
    copied_path = os.path.join(project_path, "decodagents_notes", "starting_prompt.md")
    with open(template_path, encoding="utf-8") as template_file:
        template_text = template_file.read()
    with open(copied_path, encoding="utf-8") as copied_file:
        copied_text = copied_file.read()

    # Sprawdzenie, czy kopia leży na górze katalogu wyników i jest taka sama jak szablon bez komentarzy dla dewelopera.
    assert exit_code == 0
    assert "dev:" in template_text
    assert "dev:" not in copied_text
    assert copied_text == _tools.remove_dev_comments(template_text)


def test_run_again_on_same_project_succeeds(tmp_path, monkeypatch):
    # Dwa uruchomienia programu na tym samym robocie z udawanym modelem plannera.
    project_path = make_project(tmp_path)
    use_fake_planner_model(monkeypatch)
    first_exit_code = _run.DecodagentsRun(project_path).run()
    second_exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie, czy drugi przebieg przeszedł nad wynikami pierwszego, a log zaczyna się od nowa.
    log_lines_lst = read_log_lines(project_path)
    assert first_exit_code == 0
    assert second_exit_code == 0
    assert log_lines_lst[0].endswith("main: start")
    assert sum(1 for log_line in log_lines_lst if log_line.endswith("main: start")) == 1


def test_run_writes_scan_summary_to_log(tmp_path, monkeypatch):
    # Robot z kodem z blokiem `__main__`, skryptem uruchamiającym, sekretem i pustym plikiem `__init__.py`.
    robot_files_dic = {
        "main.py": 'if __name__ == "__main__":\n    print(1)\n',
        "run.bat": "python main.py\n",
        ".env": "HASLO=tajne\n",
        "src/__init__.py": "",
    }
    project_path = make_project_with_files(tmp_path, robot_files_dic)
    use_fake_planner_model(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie podsumowania skanu w jednej linii: technologia, liczba plików, w tym do notatek, sekrety i puste.
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 0
    assert any(log_line.endswith("podsumowanie: technologia: python, pliki: 4 (do notatek 2, sekrety 1, puste 1)") for log_line in log_lines_lst)
    assert any(log_line.endswith("podsumowanie: notatki: 2 z 2 plików, bez notatki: 0 (powody: index.md, sekcja Pokrycie)") for log_line in log_lines_lst)

    # Sprawdzenie, czy treść sekretu nie trafiła do logu, a ostatnia linia nadal wskazuje wyniki.
    assert not any("tajne" in log_line for log_line in log_lines_lst)
    assert log_lines_lst[-1].endswith("podsumowanie: gotowe - wyniki: " + os.path.join(project_path, "decodagents_notes"))


def test_run_summary_counts_files_without_note(tmp_path, monkeypatch):
    # Robot z dwoma plikami kodu; model analityka zgłasza awarię dla jednego z nich.
    project_path = make_project_with_files(tmp_path, {"a.py": "x = 1\n", "b.py": "y = 2\n"})
    fake_chat_model = use_fake_planner_model(monkeypatch)
    respond_function = fake_chat_model.respond_function

    def respond_or_fail(messages):
        if '<kod plik="b.py"' in messages[1].text:
            raise RuntimeError("awaria sieci")
        return respond_function(messages)

    fake_chat_model.respond_function = respond_or_fail
    exit_code = _run.DecodagentsRun(project_path).run()

    # Przebieg kończy się sukcesem, a podsumowanie liczy tylko notatki z tekstem.
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 0
    assert any(log_line.endswith("podsumowanie: notatki: 1 z 2 plików, bez notatki: 1 (powody: index.md, sekcja Pokrycie)") for log_line in log_lines_lst)


# --- Błędy użytkownika na starcie ---

def test_run_refuses_missing_project_and_creates_nothing(tmp_path, monkeypatch):
    # Zbieranie linii wypisywanych na ekran i uruchomienie programu na katalogu, którego nie ma.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    missing_project_path = os.path.join(str(tmp_path), "nie_ma_takiego_robota")
    exit_code = _run.DecodagentsRun(missing_project_path).run()

    # Sprawdzenie, czy program zakończył się błędem z jedną czytelną linią na ekranie błędów i niczego nie utworzył.
    assert exit_code == 1
    assert printed_lines_lst == [(f"BŁĄD: Nie znaleziono katalogu robota: {missing_project_path}", sys.stderr)]
    assert not os.path.exists(missing_project_path)


def test_run_refuses_broken_config_before_touching_output(tmp_path, monkeypatch):
    # Config z literówką w nazwie klucza najwyższego poziomu.
    project_path = make_project(tmp_path)
    broken_config_path = os.path.join(str(tmp_path), "config.yaml")
    with open(broken_config_path, "w", encoding="utf-8") as config_file:
        config_file.write("llmm: {}\n")

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu z tym configiem.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path, broken_config_path).run()

    # Sprawdzenie, czy błąd configu jest pokazany jedną linią i czy katalog wyników nie powstał.
    printed_line, printed_stream = printed_lines_lst[0]
    assert exit_code == 1
    assert len(printed_lines_lst) == 1
    assert printed_stream is sys.stderr
    assert printed_line.startswith("BŁĄD: ")
    assert "KeyError: 'llm'" in printed_line
    assert not os.path.exists(os.path.join(project_path, "decodagents_notes"))


def test_run_refuses_foreign_output_dir_and_keeps_it(tmp_path, monkeypatch):
    # Katalog `decodagents_notes` z cudzym plikiem, bez znacznika.
    project_path = make_project(tmp_path)
    foreign_file_path = os.path.join(project_path, "decodagents_notes", "wazne.txt")
    os.makedirs(os.path.dirname(foreign_file_path))
    with open(foreign_file_path, "w", encoding="utf-8") as foreign_file:
        foreign_file.write("nie kasować")

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Odczyt cudzego pliku po próbie uruchomienia programu.
    with open(foreign_file_path, encoding="utf-8") as foreign_file:
        foreign_text = foreign_file.read()

    # Sprawdzenie, czy program odmówił jedną linią, a cudzy plik został nietknięty.
    printed_line, printed_stream = printed_lines_lst[0]
    assert exit_code == 1
    assert printed_stream is sys.stderr
    assert "nie został utworzony przez ten program" in printed_line
    assert foreign_text == "nie kasować"


def test_run_refuses_missing_starting_prompt_template(tmp_path, monkeypatch):
    # Config skopiowany do katalogu, obok którego nie ma katalogu `formaty`.
    project_path = make_project(tmp_path)
    config_dir = os.path.join(str(tmp_path), "repo")
    os.makedirs(config_dir)
    copied_config_path = os.path.join(config_dir, "config.yaml")
    shutil.copyfile(REPO_CONFIG, copied_config_path)

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu z tym configiem.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path, copied_config_path).run()

    # Sprawdzenie, czy program odmówił jedną linią z nazwą szablonu, a katalog wyników nie dostał kopii.
    printed_line, printed_stream = printed_lines_lst[0]
    assert exit_code == 1
    assert len(printed_lines_lst) == 1
    assert printed_stream is sys.stderr
    assert "Nie znaleziono szablonu starting_prompt.md" in printed_line
    assert not os.path.exists(os.path.join(project_path, "decodagents_notes", "starting_prompt.md"))


# --- Błąd w trakcie przebiegu ---

def test_run_logs_unexpected_error_with_traceback(tmp_path, monkeypatch):
    # Funkcja zastępująca krok przebiegu: zgłasza nieoczekiwany błąd.
    def fail_with_runtime_error(self):
        raise RuntimeError("awaria")

    # Podmiana kroku `_write_parameters` na tę funkcję na czas testu.
    monkeypatch.setattr(_run.DecodagentsRun, "_write_parameters", fail_with_runtime_error)

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    project_path = make_project(tmp_path)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie, czy w logu jest linia błędu, traceback i przerwanie etapu, a podsumowanie zużycia mimo to powstało.
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 1
    assert any(log_line.endswith("main: BŁĄD: RuntimeError: awaria") for log_line in log_lines_lst)
    assert any(log_line.startswith("Traceback") for log_line in log_lines_lst)
    assert any("main: przerwany po" in log_line for log_line in log_lines_lst)
    assert any("podsumowanie: wywołania modelu: 0" in log_line for log_line in log_lines_lst)

    # Sprawdzenie ekranu: jest linia błędu i wskazanie pliku logu, ale nie ma tracebacku.
    screen_lines_lst = [printed_line for printed_line, printed_stream in printed_lines_lst]
    assert any("BŁĄD: RuntimeError: awaria" in screen_line for screen_line in screen_lines_lst)
    assert any("szczegóły w logu" in screen_line for screen_line in screen_lines_lst)
    assert not any("Traceback" in screen_line for screen_line in screen_lines_lst)


def test_run_reports_project_without_recognized_technology(tmp_path, monkeypatch):
    # Robot z samą dokumentacją: żadna włączona technologia go nie rozpozna.
    robot_files_dic = {"uwagi.md": "# Uwagi\n"}
    project_path = make_project_with_files(tmp_path, robot_files_dic)

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie logu: błąd technologii z tracebackiem, przerwany etap `scan`, brak podsumowania skanu i brak linii "gotowe".
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 1
    assert any("main: BŁĄD: TechnologyError: Żadna technologia z config.yaml nie rozpoznała projektu" in log_line for log_line in log_lines_lst)
    assert any(log_line.startswith("Traceback") for log_line in log_lines_lst)
    assert any("scan: przerwany po" in log_line for log_line in log_lines_lst)
    assert not any("podsumowanie: technologia" in log_line or "podsumowanie: notatki" in log_line for log_line in log_lines_lst)
    assert not any("gotowe" in log_line for log_line in log_lines_lst)

    # Sprawdzenie ekranu: jest linia błędu i wskazanie pliku logu, ale nie ma tracebacku.
    screen_lines_lst = [printed_line for printed_line, printed_stream in printed_lines_lst]
    assert any("BŁĄD: TechnologyError" in screen_line for screen_line in screen_lines_lst)
    assert any("szczegóły w logu" in screen_line for screen_line in screen_lines_lst)
    assert not any("Traceback" in screen_line for screen_line in screen_lines_lst)


def test_run_reports_empty_technology_in_one_screen_line_without_traceback(tmp_path, monkeypatch):
    # Kopia configu z włączoną tylko pustą technologią UiPath, z katalogami `formaty`, `prompts` i `wiedza` obok niej.
    repo_dir = os.path.dirname(REPO_CONFIG)
    config_dir = os.path.join(str(tmp_path), "repo")
    for directory_name in ["formaty", "prompts", "wiedza"]:
        shutil.copytree(os.path.join(repo_dir, directory_name), os.path.join(config_dir, directory_name))
    config_content_dic = yaml.safe_load(open(REPO_CONFIG, encoding="utf-8").read())
    config_content_dic["technologies"] = ["uipath"]
    copied_config_path = os.path.join(config_dir, "config.yaml")
    with open(copied_config_path, "w", encoding="utf-8") as config_file:
        yaml.safe_dump(config_content_dic, config_file, allow_unicode=True)

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu na małym robocie.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    project_path = make_project(tmp_path)
    exit_code = _run.DecodagentsRun(project_path, copied_config_path).run()

    # Sprawdzenie ekranu: jedna linia błędu z komunikatem technologii i wskazanie logu, bez tracebacku.
    screen_lines_lst = [printed_line for printed_line, printed_stream in printed_lines_lst]
    error_lines_lst = [screen_line for screen_line in screen_lines_lst if "BŁĄD: NotImplementedError" in screen_line]
    assert exit_code == 1
    assert len(error_lines_lst) == 1
    assert "detect" in error_lines_lst[0]
    assert any("szczegóły w logu" in screen_line for screen_line in screen_lines_lst)
    assert not any("Traceback" in screen_line for screen_line in screen_lines_lst)

    # Sprawdzenie logu: traceback jest tylko w pliku.
    log_lines_lst = read_log_lines(project_path)
    assert any(log_line.startswith("Traceback") for log_line in log_lines_lst)


def test_run_reports_keyboard_interrupt_with_exit_code_130(tmp_path, monkeypatch):
    # Funkcja zastępująca krok przebiegu: zgłasza przerwanie z klawiatury.
    def interrupt_from_keyboard(self):
        raise KeyboardInterrupt()

    # Podmiana kroku `_write_parameters` na tę funkcję na czas testu.
    monkeypatch.setattr(_run.DecodagentsRun, "_write_parameters", interrupt_from_keyboard)

    # Uruchomienie programu na małym robocie.
    project_path = make_project(tmp_path)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie kodu wyjścia i wpisu w logu; po przerwaniu nie ma linii "gotowe".
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 130
    assert any(log_line.endswith("main: przerwano (Ctrl+C)") for log_line in log_lines_lst)
    assert not any("gotowe" in log_line for log_line in log_lines_lst)


def test_run_stops_before_notes_when_planner_cannot_get_plan(tmp_path, monkeypatch):
    # Model, którego każde wywołanie kończy się błędem połączenia.
    def fail_with_connection_error(messages):
        raise RuntimeError("awaria sieci")

    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    monkeypatch.setattr(_llm.ModelClient, "_create_model", lambda self, profile_name: fake_chat_model)

    # Zbieranie linii wypisywanych na ekran i uruchomienie programu na małym robocie.
    printed_lines_lst = capture_printed_lines(monkeypatch)
    project_path = make_project(tmp_path)
    exit_code = _run.DecodagentsRun(project_path).run()

    # Sprawdzenie logu: skan skończony, planista przerwany, błąd z wyjaśnieniem skutku, brak podsumowania planu i linii "gotowe".
    log_lines_lst = read_log_lines(project_path)
    assert exit_code == 1
    assert any("scan: koniec (" in log_line for log_line in log_lines_lst)
    assert any("planner: przerwany po" in log_line for log_line in log_lines_lst)
    assert any("main: BŁĄD: PlannerError: Plan robota nie powstał" in log_line for log_line in log_lines_lst)
    assert not any("podsumowanie: framework:" in log_line for log_line in log_lines_lst)
    assert not any("gotowe" in log_line for log_line in log_lines_lst)

    # Sprawdzenie ekranu: jest linia błędu z wyjaśnieniem i wskazanie pliku logu.
    screen_lines_lst = [printed_line for printed_line, printed_stream in printed_lines_lst]
    assert any("fałszywe braki wiedzy" in screen_line for screen_line in screen_lines_lst)
    assert any("szczegóły w logu" in screen_line for screen_line in screen_lines_lst)
