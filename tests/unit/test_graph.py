"""Testy `decodagents/graph.py`: graf przebiegu z węzłami `scan`, `planner`, `file_note`, `flows`, `examiner` i `index` uruchomiony na kopii projektu przykładowego, na udawanym modelu."""

import os
import re
import shutil
import threading
import time

import pytest

import decodagents.agents.planner as _planner
import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.technologies.base as _base
import tests.fakes as _fakes
from tests.unit.test_file_note import PLAIN_NOTE_TEXT
from tests.unit.test_planner import make_plan_text


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")

# Pliki projektu przykładowego, które dostają notatkę
EXAMPLE_NOTE_PATHS_LST = ["config.yml", "main.py", "run.bat", "src/pomocnik.py", "src/raport.py", "src/wspolne.py"]


# --- Pomocniki ---

def make_flow_text(
    user_text: str,
) -> str:
    """Zwraca poprawny przebieg dla promptu `user_text` agenta `flow_writer`: każda sekcja szablonu z prompu z jednym zdaniem treści."""
    # Nagłówki sekcji szablonu przebiegu stoją w prompcie pod linią „Szablon odpowiedzi”
    template_text = user_text.split("Szablon odpowiedzi")[1]
    headings_lst = re.findall(r"^## (.+)$", template_text, flags=re.M)
    flow_text = "".join(f"## {heading_text}\nTekst sekcji.\n\n" for heading_text in headings_lst)

    return flow_text


def make_questions_text(
    file_path: str,
) -> str:
    """Zwraca poprawną część pytań egzaminatora dla pliku `file_path`: trzy pytania z miejscem odpowiedzi w linii 1 tego pliku."""
    questions_text = "## Pytania\n" + "".join(f"{number}. Pytanie {number}?\n   Gdzie w kodzie: `{file_path}`:1\n" for number in (1, 2, 3))

    return questions_text


def make_respond_function(
    plan_text: str,
    failing_paths_lst: list | None = None,
    calls_lst: list | None = None,
):
    """Tworzy funkcję odpowiedzi udawanego modelu: plan dla planisty, poprawny przebieg dla autora przebiegów, poprawne pytania dla egzaminatora, poprawna notatka dla analityka, `Brak uwag.` dla recenzenta, błąd analityka dla plików z `failing_paths_lst`.

    Planista jest rozpoznawany po bloku `<mapa_projektu>` w prompcie, autor przebiegów po bloku `<notatki>` (w `calls_lst` wpis
    `przebieg`), egzaminator i recenzent po „egzaminatorem” i „recenzentem” w systemie, a plik po bloku
    `<kod plik="...">`. Każde wywołanie dopisuje `plan`, ścieżkę pliku (analityk) albo `recenzja:<ścieżka>` do `calls_lst`,
    które jest bezpieczne przy równoległych wywołaniach.
    """
    failing_paths_lst = failing_paths_lst or []
    calls_lst = calls_lst if calls_lst is not None else []

    def respond(messages: list) -> str:
        user_text = messages[1].text
        if "<mapa_projektu>" in user_text:
            calls_lst.append("plan")
            return plan_text
        if "<notatki>" in user_text:
            calls_lst.append("przebieg")
            return make_flow_text(user_text)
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


def make_graph_context(
    project_root: str,
    fake_chat_model: _fakes.FakeChatModel,
    technologies_lst: list | None = None,
) -> _context.RunContext:
    """Tworzy prawdziwy kontekst przebiegu robota `project_root` (config repozytorium, log bez ekranu), w którym agenci z profili `medium` (planista, analityk, autor przebiegów) i `small` (egzaminator) używają udawanego modelu.

    Gdy podano `technologies_lst`, zastępuje ona listę technologii z configu repozytorium (np. dla technologii testowej).
    """
    # Config repozytorium (z własną listą technologii, jeśli podano), katalog wyników i log, który nie pisze na ekran.
    config = _config.Config(REPO_CONFIG)
    config.run()
    if technologies_lst:
        config.technologies_lst = technologies_lst
    output = _output.OutputDir(project_root)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)

    # Kontekst z wiedzą, promptami i `Generation`; agenci mają w configu profile `medium` i `small`.
    graph_context = _context.RunContext(config, run_log, output)
    graph_context.run()
    graph_context.model_client.models_dic["medium"] = fake_chat_model
    graph_context.model_client.models_dic["small"] = fake_chat_model

    return graph_context


