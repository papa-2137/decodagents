"""Testy `decodagents/agents/index_writer.py`: `index.md`, `pytania_kontrolne.md` i raporty zbiorcze składane z wyników, bez modelu."""

import datetime
import os
import shutil

import decodagents.agents.index_writer as _index_writer
import decodagents.model as _model
import decodagents.technologies.base as _base
import tests.fakes as _fakes
from tests.unit.test_examiner import make_questions_part
from tests.unit.test_graph import make_graph_context, read_log_text
from tests.unit.test_planner import REPO_DIR


# Notatki trzech plików z kodem (sekcja `Cel` ma dwa zdania, w spisie ma być tylko pierwsze)
MAIN_NOTE_TEXT = "## Cel\nUruchamia robota\nna kolejce zleceń. Potem kończy pracę.\n\n## Braki wiedzy\nBrak.\n"
A_NOTE_TEXT = "## Cel\nCzyta kolejkę zleceń! Drugie zdanie.\n\n## Braki wiedzy\nBrak.\n"
B_NOTE_TEXT = "## Cel\nPisze raport.\n\n## Braki wiedzy\nBrak.\n"

# Pliki robota z rolami; kolejność czytania: punkt wejścia, potem pozostałe
FILES_LST = [
    ("main.py", "kod"), ("src/a.py", "kod"), ("src/b.py", "kod"), ("src/pusty.py", "kod"),
    ("config.yml", "konfiguracja"), ("requirements.txt", "zależności"), (".env", "sekret"),
]
READING_ORDER_LST = ["main.py", "src/a.py", "src/b.py"]


# --- Pomocniki ---

def make_notes_lst() -> list:
    """Zwraca notatki trzech plików, wszystkie z tekstem i bez problemów."""
    notes_lst = [
        _model.NoteResult("main.py", note_text=MAIN_NOTE_TEXT),
        _model.NoteResult("src/a.py", note_text=A_NOTE_TEXT),
        _model.NoteResult("src/b.py", note_text=B_NOTE_TEXT),
    ]

    return notes_lst


def make_index_writer(
    tmp_path,
    notes_lst: list,
    questions_lst: list | None = None,
    plan: _model.Plan | None = None,
    formats_dir: str | None = None,
) -> _index_writer.IndexWriter:
    """Tworzy `IndexWriter` na prawdziwym kontekście z `tmp_path` (config i szablony z repozytorium albo z `formats_dir`) i ręcznej mapie projektu."""
    # Pusty katalog robota; model nie jest wołany
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    index_context = make_graph_context(project_root, _fakes.FakeChatModel(responses_lst=[]))
    if formats_dir:
        index_context.config.formats_dir = formats_dir

    # Mapa projektu: pliki z rolami, sekret i pusty plik pominięte, kolejność czytania ze skanera
    project_map = _model.ProjectMap(
        project_name="robot", project_root=project_root, technology_name="python",
        files_lst=[_model.SourceFile(path, role, 10) for path, role in FILES_LST],
        reading_order_lst=READING_ORDER_LST, secret_paths_lst=[".env"], empty_paths_lst=["src/pusty.py"],
        entrypoints_lst=[_base.EntryPoint("main.py", "blok __main__ (linia 3)"), _base.EntryPoint("src/pusty.py", "blok __main__ (linia 1)")],
    )
    plan = plan or _model.Plan(summary_text="Robot przetwarza zlecenia z kolejki.", framework_name="roboforge")
    index_writer = _index_writer.IndexWriter(index_context, project_map, plan, notes_lst, questions_lst or [])

    return index_writer


def read_output(
    index_writer: _index_writer.IndexWriter,
    relative_path: str,
) -> str:
    """Zwraca treść pliku z katalogu wyników `index_writer`."""
    with open(os.path.join(index_writer.context.output.output_dir, relative_path), encoding="utf-8") as output_file:
        output_text = output_file.read()

    return output_text


# --- index.md ---

