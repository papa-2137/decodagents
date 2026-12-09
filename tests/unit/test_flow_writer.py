"""Testy `decodagents/agents/flow_writer.py`: przebiegi robota pisane z wycinków notatek na udawanym modelu, z kontekstem z repozytorium."""

import datetime
import os

import decodagents.agents.flow_writer as _flow_writer
import decodagents.model as _model
import decodagents.technologies.base as _base
import tests.fakes as _fakes
from tests.unit.test_graph import make_flow_text, make_graph_context, read_log_text


# Plan robota z frameworkiem (jego plik wiedzy jest w repozytorium i ma treść) i plan robota bez frameworka
FRAMEWORK_PLAN = _model.Plan(
    summary_text="Robot testowy.",
    framework_name="roboforge",
    framework_knowledge_path="frameworki/roboforge.md",
    knowledge_paths_lst=["frameworki/roboforge.md"],
)
NO_FRAMEWORK_PLAN = _model.Plan(summary_text="Robot testowy.")


# --- Pomocniki ---

def make_note_text(
    goal_text: str,
    steps_text: str = "Brak.",
) -> str:
    """Zwraca notatkę z sekcjami `Cel` i `Czynności` o podanej treści oraz z sekcjami spoza źródeł przebiegu, które nie mogą trafić do promptu."""
    note_text = (
        f"## Cel\n{goal_text}\n\n## Rola w przepływie\nROLA-NIE-DO-PRZEBIEGU\n\n## Czynności\n{steps_text}\n\n"
        "## Błędy i wyjątki\nBrak.\n\n## Systemy i dostępy\nBrak.\n\n## Braki wiedzy\nBRAKI-NIE-DO-PRZEBIEGU\n"
    )

    return note_text


def make_flow_writer(
    tmp_path,
    respond_function,
    plan: _model.Plan,
    notes_lst: list,
    reading_order_lst: list,
) -> _flow_writer.FlowWriter:
    """Tworzy `FlowWriter` na prawdziwym kontekście robota z `tmp_path` (config, prompty i wiedza z repozytorium), w którym agent `flow_writer` używa udawanego modelu."""
    # Pusty katalog robota; agent `flow_writer` ma w configu profil `medium`
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    flow_context = make_graph_context(project_root, _fakes.FakeChatModel(respond_function=respond_function))

    # Mapa robota z kolejnością czytania i jednym punktem wejścia
    entrypoint = _base.EntryPoint("main.py", "blok __main__ (linia 3)")
    project_map = _model.ProjectMap(
        project_name="robot",
        project_root=project_root,
        technology_name="python",
        files_lst=[],
        reading_order_lst=reading_order_lst,
        entrypoints_lst=[entrypoint],
    )
    flow_writer = _flow_writer.FlowWriter(flow_context, project_map, plan, notes_lst)

    return flow_writer


def make_recording_respond_function(
    prompts_lst: list,
):
    """Tworzy funkcję odpowiedzi udawanego modelu: zapisuje prompt użytkownika w `prompts_lst` i zwraca poprawny przebieg dla jego szablonu."""
    def respond(messages: list) -> str:
        prompts_lst.append(messages[1].text)
        return make_flow_text(messages[1].text)

    return respond


def read_flow(
    flow_writer: _flow_writer.FlowWriter,
    flow_name: str,
) -> str:
    """Zwraca treść pliku `notatki/<flow_name>.md` z katalogu wyników `flow_writer`."""
    flow_path = os.path.join(flow_writer.context.output.output_dir, "notatki", f"{flow_name}.md")
    with open(flow_path, encoding="utf-8") as flow_file:
        flow_text = flow_file.read()

    return flow_text


def flow_exists(
    flow_writer: _flow_writer.FlowWriter,
    flow_name: str,
) -> bool:
    """Mówi, czy plik `notatki/<flow_name>.md` istnieje w katalogu wyników `flow_writer`."""
    flow_path = os.path.join(flow_writer.context.output.output_dir, "notatki", f"{flow_name}.md")

    return os.path.isfile(flow_path)


# --- Wybór przebiegów i nagłówek ---