def read_log_text(
    graph_context: _context.RunContext,
) -> str:
    """Zwraca treść pliku logu przebiegu z kontekstu."""
    with open(graph_context.run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


def copy_example_project(
    tmp_path,
) -> str:
    """Kopiuje projekt przykładowy do `tmp_path` (log powstaje w katalogu robota, więc nie w repozytorium) i zwraca jego ścieżkę."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", "python")
    project_root = os.path.join(str(tmp_path), "robot")
    shutil.copytree(example_root, project_root)

    return project_root


# --- Węzły scan, planner, file_note, flows, examiner i index ---

def test_run_scans_example_project_and_plans_it_into_state(
    tmp_path,
) -> None:
    """Graf zapisuje w stanie końcowym katalog robota, mapę projektu, plan i notatki, a w logu etapy `scan` i `planner` z początkiem i końcem."""
    # Graf uruchomiony na kopii projektu przykładowego z modelem zwracającym poprawny plan i poprawne notatki.
    project_root = copy_example_project(tmp_path)
    calls_lst = []
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_respond_function(make_plan_text(), calls_lst=calls_lst))
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Stan końcowy: katalog robota, mapa z technologią Python, sześcioma plikami do notatek i ich kolejnością czytania oraz plan robota.
    project_map = graph_state["project_map"]
    project_plan = graph_state["plan"]
    assert graph_state["project_root"] == project_root
    assert project_map.technology_name == "python"
    assert len(project_map.note_files_lst) == 6
    assert sorted(project_map.reading_order_lst) == EXAMPLE_NOTE_PATHS_LST
    assert project_plan.summary_text == "Robot testowy."
    assert graph_state.get("problems_lst", []) == []
    assert sorted(calls_lst) == sorted(
        ["plan", "przebieg"] + EXAMPLE_NOTE_PATHS_LST
        + [f"recenzja:{note_path}" for note_path in EXAMPLE_NOTE_PATHS_LST] + [f"pytania:{note_path}" for note_path in EXAMPLE_NOTE_PATHS_LST]
    )

    # Log: oba etapy zaczynają się i kończą z czasem, a plan jest zapisany w katalogu wyników.
    log_text = read_log_text(graph_context)
    assert "scan: start" in log_text
    assert "scan: koniec (" in log_text
    assert "planner: start" in log_text
    assert "planner: koniec (" in log_text
    assert os.path.isfile(os.path.join(graph_context.output.output_dir, "notatki", "_robocze", "plan.md"))


def test_run_passes_scan_error_through_unchanged(
    tmp_path,
) -> None:
    """Robot bez rozpoznanej technologii kończy graf tym samym `TechnologyError`, log zapisuje przerwanie etapu `scan`, a model nie jest wołany."""
    # Robot z samą dokumentacją.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    with open(os.path.join(project_root, "uwagi.md"), "w", encoding="utf-8") as notes_file:
        notes_file.write("# Uwagi\n")

    # Uruchomienie grafu musi zgłosić błąd technologii bez opakowywania.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    graph_context = make_graph_context(project_root, fake_chat_model)
    with pytest.raises(_base.TechnologyError):
        _graph.RunGraph(graph_context).run(project_root)

    # Log: etap `scan` został przerwany, a planista nie ruszył.
    log_text = read_log_text(graph_context)
    assert "scan: przerwany po" in log_text
    assert "planner: start" not in log_text
    assert fake_chat_model.calls_count == 0


def test_run_stops_at_planner_error_when_model_fails(
    tmp_path,
) -> None:
    """Błąd modelu w planiście kończy graf `PlannerError`, a log zapisuje przerwanie etapu `planner` (po udanym skanie)."""
    # Model, którego każde wywołanie kończy się błędem połączenia.
    def fail_with_connection_error(messages: list) -> str:
        raise RuntimeError("awaria sieci")

    # Uruchomienie grafu na kopii projektu przykładowego.
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    graph_context = make_graph_context(project_root, fake_chat_model)
    with pytest.raises(_planner.PlannerError):
        _graph.RunGraph(graph_context).run(project_root)

    # Log: skan skończony, etap `planner` przerwany.
    log_text = read_log_text(graph_context)
    assert "scan: koniec (" in log_text
    assert "planner: przerwany po" in log_text


def test_run_adds_planner_problems_to_state_with_prefix(
    tmp_path,
) -> None:
    """Usterka planu, która została po poprawkach, trafia do `problems_lst` stanu z prefiksem `[planner]`, a przebieg idzie dalej."""
    # Model zawsze zwraca plan z nieistniejącym plikiem wiedzy, a notatki poprawne.
    bad_plan_text = make_plan_text(knowledge_text="- `systemy/nie_ma.md`")
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_respond_function(bad_plan_text))

    # Uruchomienie grafu: plan jest, a usterka jest w stanie.
    project_root = copy_example_project(tmp_path)
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)
    assert graph_state["plan"].knowledge_paths_lst == []
    assert graph_state["problems_lst"] == ["[planner] Wiedza: plik `systemy/nie_ma.md` nie istnieje w spisie plików wiedzy."]


def test_run_writes_one_note_per_file_into_state_and_notes_dir(
    tmp_path,
) -> None:
    """Węzły `file_note` dopisują do `notes_lst` jedną notatkę na plik w kolejności czytania, a notatki leżą w `notatki/pliki/`."""
    # Graf na kopii projektu przykładowego z poprawnym modelem.
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_respond_function(make_plan_text()))
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Sześć notatek bez błędów, w kolejności czytania z mapy, z tekstem zapisanym na dysku.
    notes_lst = graph_state["notes_lst"]
    assert [note_result.relative_path for note_result in notes_lst] == graph_state["project_map"].reading_order_lst
    assert all(note_result.error_text == "" for note_result in notes_lst)
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki", "pliki")
    for note_path in EXAMPLE_NOTE_PATHS_LST:
        assert os.path.isfile(os.path.join(notes_dir, *note_path.split("/")) + ".md")


def test_run_writes_reports_after_all_file_notes(
    tmp_path,
) -> None:
    """Węzeł `index` po wszystkich `file_note` zapisuje `braki_wiedzy.md` i `uwagi_recenzji.md` w `notatki/` (przy notatkach bez braków i uwag - z informacją o ich braku)."""
    # Graf na kopii projektu przykładowego z poprawnym modelem
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(respond_function=make_respond_function(make_plan_text()))
    graph_context = make_graph_context(project_root, fake_chat_model)
    _graph.RunGraph(graph_context).run(project_root)

    # Oba raporty na dysku, z informacją o braku pozycji
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki")
    with open(os.path.join(notes_dir, "braki_wiedzy.md"), encoding="utf-8") as gaps_file:
        assert "Autorzy notatek nie zgłosili braków wiedzy." in gaps_file.read()
    with open(os.path.join(notes_dir, "uwagi_recenzji.md"), encoding="utf-8") as remarks_file:
        assert "Recenzent nie miał uwag do żadnej notatki." in remarks_file.read()
    assert "reports: braki wiedzy: 0 plików" in read_log_text(graph_context)


def test_run_writes_flows_after_all_file_notes_and_before_index(
    tmp_path,
) -> None:
    """Węzeł `flows` rusza po wszystkich `file_note` (model autora przebiegów dostaje wycinki wszystkich sześciu notatek) i przed `index`; robot bez frameworka ma `przebieg.md`."""
    # Graf na kopii projektu przykładowego; prompt autora przebiegów zapamiętany z wywołań modelu
    project_root = copy_example_project(tmp_path)
    flow_prompts_lst = []
    respond_function = make_respond_function(make_plan_text())

    def respond(messages: list) -> str:
        if "<notatki>" in messages[1].text:
            flow_prompts_lst.append(messages[1].text)
        return respond_function(messages)

    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Jeden przebieg zbudowany z notatek wszystkich sześciu plików i zapisany na dysku
    assert len(flow_prompts_lst) == 1
    assert flow_prompts_lst[0].count("<notatka plik=") == 6
    assert os.path.isfile(os.path.join(graph_context.output.output_dir, "notatki", "przebieg.md"))
    assert graph_state.get("problems_lst", []) == []

    # Etap `flows` kończy się przed raportami
    log_text = read_log_text(graph_context)
    assert log_text.index("flows: koniec (") < log_text.index("index: koniec (")


def test_run_collects_questions_for_every_note_with_text_into_state(
    tmp_path,
) -> None:
    """Węzły `examiner` dopisują do `questions_lst` jedną parę (plik, pytania) na notatkę z tekstem, a plik z błędem notatki nie dostaje pytań."""
    # Graf na kopii projektu przykładowego; jeden plik bez notatki (awaria analityka)
    project_root = copy_example_project(tmp_path)
    respond_function = make_respond_function(make_plan_text(), failing_paths_lst=["src/raport.py"])
    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond_function))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Pięć par: dla każdego pliku z notatką, bez pliku z błędem; pytania są tekstem modelu
    questions_lst = graph_state["questions_lst"]
    assert sorted(path for path, _text in questions_lst) == sorted(path for path in EXAMPLE_NOTE_PATHS_LST if path != "src/raport.py")
    assert all("Gdzie w kodzie:" in text for _path, text in questions_lst)


def test_run_keeps_notes_and_flows_when_examiner_fails(
    tmp_path,
) -> None:
    """Awaria modelu egzaminatora nie psuje grafu: notatki, przebieg i raporty powstają, pytań nie ma, a awarie są w `problems_lst`."""
    # Model, który zawodzi tylko przy egzaminatorze (jego prompt nie ma notatek, ma kod w `<kod`)
    respond_function = make_respond_function(make_plan_text())

    def respond(messages: list) -> str:
        if "egzaminatorem" in messages[0].text:
            raise RuntimeError("awaria sieci")
        return respond_function(messages)

    project_root = copy_example_project(tmp_path)
    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Notatki, przebieg i raporty są; pytań brak; po jednym problemie na plik
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki")
    assert len(graph_state["notes_lst"]) == 6
    assert os.path.isfile(os.path.join(notes_dir, "przebieg.md"))
    assert os.path.isfile(os.path.join(notes_dir, "braki_wiedzy.md"))
    assert graph_state.get("questions_lst", []) == []
    assert len(graph_state["problems_lst"]) == 6
    assert all(problem.startswith("[examiner] ") for problem in graph_state["problems_lst"])


def test_run_writes_index_and_questions_after_all_examiners(
    tmp_path,
) -> None:
    """Węzeł `index` rusza po wszystkich `examiner`: `index.md` na górze wyników linkuje sześć notatek, a `pytania_kontrolne.md` ma blok każdego pliku."""
    # Graf na kopii projektu przykładowego z poprawnym modelem
    project_root = copy_example_project(tmp_path)
    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=make_respond_function(make_plan_text())))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Indeks na górze wyniku ze wszystkimi notatkami i przebiegiem planu; pytania sześciu plików w kolejności czytania
    with open(os.path.join(graph_context.output.output_dir, "index.md"), encoding="utf-8") as index_file:
        index_text = index_file.read()
    for note_path in EXAMPLE_NOTE_PATHS_LST:
        assert f"[{note_path}](notatki/pliki/{note_path}.md)" in index_text
    with open(os.path.join(graph_context.output.output_dir, "notatki", "pytania_kontrolne.md"), encoding="utf-8") as questions_file:
        questions_text = questions_file.read()
    assert [line[3:] for line in questions_text.split("\n") if line.startswith("## ")] == graph_state["project_map"].reading_order_lst

    # Etap `index` kończy się po etapie `flows`
    log_text = read_log_text(graph_context)
    assert log_text.index("flows: koniec (") < log_text.index("index: koniec (")


def test_run_writes_index_with_coverage_when_every_note_fails(
    tmp_path,
) -> None:
    """Gdy żaden plik nie ma notatki z tekstem, graf idzie z `flows` prosto do `index`: indeks z `Pokrycie` powstaje, a egzaminatorów i przebiegów nie ma."""
    # Model, który zawodzi przy każdym pliku robota
    project_root = copy_example_project(tmp_path)
    respond_function = make_respond_function(make_plan_text(), failing_paths_lst=EXAMPLE_NOTE_PATHS_LST)
    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond_function))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Indeks z powodem braku notatki każdego pliku; pliku przebiegu nie ma, pytania z informacją o braku
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki")
    with open(os.path.join(graph_context.output.output_dir, "index.md"), encoding="utf-8") as index_file:
        index_text = index_file.read()
    assert index_text.count("bez notatki: LlmError") == 6
    assert "## Kolejność czytania\n\nBrak.\n" in index_text
    assert not os.path.exists(os.path.join(notes_dir, "przebieg.md"))
    with open(os.path.join(notes_dir, "pytania_kontrolne.md"), encoding="utf-8") as questions_file:
        assert "Nie ułożono pytań kontrolnych." in questions_file.read()
    assert graph_state.get("questions_lst", []) == []


def test_run_keeps_notes_and_reports_when_flow_fails(
    tmp_path,
) -> None:
    """Awaria modelu przy przebiegu nie psuje przebiegu grafu: notatki i raporty powstają, a awaria jest w `problems_lst` stanu."""
    # Model, który zawodzi tylko przy autorze przebiegów
    respond_function = make_respond_function(make_plan_text())

    def respond(messages: list) -> str:
        if "<notatki>" in messages[1].text:
            raise RuntimeError("awaria sieci")
        return respond_function(messages)

    project_root = copy_example_project(tmp_path)
    graph_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond))
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Notatki i raporty są, przebiegu nie ma, awaria zgłoszona w stanie
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki")
    assert len(graph_state["notes_lst"]) == 6
    assert os.path.isfile(os.path.join(notes_dir, "braki_wiedzy.md"))
    assert not os.path.exists(os.path.join(notes_dir, "przebieg.md"))
    assert len(graph_state["problems_lst"]) == 1
    assert graph_state["problems_lst"][0].startswith("[flow_writer] przebieg: ")


def test_run_keeps_other_notes_when_one_file_fails(
    tmp_path,
) -> None:
    """Awaria modelu przy jednym pliku daje jego `NoteResult` z błędem, wpis w `problems_lst` i linię w logu, a pozostałe pliki dostają notatki."""
    # Model, który dla jednego pliku zgłasza awarię sieci przy każdej próbie.
    project_root = copy_example_project(tmp_path)
    respond_function = make_respond_function(make_plan_text(), failing_paths_lst=["src/raport.py"])
    fake_chat_model = _fakes.FakeChatModel(respond_function=respond_function)
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Pięć notatek poprawnych i jedna z błędem, bez notatki tego pliku na dysku.
    notes_dic = {note_result.relative_path: note_result for note_result in graph_state["notes_lst"]}
    assert len(notes_dic) == 6
    assert notes_dic["src/raport.py"].note_text == ""
    assert notes_dic["src/raport.py"].error_text.startswith("LlmError")
    assert [path for path, note_result in notes_dic.items() if note_result.error_text == ""] == [path for path in notes_dic if path != "src/raport.py"]
    notes_dir = os.path.join(graph_context.output.output_dir, "notatki", "pliki")
    assert not os.path.exists(os.path.join(notes_dir, "src", "raport.py.md"))
    assert os.path.isfile(os.path.join(notes_dir, "src", "pomocnik.py.md"))

    # Problem w stanie i linia błędu w logu.
    assert len(graph_state["problems_lst"]) == 1
    assert graph_state["problems_lst"][0].startswith("[analyst] src/raport.py: LlmError")
    assert "analyst: BŁĄD: LlmError" in read_log_text(graph_context)


def test_run_limits_parallel_file_notes_to_max_concurrency(
    tmp_path,
) -> None:
    """Liczba jednocześnie pisanych notatek nie przekracza `llm.max_concurrency` z configu, a przy limicie 2 notatki naprawdę idą parami."""
    # Model, który liczy jednoczesne wywołania analityka i chwilę czeka, żeby wywołania na siebie zachodziły.
    concurrency_dic = {"now": 0, "max": 0}
    concurrency_lock = threading.Lock()
    plan_text = make_plan_text()
    respond_function = make_respond_function(plan_text)

    def respond_slowly(messages: list) -> str:
        if "<mapa_projektu>" in messages[1].text:
            return respond_function(messages)
        with concurrency_lock:
            concurrency_dic["now"] += 1
            concurrency_dic["max"] = max(concurrency_dic["max"], concurrency_dic["now"])
        time.sleep(0.05)
        with concurrency_lock:
            concurrency_dic["now"] -= 1
        return respond_function(messages)

    # Graf z limitem dwóch wywołań naraz.
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(respond_function=respond_slowly)
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_context.config.max_concurrency = 2
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Wszystkie notatki powstały, a jednocześnie szły dokładnie dwie.
    assert len(graph_state["notes_lst"]) == 6
    assert concurrency_dic["max"] == 2


def test_run_ends_after_planner_when_robot_has_no_files_for_notes(
    tmp_path,
) -> None:
    """Robot z samym pustym plikiem kodu nie ma plików do notatek: graf kończy się po `planner`, bez `notes_lst` i bez wywołań modelu."""
    # Robot z jednym pustym plikiem Pythona.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    with open(os.path.join(project_root, "main.py"), "w", encoding="utf-8") as empty_file:
        empty_file.write("")

    # Uruchomienie grafu na modelu, którego nie wolno wołać.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Brak notatek i brak wywołań modelu.
    assert graph_state.get("notes_lst", []) == []
    assert fake_chat_model.calls_count == 0