def test_index_has_header_and_sections_in_template_order(
    tmp_path,
) -> None:
    """Indeks ma nagłówek z podstawionymi znacznikami i wszystkie sekcje szablonu w jego kolejności; sekcje o stałym tekście są skopiowane z szablonu."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    # Nagłówek: robot, technologia, framework z planu, dzisiejsza data; żadnego znacznika
    assert index_text.startswith("# Indeks: robot\n\nTechnologia: python\nFramework: roboforge\nWygenerowano: " + datetime.date.today().isoformat() + "\n\n## O projekcie")
    assert "<robot>" not in index_text and "<data>" not in index_text and "<framework>" not in index_text

    # Sekcje w kolejności szablonu
    section_names_lst = [line[3:] for line in index_text.split("\n") if line.startswith("## ")]
    assert section_names_lst == ["O projekcie", "Jak czytać ten zestaw", "Punkty wejścia", "Kolejność czytania", "Spis notatek", "Pliki wyników", "Drzewo plików", "Pokrycie"]

    # Stałe teksty z szablonu bez zmian (początek każdego) i podsumowanie planu w `O projekcie`
    assert "## Jak czytać ten zestaw\n\nTen katalog zawiera notatki o robocie RPA" in index_text
    assert "## Pliki wyników\n\n- `starting_prompt.md` - instrukcja" in index_text
    assert "## O projekcie\n\nRobot przetwarza zlecenia z kolejki.\n" in index_text


def test_index_says_no_framework_when_plan_has_none(
    tmp_path,
) -> None:
    """Plan bez frameworka daje w nagłówku `Framework: brak`, a pusta sekcja `O projekcie` dostaje `Brak.`."""
    plan = _model.Plan(summary_text="")
    index_writer = make_index_writer(tmp_path, make_notes_lst(), plan=plan)
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    assert "Framework: brak\n" in index_text
    assert "## O projekcie\n\nBrak.\n" in index_text


def test_index_lists_entrypoints_with_reason_and_only_files_with_note(
    tmp_path,
) -> None:
    """`Punkty wejścia` to odsyłacze do notatek z powodem ze skanu (bez pliku bez notatki); bez żadnego punktu wejścia sekcja ma `Brak.`."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    # Jeden punkt wejścia z notatką; `src/pusty.py` nie ma notatki, więc go nie ma w sekcji
    assert "## Punkty wejścia\n\n- [main.py](notatki/pliki/main.py.md): blok __main__ (linia 3)\n\n## Kolejność czytania" in index_text

    # Bez punktów wejścia
    empty_writer = make_index_writer(tmp_path / "bez", make_notes_lst())
    empty_writer.project_map.entrypoints_lst = []
    empty_writer.run()
    assert "## Punkty wejścia\n\nBrak.\n" in read_output(empty_writer, "index.md")


