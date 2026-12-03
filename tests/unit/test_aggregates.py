"""Testy agregatów (`aggregates.py`) na notatkach w pamięci i w `tmp_path`."""

import os

import decodagents.aggregates as _aggregates
import decodagents.formats as _formats
import decodagents.model as _model
import tests.unit.test_formats as _test_formats


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_WRITER_STEPS = """1. **Zapisz wyniki** (`run`:330)
   Zapisuje sumy dnia jako JSON.
   - Czyta: `dane/wejscie` (katalog)
   - Zapisuje: `dane\\wyjscie\\Wyniki_RRRRMMDD.json` (plik), `logi/log.txt` (plik)
   - System: brak
   - Pewność: z kodu
2. **Dopisz log** (`log`:40)
   Dopisuje linię do logu.
   - Czyta: brak
   - Zapisuje: `logi/log.txt` (plik)
   - System: brak
   - Pewność: z kodu"""


# --- Dane testowe ---

def _template(
    name: str,
) -> _model.Template:
    """Wczytuje szablon z `formaty/` repozytorium."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), name)
    return template


def _notes() -> list[tuple[str, str, str]]:
    """Dwie notatki: `przetwarzanie.py` zapisuje plik wyników, `raport.py` (notatka wzorcowa) go czyta."""
    reader = _test_formats._example_note()
    writer = _test_formats._replace_body(reader, "Czynności", _WRITER_STEPS)
    notes = [
        ("przetwarzanie.py", "notatki/przetwarzanie.py.md", writer),
        ("raport.py", "notatki/raport.py.md", reader),
    ]
    return notes


# --- Dane ---

def test_data_chain_writer_to_reader_in_one_row() -> None:
    """Zasób zapisany w jednym pliku i czytany w drugim to jeden wiersz z oboma odsyłaczami (łańcuch); nazwy ujednolicone prosto (wielkość liter, ukośniki, nawiasy ostre)."""
    text, resources, chains = _aggregates.data_markdown(_notes(), _template("notatka"), _template("dane"), "2026-12-03 21:00")

    assert _formats.check_form(text, _template("dane"), "") == []
    assert "- `dane\\wyjscie\\Wyniki_RRRRMMDD.json` (plik)\n" in text
    assert "   - Zapisuje: [przetwarzanie.py:330](notatki/przetwarzanie.py.md)\n" in text
    assert "   - Czyta: [raport.py:14](notatki/raport.py.md)\n" in text
    assert (resources, chains) == (4, 1)


def test_data_resource_sorted_and_references_without_duplicates() -> None:
    """Zasoby posortowane po nazwie; ten sam plik i linia nie powtarzają się, różne linie tego samego pliku - tak."""
    text, _resources, _chains = _aggregates.data_markdown(_notes(), _template("notatka"), _template("dane"), "2026-12-03 21:00")
    entries = _formats.extract_entries(text, _template("dane"))

    names = [entry.fields["zasob"] for entry in entries]
    log = next(entry for entry in entries if entry.fields["zasob"] == "logi/log.txt")
    assert names == sorted(names, key=lambda name: name.lower())
    assert [item["linia"] for item in log.lists["zapisuje"]] == ["330", "40"]
    assert log.lists["czyta"] == []


def test_chain_counted_when_both_files_write_and_read() -> None:
    """Zasób zapisywany i czytany przez dwa różne pliki (np. katalog wejściowy) to łańcuch, choć zbiory piszących i czytających są równe."""
    steps = _WRITER_STEPS.replace("   - Zapisuje: `dane\\wyjscie\\Wyniki_RRRRMMDD.json` (plik), `logi/log.txt` (plik)", "   - Zapisuje: `dane/wejscie` (katalog)")
    first = _test_formats._replace_body(_test_formats._example_note(), "Czynności", steps)
    notes = [("a.py", "notatki/a.py.md", first), ("b.bat", "notatki/b.bat.md", first)]

    _text, _resources, chains = _aggregates.data_markdown(notes, _template("notatka"), _template("dane"), "2026-12-03 21:00")

    assert chains == 1


def test_data_without_notes_has_empty_section() -> None:
    """Bez notatek `dane.md` ma sekcję z `Brak.` i zachowuje formę."""
    text, resources, chains = _aggregates.data_markdown([], _template("notatka"), _template("dane"), "2026-12-03 21:00")

    assert _formats.check_form(text, _template("dane"), "") == []
    assert "## Zasoby\nBrak." in text
    assert (resources, chains) == (0, 0)


def test_read_notes_skips_files_without_note(
    tmp_path,
) -> None:
    """Notatki czytane z dysku według wyników plików; plik bez notatki (błąd analizy) jest pomijany."""
    os.makedirs(tmp_path / "notatki")
    (tmp_path / "notatki" / "a.py.md").write_text("# Notatka: a.py\n", encoding="utf-8")
    outcomes = [_model.NoteOutcome(path="b.py", error="brak"), _model.NoteOutcome(path="a.py", note="notatki/a.py.md")]

    notes = _aggregates.read_notes(outcomes, str(tmp_path))

    assert notes == [("a.py", "notatki/a.py.md", "# Notatka: a.py\n")]
