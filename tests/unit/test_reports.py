"""Testy `decodagents/reports.py`: raporty `braki_wiedzy.md` i `uwagi_recenzji.md` składane z gotowych notatek, bez modelu."""

import os

import decodagents.model as _model
import decodagents.reports as _reports
import tests.fakes as _fakes
from tests.unit.test_graph import make_graph_context, read_log_text


# Notatka z brakiem wiedzy (dwie pozycje, sekcja jest ostatnią w notatce) i notatka bez braków
GAPS_NOTE_TEXT = (
    "## Cel\nLogowanie do OMNI.\n\n## Braki wiedzy\n"
    "- opis systemu OMNI (szukane w: wiedza/omni.md)\n- opis systemu CRM (szukane w: wiedza/crm.md)\n"
)
NO_GAPS_NOTE_TEXT = "## Cel\nOpis pliku.\n\n## Braki wiedzy\nBrak.\n"


# --- Pomocniki ---

def make_reports(
    tmp_path,
    notes_lst: list,
) -> _reports.NoteReports:
    """Tworzy `NoteReports` na prawdziwym kontekście robota z `tmp_path` (config i szablon z repozytorium) i podanych notatkach."""
    # Pusty katalog robota; model nie jest wołany, więc udawany nie ma odpowiedzi
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    reports_context = make_graph_context(project_root, _fakes.FakeChatModel(responses_lst=[]))
    note_reports = _reports.NoteReports(reports_context, notes_lst)

    return note_reports


def read_report(
    note_reports: _reports.NoteReports,
    report_path: str,
) -> str:
    """Zwraca treść raportu z katalogu wyników `note_reports`."""
    with open(os.path.join(note_reports.context.output.output_dir, report_path), encoding="utf-8") as report_file:
        report_text = report_file.read()

    return report_text


# --- Braki wiedzy ---

def test_reports_list_files_with_knowledge_gaps_sorted_by_path_with_note_links(
    tmp_path,
) -> None:
    """Raport braków ma blok na plik z niepustą sekcją `Braki wiedzy`, w kolejności ścieżek, z pozycjami i odsyłaczem do notatki; `Brak.` pomija."""
    # Notatki podane w odwrotnej kolejności ścieżek, jedna bez braków
    notes_lst = [
        _model.NoteResult("src/b.py", note_text=GAPS_NOTE_TEXT),
        _model.NoteResult("src/c.py", note_text=NO_GAPS_NOTE_TEXT),
        _model.NoteResult("src/a.py", note_text=GAPS_NOTE_TEXT),
        _model.NoteResult("src/a2.py", note_text=GAPS_NOTE_TEXT),
    ]
    note_reports = make_reports(tmp_path, notes_lst)
    note_reports.run()

    # Dwa bloki w kolejności ścieżek, z obiema pozycjami i odsyłaczem względem `notatki/`
    gaps_text = read_report(note_reports, "notatki/braki_wiedzy.md")
    assert gaps_text.index("## `src/a.py`") < gaps_text.index("## `src/a2.py`") < gaps_text.index("## `src/b.py`")
    assert "## `src/c.py`" not in gaps_text
    assert gaps_text.count("- opis systemu OMNI (szukane w: wiedza/omni.md)") == 3
    assert gaps_text.count("- opis systemu CRM (szukane w: wiedza/crm.md)") == 3
    assert "Notatka: [src/b.py](pliki/src/b.py.md)" in gaps_text
    assert "nie zgłosili" not in gaps_text


def test_reports_say_no_gaps_when_no_note_reports_any(
    tmp_path,
) -> None:
    """Gdy żadna notatka nie zgłosiła braków, raport nadal powstaje i mówi, że ich nie było (odsyłacz z indeksu nie prowadzi donikąd)."""
    # Jedna notatka z `Brak.`
    note_reports = make_reports(tmp_path, [_model.NoteResult("a.py", note_text=NO_GAPS_NOTE_TEXT)])
    note_reports.run()

    # Raport bez bloków plików, ze zdaniem o braku pozycji
    gaps_text = read_report(note_reports, "notatki/braki_wiedzy.md")
    assert "Autorzy notatek nie zgłosili braków wiedzy." in gaps_text
    assert "## `a.py`" not in gaps_text


def test_reports_skip_files_without_note_text(
    tmp_path,
) -> None:
    """Plik bez notatki (błąd modelu) nie wchodzi do raportów, nawet gdy ma uwagi."""
    # Wynik z błędem i pustym tekstem notatki
    failed_note = _model.NoteResult("a.py", remarks_text="- coś", error_text="RuntimeError: awaria")
    note_reports = make_reports(tmp_path, [failed_note])
    note_reports.run()

    # Oba raporty bez pozycji
    assert "## `a.py`" not in read_report(note_reports, "notatki/braki_wiedzy.md")
    assert "## `a.py`" not in read_report(note_reports, "notatki/uwagi_recenzji.md")


# --- Uwagi recenzji ---

def test_reports_mark_whether_review_fix_was_applied(
    tmp_path,
) -> None:
    """Przy uwagach recenzenta raport mówi, czy poprawka została naniesiona; gdy nie, dopisek mówi, że notatka została sprzed poprawki."""
    # Dwa pliki z uwagami: jeden poprawiony, drugi z nieudaną poprawką, trzeci bez uwag
    notes_lst = [
        _model.NoteResult("a.py", note_text=NO_GAPS_NOTE_TEXT, remarks_text="- brak kroku logowania", remarks_applied=True),
        _model.NoteResult("b.py", note_text=NO_GAPS_NOTE_TEXT, remarks_text="- zły numer linii", remarks_applied=False),
        _model.NoteResult("c.py", note_text=NO_GAPS_NOTE_TEXT),
    ]
    note_reports = make_reports(tmp_path, notes_lst)
    note_reports.run()

    # Blok a.py z `poprawka naniesiona`, blok b.py z dopiskiem `poprawka nie naniesiona`, c.py bez bloku
    remarks_text = read_report(note_reports, "notatki/uwagi_recenzji.md")
    a_block, b_block = remarks_text.split("## `b.py`")
    assert "Poprawka: poprawka naniesiona." in a_block
    assert "- brak kroku logowania" in a_block
    assert "Poprawka: poprawka nie naniesiona" in b_block
    assert "- zły numer linii" in b_block
    assert "## `c.py`" not in remarks_text


def test_reports_say_no_remarks_when_reviewer_had_none(
    tmp_path,
) -> None:
    """Gdy recenzent nie miał uwag do żadnej notatki, raport uwag powstaje i mówi o tym."""
    note_reports = make_reports(tmp_path, [_model.NoteResult("a.py", note_text=NO_GAPS_NOTE_TEXT)])
    note_reports.run()

    assert "Recenzent nie miał uwag do żadnej notatki." in read_report(note_reports, "notatki/uwagi_recenzji.md")


def test_reports_write_summary_line_to_log(
    tmp_path,
) -> None:
    """Log przebiegu dostaje linię `reports` z liczbą plików w każdym raporcie i liczbą notatek."""
    notes_lst = [
        _model.NoteResult("a.py", note_text=GAPS_NOTE_TEXT, remarks_text="- uwaga"),
        _model.NoteResult("b.py", note_text=NO_GAPS_NOTE_TEXT),
    ]
    note_reports = make_reports(tmp_path, notes_lst)
    note_reports.run()

    assert "reports: braki wiedzy: 1 plików, uwagi recenzji: 1 plików (z 2 notatek)" in read_log_text(note_reports.context)