def test_run_writes_framework_and_transaction_flows_for_robot_with_framework(
    tmp_path,
) -> None:
    """Robot z frameworkiem z planu dostaje dwa przebiegi (frameworka i transakcji), każdy z nagłówkiem od kodu i z wiedzą frameworka w prompcie."""
    # Dwa wywołania modelu, po jednym na przebieg, w kolejności tabeli
    prompts_lst = []
    notes_lst = [_model.NoteResult("a.py", note_text=make_note_text("Cel A."))]
    flow_writer = make_flow_writer(tmp_path, make_recording_respond_function(prompts_lst), FRAMEWORK_PLAN, notes_lst, ["a.py"])
    flow_writer.run()

    # Pliki z nagłówkiem: tytuł z nazwą robota, dzień wygenerowania i sekcje od modelu
    today_text = datetime.date.today().isoformat()
    framework_flow_text = read_flow(flow_writer, "przebieg_frameworku")
    transaction_flow_text = read_flow(flow_writer, "przebieg_transakcji")
    assert framework_flow_text.startswith(f"# Przebieg frameworka: robot\n\nWygenerowano: {today_text}\n\n## Framework\n")
    assert transaction_flow_text.startswith(f"# Przebieg transakcji: robot\n\nWygenerowano: {today_text}\n\n## Czym jest transakcja\n")
    assert not flow_exists(flow_writer, "przebieg")

    # Rodzaj przebiegu wybiera zadanie w prompcie, a plik wiedzy frameworka jest w obu
    assert len(prompts_lst) == 2
    assert "Opisz przebieg frameworka" in prompts_lst[0]
    assert "Opisz przebieg jednej transakcji" in prompts_lst[1]
    assert all('<wiedza plik="frameworki/roboforge.md">' in prompt_text for prompt_text in prompts_lst)
    assert flow_writer.problems_lst == []


def test_run_writes_single_flow_without_knowledge_for_robot_without_framework(
    tmp_path,
) -> None:
    """Robot bez frameworka dostaje jeden przebieg `przebieg.md`, bez bloku wiedzy, za to z punktami wejścia w prompcie."""
    # Jedno wywołanie modelu
    prompts_lst = []
    notes_lst = [_model.NoteResult("a.py", note_text=make_note_text("Cel A."))]
    flow_writer = make_flow_writer(tmp_path, make_recording_respond_function(prompts_lst), NO_FRAMEWORK_PLAN, notes_lst, ["a.py"])
    flow_writer.run()

    # Jeden plik z tytułem bez frameworka; brak przebiegów frameworka i transakcji
    assert read_flow(flow_writer, "przebieg").startswith("# Przebieg: robot\n\nWygenerowano: ")
    assert not flow_exists(flow_writer, "przebieg_frameworku")
    assert not flow_exists(flow_writer, "przebieg_transakcji")

    # Prompt: zadanie bez frameworka, punkt wejścia z powodem i brak plików wiedzy
    assert len(prompts_lst) == 1
    assert "(bez frameworka)" in prompts_lst[0]
    assert "- `main.py` - blok __main__ (linia 3)" in prompts_lst[0]
    assert "<wiedza plik=" not in prompts_lst[0]


# --- Wycinki notatek ---

def test_run_gives_model_only_source_sections_in_reading_order(
    tmp_path,
) -> None:
    """Prompt ma wycinki sekcji ze źródeł szablonu, w kolejności czytania ze skanera (nie w kolejności `notes_lst`), bez sekcji `Brak.`, notatek bez wycinków i plików bez notatki."""
    # Notatki w odwrotnej kolejności niż czytanie; `c.py` ma same `Brak.`, a `d.py` błąd zamiast notatki
    prompts_lst = []
    notes_lst = [
        _model.NoteResult("b.py", note_text=make_note_text("Cel B.")),
        _model.NoteResult("d.py", error_text="RuntimeError: awaria"),
        _model.NoteResult("a.py", note_text=make_note_text("Cel A.", "1. **Start** Robi coś.")),
        _model.NoteResult("c.py", note_text=make_note_text("Brak.")),
    ]
    flow_writer = make_flow_writer(tmp_path, make_recording_respond_function(prompts_lst), NO_FRAMEWORK_PLAN, notes_lst, ["a.py", "b.py", "c.py", "d.py"])
    flow_writer.run()

    # Kolejność czytania i odsyłacze do notatek
    prompt_text = prompts_lst[0]
    assert prompt_text.index('<notatka plik="a.py" odsylacz="pliki/a.py.md">') < prompt_text.index('<notatka plik="b.py" odsylacz="pliki/b.py.md">')

    # Pominięte: notatka bez wycinków, plik bez notatki, sekcje spoza źródeł i sekcje `Brak.`
    assert '<notatka plik="c.py"' not in prompt_text
    assert '<notatka plik="d.py"' not in prompt_text
    assert "ROLA-NIE-DO-PRZEBIEGU" not in prompt_text
    assert "BRAKI-NIE-DO-PRZEBIEGU" not in prompt_text
    assert prompt_text.count("### Cel") == 2
    assert prompt_text.count("### Czynności") == 1
    assert "1. **Start** Robi coś." in prompt_text