def test_index_lists_notes_in_reading_order_with_first_goal_sentence(
    tmp_path,
) -> None:
    """Kolejność czytania to lista numerowana odsyłaczy z planu skanera, a spis notatek ma odsyłacz i tylko pierwsze zdanie `Celu` (z połączonych linii)."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    # Odsyłacze względem katalogu wyników, w kolejności czytania
    assert "1. [main.py](notatki/pliki/main.py.md)\n2. [src/a.py](notatki/pliki/src/a.py.md)\n3. [src/b.py](notatki/pliki/src/b.py.md)\n" in index_text

    # Pierwsze zdanie `Celu`: wielolinijkowe i zakończone wykrzyknikiem też; drugie zdanie nie wchodzi
    assert "- [main.py](notatki/pliki/main.py.md): Uruchamia robota na kolejce zleceń.\n" in index_text
    assert "- [src/a.py](notatki/pliki/src/a.py.md): Czyta kolejkę zleceń!\n" in index_text
    assert "Drugie zdanie" not in index_text and "Potem kończy" not in index_text


def test_index_skips_files_without_note_in_links_and_lists_them_in_coverage(
    tmp_path,
) -> None:
    """Plik z błędem notatki nie ma odsyłacza w spisach, a w `Pokrycie` stoi z powodem; razem z problemami notatek, sekretem i pustym plikiem."""
    # Plik `src/b.py` bez notatki (błąd), `src/a.py` z nieusuniętym problemem
    notes_lst = make_notes_lst()
    notes_lst[1].problems_lst = ["[Funkcje] linia 99 poza plikiem"]
    notes_lst[2] = _model.NoteResult("src/b.py", error_text="LlmError: awaria sieci")
    index_writer = make_index_writer(tmp_path, notes_lst)
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    # Bez odsyłacza do pliku bez notatki
    assert "src/b.py.md" not in index_text
    coverage_text = index_text.split("## Pokrycie\n\n", 1)[1]
    assert coverage_text == (
        "- `src/a.py` - [Funkcje] linia 99 poza plikiem\n"
        "- `src/b.py` - bez notatki: LlmError: awaria sieci\n"
        "- `.env` - pominięty jako sekret (tylko metadane)\n"
        "- `src/pusty.py` - pusty plik, bez notatki\n"
    )


def test_index_coverage_keeps_long_multiline_error_in_one_short_line(
    tmp_path,
) -> None:
    """Wielolinijkowy błąd modelu (np. ucięta odpowiedź z końcówką tekstu) daje w `Pokrycie` jedną linię listy, skróconą do `REASON_MAX_LENGTH` znaków."""
    # Błąd z końcówką odpowiedzi w kilku liniach, które wyglądałyby jak pozycje listy
    error_text = "LlmError: ucięta.\n- `run`:375-377 - treść z odpowiedzi modelu\n" + "x" * 500
    notes_lst = make_notes_lst()
    notes_lst[0] = _model.NoteResult("main.py", error_text=error_text)
    index_writer = make_index_writer(tmp_path, notes_lst)
    index_writer.run()
    coverage_lines_lst = read_output(index_writer, "index.md").split("## Pokrycie\n\n", 1)[1].strip().split("\n")

    # Jedna linia na plik: błąd, sekret, pusty plik; powód w jednej linii i skrócony
    assert len(coverage_lines_lst) == 3
    assert coverage_lines_lst[0].startswith("- `main.py` - bez notatki: LlmError: ucięta. - `run`:375-377")
    assert len(coverage_lines_lst[0]) == len("- `main.py` - bez notatki: ") + index_writer.REASON_MAX_LENGTH


def test_index_coverage_says_none_when_everything_is_covered(
    tmp_path,
) -> None:
    """Gdy wszystko jest pokryte (bez sekretów i pustych plików), `Pokrycie` zawiera `Brak.`."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.project_map.secret_paths_lst = []
    index_writer.project_map.empty_paths_lst = []
    index_writer.run()

    assert read_output(index_writer, "index.md").endswith("## Pokrycie\n\nBrak.\n")


