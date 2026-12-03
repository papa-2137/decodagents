"""Testy szablonów i kontroli formy (`decodagents/formats.py`)."""

import os
import re

import pytest

import decodagents.formats as _formats
import decodagents.model as _model


# --- Dane testowe ---

def _repo_dir() -> str:
    """Zwraca katalog główny repozytorium."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return repo_dir


def _note_template() -> _model.Template:
    """Wczytuje szablon notatki z `formaty/`."""
    template = _formats.load_template(os.path.join(_repo_dir(), "formaty"), "notatka")
    return template


def _example_note() -> str:
    """Zwraca notatkę wzorcową dla `raport.py` robota 02."""
    path = os.path.join(_repo_dir(), "tests", "przyklady", "notatki", "raport.py.md")
    with open(path, "r", encoding="utf-8") as file:
        text = file.read()
    return text


def _replace_body(
    text: str,
    name: str,
    body: str,
) -> str:
    """Podmienia treść sekcji `## name` (do następnej sekcji)."""
    replaced = re.sub(rf"(## {re.escape(name)}\n).*?(?=\n## |\Z)", lambda match: match.group(1) + body + "\n", text, flags=re.S)
    return replaced


def _drop_section(
    text: str,
    name: str,
) -> str:
    """Usuwa sekcję `## name` razem z treścią."""
    dropped = re.sub(rf"## {re.escape(name)}\n.*?(?=## |\Z)", "", text, flags=re.S)
    return dropped


def _write_template(
    tmp_path,
    text: str,
) -> str:
    """Zapisuje szablon `proba.md` w `tmp_path` i zwraca katalog szablonów."""
    with open(os.path.join(tmp_path, "proba.md"), "w", encoding="utf-8") as file:
        file.write(text)
    formats_dir = str(tmp_path)
    return formats_dir


# --- Szablon ---

def test_note_template_sections() -> None:
    """Szablon notatki ma 11 sekcji w ustalonej kolejności, z wzorami i wartościami."""
    template = _note_template()
    names = [section.name for section in template.sections]
    steps = template.sections[3]
    assert names == [
        "Cel", "Rola w przepływie", "Funkcje", "Czynności", "Ustawienia", "Błędy i wyjątki",
        "Systemy i dostępy", "Wymagania środowiska", "Terminy", "Uwagi utrzymaniowe", "Niepewne",
    ]
    assert steps.merge == "dopisz-numeruj"
    assert steps.lines == "czynnosci"
    assert len(steps.patterns) == 1
    assert len(steps.sub_patterns) == 4
    assert steps.allowed_values["pewnosc"] == ["z kodu", "z bazy wiedzy", "domysł"]
    assert "wzór" not in steps.instruction.split("Przykład:")[0]


def test_requirement_depends_on_role() -> None:
    """Wymagalność sekcji zależy od roli pliku."""
    sections = {section.name: section for section in _note_template().sections}
    assert _formats.is_required(sections["Funkcje"], "source")
    assert not _formats.is_required(sections["Funkcje"], "config")
    assert _formats.is_required(sections["Cel"], "launch")
    assert not _formats.is_required(sections["Ustawienia"], "source")


def test_missing_template_is_reported(
    tmp_path,
) -> None:
    """Brak pliku szablonu daje `FormatError` z nazwą szablonu."""
    with pytest.raises(_formats.FormatError, match="nie_ma"):
        _formats.load_template(str(tmp_path), "nie_ma")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("<!-- sam komentarz -->\n", "ani nagłówka, ani sekcji"),
        ("## A\nbez komentarza\n", "bez komentarza"),
        ("## A\n<!-- czasem | scalanie: dopisz | linie: brak -->\n", "wymagalność"),
        ("## A\n<!-- wymagane | scalanie: dopisz -->\n", "brak atrybutu `linie`"),
        ("## A\n<!-- wymagane | scalanie: dopisz | linie: brak | kolor: zielony -->\n", "nieznany atrybut"),
        ("## A\n<!-- wymagane | scalanie: sklej | linie: brak -->\n", "nieznany sposób scalania"),
        ("## A\n<!-- wymagane | linie: brak | pisze: człowiek -->\n", "nieznana wartość `pisze: człowiek`"),
        ("## A\n<!-- wymagane | linie: x -->\n## B\n<!-- wymagane | linie: x -->\n", "klucz `linie: x`"),
        ("# <tytul>\n<!-- wartości rola: a, b -->\n", "`rola` dotyczy pola"),
        ("Lista: <lista:lista>\n", "wzór elementu listy"),
        ("## A\n<!-- wymagane | scalanie: dopisz | linie: brak\nwzór: - <x:data>\n-->\n", "nieznany rodzaj pola"),
        ("## A\n<!-- wymagane | scalanie: dopisz | linie: brak\nwzór: - <x:lista>\n-->\n", "wzór elementu listy"),
        ("## A\n<!-- wymagane | scalanie: dopisz | linie: brak\nwzór: - <x>\nwartości y: a, b\n-->\n", "wartości y"),
        ("## A\n<!-- wymagane | scalanie: dopisz | linie: brak -->\n## A\n<!-- wymagane | scalanie: dopisz | linie: brak -->\n", "dwa razy"),
    ],
)
def test_bad_template_is_reported(
    tmp_path,
    text: str,
    expected: str,
) -> None:
    """Błąd w szablonie daje `FormatError` z opisem problemu."""
    formats_dir = _write_template(tmp_path, text)
    with pytest.raises(_formats.FormatError, match=re.escape(expected)):
        _formats.load_template(formats_dir, "proba")


def _template_names() -> list[str]:
    """Zwraca nazwy wszystkich szablonów z `formaty/` (bez README)."""
    names = sorted(name[:-3] for name in os.listdir(os.path.join(_repo_dir(), "formaty")) if name.endswith(".md") and name != "README.md")
    return names


@pytest.mark.parametrize("name", _template_names())
def test_every_template_loads(
    name: str,
) -> None:
    """Każdy szablon z `formaty/` wczytuje się bez błędu."""
    template = _formats.load_template(os.path.join(_repo_dir(), "formaty"), name)
    assert template.sections or template.head


def test_template_list_is_complete() -> None:
    """W `formaty/` są wszystkie szablony z planu."""
    assert _template_names() == [
        "bledy", "dane", "index", "mapa", "notatka", "plan", "przebieg", "przebieg_frameworku", "przebieg_transakcji",
        "przeglad", "pytania_kontrolne", "recenzja", "slowniczek", "ustawienia", "wiedza", "wiedza_frameworku",
    ]


def test_note_template_head() -> None:
    """Nagłówek szablonu notatki: wzory linii, dozwolone wartości i zdanie "kiedy czytać"."""
    template = _note_template()
    assert template.head.startswith("# Notatka: <plik>\n\nPlik: `<plik>`\nRola: <rola>")
    assert template.head_values["rola"] == ["source", "config", "launch"]
    assert template.head_values["zasieg"] == ["przebieg", "transakcja", "oba", "brak"]
    assert template.when_to_read.startswith("Szczegóły jednego pliku")
    assert "<!--" not in template.head


def test_knowledge_template_has_only_head() -> None:
    """Szablon pliku wiedzy ma sam nagłówek z polem opcjonalnym i wzorem elementu listy."""
    template = _formats.load_template(os.path.join(_repo_dir(), "formaty"), "wiedza")
    assert template.sections == []
    assert template.head_optional == ["pliki_frameworka"]
    assert template.head_list_item_pattern == "`<wzorzec>`"
    assert template.head_values["rodzaj"] == ["technologia", "framework", "system"]


def test_read_head_of_example_note() -> None:
    """Nagłówek notatki wzorcowej czyta się według szablonu, bez problemów."""
    head, problems = _formats.read_head(_example_note(), _note_template())
    assert problems == []
    assert head.fields["plik"] == "raport.py"
    assert head.fields["rola"] == "source"
    assert head.fields["data"] == "2026-12-03"


def test_read_head_reports_missing_line_and_bad_value() -> None:
    """Brak linii nagłówka i wartość spoza listy są zgłaszane."""
    note = _example_note().replace("Zasięg: brak\n", "").replace("Rola: source", "Rola: kod")
    head, problems = _formats.read_head(note, _note_template())
    assert "Brak linii nagłówka `Zasięg: <zasieg>`." in problems
    assert any("wartość `kod` w polu <rola>" in problem for problem in problems)


def test_attribute_defaults_and_writer(
    tmp_path,
) -> None:
    """Bez `scalanie` i `pisze` sekcja dostaje `dopisz` i `model`; `pisze: kod` jest zapamiętane."""
    formats_dir = _write_template(tmp_path, "## A\n<!-- wymagane | linie: a -->\n## B\n<!-- opcjonalne | linie: b | pisze: kod -->\n")
    first, second = _formats.load_template(formats_dir, "proba").sections
    assert (first.merge, first.writer) == ("dopisz", "model")
    assert (second.merge, second.writer) == ("dopisz", "kod")


def test_example_framework_knowledge_has_correct_form() -> None:
    """Przykładowy plik wiedzy frameworka z warstwy zespołu ma sekcje zgodne z szablonem."""
    path = os.path.join(_repo_dir(), "zespol", "wiedza", "frameworki", "roboforge.md")
    with open(path, "r", encoding="utf-8") as file:
        text = file.read()
    template = _formats.load_template(os.path.join(_repo_dir(), "formaty"), "wiedza_frameworku")
    points = [entry.fields["punkt"] for entry in _formats.extract_entries(text, template) if entry.kind == "punkty_rozszerzenia"]
    assert _formats.check_form(text, template, "") == []
    assert points == ["initialization", "get_data", "automation_process", "on_error", "end_process"]


# --- Podział dokumentu ---

def test_split_sections() -> None:
    """Dokument dzieli się na część przed sekcjami i sekcje z numerem linii nagłówka."""
    text = "# Tytuł\nPlik: x\n\n## Pierwsza\nlinia\n```\n## nie sekcja\n```\n## Druga\n"
    document = _formats.split_sections(text)
    assert document.head == "# Tytuł\nPlik: x\n"
    assert [section.name for section in document.sections] == ["Pierwsza", "Druga"]
    assert [section.line for section in document.sections] == [4, 9]
    assert "## nie sekcja" in document.sections[0].body


# --- Kontrola formy ---

def test_example_note_has_correct_form() -> None:
    """Notatka wzorcowa nie ma problemów formy."""
    problems = _formats.check_form(_example_note(), _note_template(), "source")
    assert problems == []


def test_functions_may_be_empty_only_for_config() -> None:
    """Sekcja funkcji z samym `Brak.` jest dobra dla pliku `config`, a błędna dla `source`."""
    text = _replace_body(_example_note(), "Funkcje", "Brak.")
    template = _note_template()
    assert _formats.check_form(text, template, "config") == []
    assert any("[Funkcje] Wymagana sekcja" in problem for problem in _formats.check_form(text, template, "source"))


def test_missing_and_misplaced_sections_are_reported() -> None:
    """Brak wymaganej sekcji i zła kolejność sekcji są zgłaszane."""
    template = _note_template()
    without_goal = _drop_section(_example_note(), "Cel")
    swapped = _example_note().replace("## Terminy\n", "## TMP\n").replace("## Wymagania środowiska\n", "## Terminy\n").replace("## TMP\n", "## Wymagania środowiska\n")
    assert "Brak sekcji `## Cel` (wymagana)." in _formats.check_form(without_goal, template, "source")
    assert any(problem.startswith("Zła kolejność sekcji") for problem in _formats.check_form(swapped, template, "source"))


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("## Terminy\n", "## Słowniczek\n", "Sekcja spoza szablonu: `## Słowniczek`."),
        ("## Systemy i dostępy\nBrak.\n", "## Systemy i dostępy\n\n", "[Systemy i dostępy] Pusta sekcja - wpisz w niej: Brak."),
        ("- `main` (13-71) - wczytuje", "- `main` (13..71) - wczytuje", "[Funkcje] linia"),
        ("1. **Wczytaj plik wyników z dzisiejszą datą** (`main`:14)", "1. Wczytaj plik wyników (`main`:14)", "[Czynności] linia"),
        ("   - Pewność: z kodu\n2.", "2.", "brak linii `- Pewność: <pewnosc>`"),
        ("   - Pewność: z kodu\n2.", "   - Pewność: na pewno\n2.", "spoza listy: z kodu, z bazy wiedzy, domysł"),
        ("   - System: brak\n   - Pewność: z kodu\n2.", "   - System: brak\n   - System: brak\n   - Pewność: z kodu\n2.", "występuje 2 razy"),
        ("- Czyta: `dane/wyjscie/wyniki_<RRRRMMDD>.json` (plik)", "- Czyta: dane/wyjscie/wyniki.json", "lista w polu <czyta>"),
        ("(stała w kodzie, linia 10)", "(stała, linia 10)", "wartość `stała` w polu <rodzaj>"),
        ("rodzaj: techniczny\n- `main`:67", "rodzaj: krytyczny\n- `main`:67", "wartość `krytyczny` w polu <rodzaj>"),
    ],
)
def test_broken_note_is_reported(
    old: str,
    new: str,
    expected: str,
) -> None:
    """Zepsuta kopia notatki wzorcowej daje problem z czytelnym opisem."""
    note = _example_note()
    assert note.count(old) == 1
    problems = _formats.check_form(note.replace(old, new), _note_template(), "source")
    assert any(expected in problem for problem in problems), problems


# --- Wpisy ---

def _section_body(
    text: str,
    name: str,
) -> str:
    """Zwraca treść sekcji `## name` bez pustych linii na brzegach."""
    body = [section.body for section in _formats.split_sections(text).sections if section.name == name][0]
    stripped = body.strip()
    return stripped


def test_extract_entries_from_example_note() -> None:
    """Notatka wzorcowa daje wpisy każdego rodzaju z polami i listami według wzorów."""
    entries = _formats.extract_entries(_example_note(), _note_template())
    kinds = [entry.kind for entry in entries]
    first_step = entries[1]
    error = [entry for entry in entries if entry.kind == "bledy"][1]
    assert kinds == ["funkcje", "czynnosci", "czynnosci", "czynnosci", "czynnosci", "ustawienia", "bledy", "bledy", "terminy"]
    assert entries[0].fields == {"nazwa": "main", "od": "13", "do": "71", "opis": entries[0].fields["opis"]}
    assert first_step.fields["funkcja"] == "main"
    assert first_step.fields["linia"] == "14"
    assert first_step.fields["pewnosc"] == "z kodu"
    assert first_step.lists["czyta"] == [{"nazwa": "dane/wyjscie/wyniki_<RRRRMMDD>.json", "rodzaj": "plik"}]
    assert first_step.lists["zapisuje"] == []
    assert first_step.note_line == 19
    assert error.fields["linia"] == "67"
    assert error.fields["rodzaj"] == "techniczny"
    assert error.fields["reakcja"].endswith("kod wyjścia 1")


def test_list_item_with_comma_in_name() -> None:
    """Element listy z przecinkiem w nazwie zostaje jednym elementem."""
    note = _example_note().replace("- Czyta: `dane/wyjscie/wyniki_<RRRRMMDD>.json` (plik)", "- Czyta: `a, b.csv` (plik), `C` (zmienna środowiskowa)")
    step = _formats.extract_entries(note, _note_template())[1]
    assert step.lists["czyta"] == [{"nazwa": "a, b.csv", "rodzaj": "plik"}, {"nazwa": "C", "rodzaj": "zmienna środowiskowa"}]


# --- Scalanie ---

def _two_chunks() -> tuple[str, str]:
    """Dzieli notatkę wzorcową na dwa kawałki: czynności 1-2 i 3-4 (w drugim numerowane od 1)."""
    note = _example_note()
    steps = _section_body(note, "Czynności")
    errors = _section_body(note, "Błędy i wyjątki").split("\n")
    first_steps, second_steps = steps.split("\n3. ")
    second_steps = ("3. " + second_steps).replace("3. **", "1. **").replace("4. **", "2. **")
    first = _replace_body(_replace_body(note, "Czynności", first_steps), "Błędy i wyjątki", errors[0])
    second = _replace_body(_replace_body(note, "Czynności", second_steps), "Błędy i wyjątki", errors[1])
    second = _replace_body(_replace_body(second, "Cel", "Zapisuje raport w Excelu."), "Funkcje", "Brak.")
    chunks = (first, second)
    return chunks


def test_merge_two_chunks() -> None:
    """Dwa kawałki scalają się w notatkę o dobrej formie: ciągła numeracja, listy dopisane, terminy bez powtórzeń."""
    template = _note_template()
    merged = _formats.merge_notes(list(_two_chunks()), template)
    entries = _formats.extract_entries(merged, template)
    steps = [entry for entry in entries if entry.kind == "czynnosci"]
    original_steps = [entry for entry in _formats.extract_entries(_example_note(), template) if entry.kind == "czynnosci"]
    assert _formats.check_form(merged, template, "source") == []
    assert merged.startswith("# Notatka: raport.py\n")
    assert [step.fields["nr"] for step in steps] == ["1", "2", "3", "4"]
    assert [step.fields["tytul"] for step in steps] == [step.fields["tytul"] for step in original_steps]
    assert len([entry for entry in entries if entry.kind == "bledy"]) == 2
    assert len([entry for entry in entries if entry.kind == "terminy"]) == 1
    assert len([entry for entry in entries if entry.kind == "funkcje"]) == 1
    assert _section_body(merged, "Cel").endswith("\n\nZapisuje raport w Excelu.")
    assert _section_body(merged, "Systemy i dostępy") == "Brak."
    assert _section_body(merged, "Rola w przepływie") == _section_body(_example_note(), "Rola w przepływie")


def test_merge_single_note_keeps_entries() -> None:
    """Scalenie jednej notatki zachowuje formę i wszystkie wpisy."""
    template = _note_template()
    merged = _formats.merge_notes([_example_note()], template)
    assert _formats.check_form(merged, template, "source") == []
    assert [entry.fields for entry in _formats.extract_entries(merged, template)] == [
        entry.fields for entry in _formats.extract_entries(_example_note(), template)
    ]


# --- Pliki pisane przez kod ---

def _small_template(
    tmp_path,
) -> _model.Template:
    """Zapisuje i wczytuje mały szablon pliku pisanego przez kod: nagłówek z polem i dwie sekcje."""
    text = (
        "# <robot> - test\n\nStały tekst.\n\n"
        "## Pliki\n<!-- wymagane | linie: pliki | pisze: kod\n"
        "wzór: - `<plik>`:<linia:liczba> - używa: <uzywa:lista>\nwzór elementu listy: `<nazwa>`\n-->\n\n"
        "## Uwagi\n<!-- opcjonalne | linie: uwagi | pisze: kod\nwzór: - <uwaga>\n-->\n"
    )
    with open(os.path.join(str(tmp_path), "maly.md"), "w", encoding="utf-8") as file:
        file.write(text)
    template = _formats.load_template(str(tmp_path), "maly")
    return template


@pytest.mark.parametrize(
    "fields, expected",
    [
        ({"plik": "a.py", "linia": 7, "uzywa": ["b.py", "c.py"]}, "- `a.py`:7 - używa: `b.py`, `c.py`"),
        ({"plik": "a.py", "linia": 1, "uzywa": []}, "- `a.py`:1 - używa: brak"),
        ({"plik": "a.py", "linia": 1, "uzywa": [{"nazwa": "b.py"}]}, "- `a.py`:1 - używa: `b.py`"),
    ],
)
def test_fill_line(
    tmp_path,
    fields: dict,
    expected: str,
) -> None:
    """Linia pozycji ze wzoru szablonu: liczba jako cyfry, lista według wzoru elementu albo `brak`."""
    section = _formats.section_by_lines(_small_template(tmp_path), "pliki")

    line = _formats.fill_line(section, fields)

    assert line == expected


def test_section_by_lines_missing_key_is_reported(
    tmp_path,
) -> None:
    """Brak sekcji o podanym kluczu `linie` daje `FormatError` z kluczem."""
    with pytest.raises(_formats.FormatError, match="linie: nie_ma"):
        _formats.section_by_lines(_small_template(tmp_path), "nie_ma")


def test_render_document_has_correct_form(
    tmp_path,
) -> None:
    """Dokument złożony przez kod: nagłówek z polami, sekcje w kolejności, pusta opcjonalna `Brak.`, forma bez problemów."""
    template = _small_template(tmp_path)
    line = _formats.fill_line(_formats.section_by_lines(template, "pliki"), {"plik": "a.py", "linia": 3, "uzywa": []})

    text = _formats.render_document(template, {"robot": "r01"}, {"pliki": [line]})

    assert text == "# r01 - test\n\nStały tekst.\n\n## Pliki\n- `a.py`:3 - używa: brak\n\n## Uwagi\nBrak.\n"
    assert _formats.check_form(text, template, "") == []


# --- Szablon do promptu ---

def test_template_for_prompt() -> None:
    """Szablon do promptu ma sekcje, wymagalność i wzory, bez atrybutów technicznych i nagłówka."""
    prompt_text = _formats.template_for_prompt(_note_template())
    assert prompt_text.startswith("## Cel\n<!-- wymagane\n")
    assert "wzór podrzędny: - Pewność: <pewnosc>" in prompt_text
    assert "wymagane (source), opcjonalne (config, launch)" in prompt_text
    assert "scalanie:" not in prompt_text
    assert "Plik:" not in prompt_text


def test_template_for_prompt_skips_code_sections() -> None:
    """Szablon do promptu pomija sekcje pisane przez kod."""
    template = _formats.load_template(os.path.join(_repo_dir(), "formaty"), "przebieg_frameworku")
    prompt_text = _formats.template_for_prompt(template)
    assert "## Opis etapów" in prompt_text
    assert "## Ponowienia i błędy" in prompt_text
    assert "## Diagram" not in prompt_text
    assert "## Etapy" not in prompt_text


# --- Uzupełnienie formy ---

@pytest.mark.parametrize(
    "body, expected",
    [
        ("", "Brak."),
        ("\n\n", "Brak."),
        ("<!-- komentarz -->", "<!-- komentarz -->\nBrak."),
        ("Brak.", "Brak."),
        ("- `LIMIT` (stała w kodzie, linia 3) - limit", "- `LIMIT` (stała w kodzie, linia 3) - limit"),
    ],
)
def test_fill_empty_sections_in_optional_section(
    body: str,
    expected: str,
) -> None:
    """Pusta sekcja opcjonalna (także z samym komentarzem) dostaje `Brak.`; niepusta zostaje bez zmian."""
    text = _replace_body(_example_note(), "Ustawienia", body)

    filled = _formats.fill_empty_sections(text, _note_template(), "source")

    section = [item for item in _formats.split_sections(filled).sections if item.name == "Ustawienia"][0]
    assert section.body.strip() == expected
    assert _formats.check_form(filled, _note_template(), "source") == []


def test_fill_empty_sections_keeps_required_empty_and_depends_on_role() -> None:
    """Pusta sekcja wymagana zostaje pusta (problem dla modelu); „Funkcje” uzupełniane dla configu, nie dla kodu."""
    text = _replace_body(_replace_body(_example_note(), "Cel", ""), "Funkcje", "")

    for_source = _formats.fill_empty_sections(text, _note_template(), "source")
    for_config = _formats.fill_empty_sections(text, _note_template(), "config")

    sections = {item.name: item.body.strip() for item in _formats.split_sections(for_source).sections}
    assert sections["Cel"] == ""
    assert "## Funkcje\nBrak." not in for_source
    assert "## Funkcje\nBrak." in for_config