def test_run_writes_nothing_when_no_note_has_text(
    tmp_path,
) -> None:
    """Bez żadnej notatki z tekstem model nie jest wołany, plików przebiegów nie ma, a log dostaje wpis o powodzie."""
    # Jedyny plik skończył się błędem
    prompts_lst = []
    notes_lst = [_model.NoteResult("a.py", error_text="RuntimeError: awaria")]
    flow_writer = make_flow_writer(tmp_path, make_recording_respond_function(prompts_lst), FRAMEWORK_PLAN, notes_lst, ["a.py"])
    flow_writer.run()

    # Bez wywołań, plików i problemów; wpis w logu
    assert prompts_lst == []
    assert not flow_exists(flow_writer, "przebieg_frameworku")
    assert not flow_exists(flow_writer, "przebieg_transakcji")
    assert flow_writer.problems_lst == []
    assert "flow_writer: brak notatek - przebiegi nie są pisane" in read_log_text(flow_writer.context)


# --- Błędy ---

def test_run_continues_with_second_flow_when_first_fails(
    tmp_path,
) -> None:
    """Wyjątek przy przebiegu frameworka nie blokuje przebiegu transakcji: wpis w logu i w `problems_lst`, a pliku pierwszego przebiegu nie ma."""
    # Model zawodzi tylko przy przebiegu frameworka
    def respond(messages: list) -> str:
        if "Opisz przebieg frameworka" in messages[1].text:
            raise RuntimeError("awaria sieci")
        return make_flow_text(messages[1].text)

    notes_lst = [_model.NoteResult("a.py", note_text=make_note_text("Cel A."))]
    flow_writer = make_flow_writer(tmp_path, respond, FRAMEWORK_PLAN, notes_lst, ["a.py"])
    flow_writer.run()

    # Drugi przebieg zapisany, pierwszy nie; jedna pozycja problemu z nazwą przebiegu i przyczyną
    assert flow_exists(flow_writer, "przebieg_transakcji")
    assert not flow_exists(flow_writer, "przebieg_frameworku")
    assert len(flow_writer.problems_lst) == 1
    assert flow_writer.problems_lst[0].startswith("[flow_writer] przebieg_frameworku: ")
    assert "awaria sieci" in flow_writer.problems_lst[0]
    assert "awaria sieci" in read_log_text(flow_writer.context)


def test_run_saves_flow_with_form_problems_left_after_fixes(
    tmp_path,
) -> None:
    """Usterki formy, których model nie poprawił, nie blokują zapisu: przebieg powstaje, a usterki idą do `problems_lst` z nazwą przebiegu."""
    # Model zawsze zwraca tylko jedną z czterech sekcji szablonu bez frameworka
    flow_writer = make_flow_writer(
        tmp_path,
        lambda messages: "## Uruchomienie\nTekst.\n",
        NO_FRAMEWORK_PLAN,
        [_model.NoteResult("a.py", note_text=make_note_text("Cel A."))],
        ["a.py"],
    )
    flow_writer.run()

    # Plik jest, a brakujące wymagane sekcje zgłoszone
    assert "## Uruchomienie\nTekst." in read_flow(flow_writer, "przebieg")
    assert "[flow_writer] przebieg: Brak wymaganej sekcji `## Kroki`." in flow_writer.problems_lst
    assert "[flow_writer] przebieg: Brak wymaganej sekcji `## Drogi zakończenia`." in flow_writer.problems_lst