def test_index_tree_lists_all_files_with_roles_in_code_block(
    tmp_path,
) -> None:
    """Drzewo plików to blok kodu ze wszystkimi plikami ze skanu (także bez notatki) i ich rolami."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.run()
    tree_text = read_output(index_writer, "index.md").split("## Drzewo plików\n\n", 1)[1].split("\n\n## Pokrycie", 1)[0]

    assert tree_text == "```\n" + "\n".join(f"{path}  [{role}]" for path, role in FILES_LST) + "\n```"


def test_index_copies_every_section_it_does_not_build_from_template(
    tmp_path,
) -> None:
    """Sekcja dopisana do szablonu indeksu ze stałym tekstem jest skopiowana bez zmiany kodu, w miejscu z szablonu."""
    # Kopia katalogu formatów z dopisaną sekcją przed `Drzewo plików`
    formats_dir = os.path.join(str(tmp_path), "formaty")
    shutil.copytree(os.path.join(REPO_DIR, "formaty"), formats_dir)
    index_path = os.path.join(formats_dir, "index.md")
    with open(index_path, encoding="utf-8") as index_file:
        template_text = index_file.read()
    template_text = template_text.replace("## Drzewo plików\n", "## Dodatek\n<!-- wymagane: Stały tekst. -->\n\nTekst dodatku zespołu.\n\n## Drzewo plików\n")
    with open(index_path, "w", encoding="utf-8") as index_file:
        index_file.write(template_text)

    index_writer = make_index_writer(tmp_path, make_notes_lst(), formats_dir=formats_dir)
    index_writer.run()

    assert "## Dodatek\n\nTekst dodatku zespołu.\n\n## Drzewo plików" in read_output(index_writer, "index.md")


# --- pytania_kontrolne.md ---

def test_questions_file_has_head_and_files_in_reading_order(
    tmp_path,
) -> None:
    """Plik pytań ma nagłówek z szablonu (robot, data) i dla plików w kolejności czytania (nie w kolejności stanu) blok `## <ścieżka>` z pytaniami bez nagłówka sekcji."""
    # Pytania w odwrotnej kolejności niż czytanie; plik bez notatki z pytaniami nie wchodzi
    questions_lst = [
        ("src/b.py", make_questions_part([("src/b.py", 1), ("src/b.py", 2), ("src/b.py", 3)])),
        ("main.py", make_questions_part([("main.py", 1), ("main.py", 2), ("main.py", 3)])),
        ("src/pusty.py", make_questions_part([("src/pusty.py", 1), ("src/pusty.py", 1), ("src/pusty.py", 1)])),
    ]
    index_writer = make_index_writer(tmp_path, make_notes_lst(), questions_lst)
    index_writer.run()
    questions_text = read_output(index_writer, "notatki/pytania_kontrolne.md")

    # Nagłówek z szablonu z podstawionymi znacznikami, potem pliki w kolejności czytania
    assert questions_text.startswith("# Pytania kontrolne: robot\n\nWygenerowano: " + datetime.date.today().isoformat() + "\n\nZadaj pytania przyszłemu modelowi")
    assert questions_text.index("## main.py\n\n1. Pytanie 1?") < questions_text.index("## src/b.py\n\n1. Pytanie 1?")
    assert "## src/a.py" not in questions_text and "pusty" not in questions_text
    assert "## Pytania" not in questions_text and "<robot>" not in questions_text


def test_questions_file_is_written_with_note_when_there_are_no_questions(
    tmp_path,
) -> None:
    """Bez żadnych pytań plik `pytania_kontrolne.md` i tak powstaje, z informacją o ich braku (odsyłacze z indeksu nie prowadzą donikąd)."""
    index_writer = make_index_writer(tmp_path, make_notes_lst())
    index_writer.run()

    assert read_output(index_writer, "notatki/pytania_kontrolne.md").endswith("\n\nNie ułożono pytań kontrolnych.\n")


# --- Raporty i log ---

def test_run_writes_reports_and_log_line(
    tmp_path,
) -> None:
    """`run()` zapisuje też raporty zbiorcze (`braki_wiedzy.md`, `uwagi_recenzji.md`) i dopisuje linię `index` do logu z liczbą notatek i plików z pytaniami."""
    questions_lst = [("main.py", make_questions_part([("main.py", 1), ("main.py", 2), ("main.py", 3)]))]
    index_writer = make_index_writer(tmp_path, make_notes_lst(), questions_lst)
    index_writer.run()

    # Pliki wyników na dysku
    for output_path in ("index.md", "notatki/braki_wiedzy.md", "notatki/uwagi_recenzji.md", "notatki/pytania_kontrolne.md"):
        assert os.path.isfile(os.path.join(index_writer.context.output.output_dir, *output_path.split("/")))
    assert "index: index.md: 3 notatek w spisie, pytania: 1 plików" in read_log_text(index_writer.context)


def test_run_without_any_note_text_writes_index_with_coverage_only(
    tmp_path,
) -> None:
    """Robot, w którym wszystkie notatki zawiodły, dostaje indeks z pustymi spisami i pełnym `Pokrycie` (powody braku notatek)."""
    notes_lst = [_model.NoteResult(path, error_text="LlmError: awaria") for path in READING_ORDER_LST]
    index_writer = make_index_writer(tmp_path, notes_lst)
    index_writer.run()
    index_text = read_output(index_writer, "index.md")

    assert "## Kolejność czytania\n\nBrak.\n" in index_text
    assert "## Spis notatek\n\nBrak.\n" in index_text
    assert index_text.count("bez notatki: LlmError: awaria") == 3
