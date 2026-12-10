"""Testy `decodagents/formats.py`: wczytanie szablonu, wymagalność sekcji, kontrola nagłówków, wycinanie i uzupełnianie sekcji."""

import os
import re

import pytest

import decodagents.agents.examiner as _examiner
import decodagents.agents.file_note as _file_note
import decodagents.agents.index_writer as _index_writer
import decodagents.agents.planner as _planner
import decodagents.formats as _formats
import decodagents.note_check as _note_check
import decodagents.reports as _reports
import decodagents.tools as _tools
import tests.helpers as _helpers


SAMPLE_TEMPLATE_TEXT = """# Szablon: notatka pliku

Opis szablonu dla ludzi. Nagłówek pliku pisze kod.

## Cel
<!-- wymagane: Jedno zdanie o celu pliku. -->

## Funkcje
<!-- wymagane dla: kod, skrypt
Lista funkcji pliku. -->

## Dane
<!-- opcjonalne: Dane, z których plik korzysta. -->

## Braki wiedzy
<!-- wymagane: Czego nie da się ustalić z kodu; gdy niczego, wpisz "Brak." -->
"""


# --- Wczytanie szablonu ---

def make_template(
    tmp_path,
    template_text: str = SAMPLE_TEMPLATE_TEXT,
) -> _formats.Template:
    """Zapisuje szablon w `tmp_path` pod nazwą `notatka_pliku.md`, wczytuje go i zwraca obiekt `Template`."""
    # Ustalenie ścieżki szablonu w katalogu tymczasowym.
    template_path = os.path.join(str(tmp_path), "notatka_pliku.md")

    # Tekst szablonu zapisujemy jako UTF-8, tak jak pliki w `formaty/`.
    with open(template_path, "w", encoding="utf-8") as template_file:
        template_file.write(template_text)

    # Wczytanie szablonu: od tego momentu obiekt zna sekcje.
    template = _formats.Template(template_path)
    template.load()

    return template


def test_load_reads_sections_in_template_order(tmp_path):
    """Sekcje trafiają do słownika w kolejności z pliku razem z wymagalnością i rolami, a nazwa szablonu to nazwa pliku."""
    # Wczytanie przykładowego szablonu z czterema sekcjami.
    template = make_template(tmp_path)

    # Sprawdzenie kolejności sekcji, ich wymagalności i ról oraz nazwy szablonu.
    functions_section_dic = template.sections_dic["Funkcje"]
    data_section_dic = template.sections_dic["Dane"]
    assert list(template.sections_dic) == ["Cel", "Funkcje", "Dane", "Braki wiedzy"]
    assert functions_section_dic == {"requirement": "wymagane", "roles_lst": ["kod", "skrypt"]}
    assert data_section_dic == {"requirement": "opcjonalne", "roles_lst": []}
    assert template.template_name == "notatka_pliku"


def test_load_refuses_missing_file(tmp_path):
    """Brak pliku szablonu kończy się błędem `FormatError` z nazwą szablonu."""
    # Szablon wskazuje plik, którego nie ma w katalogu tymczasowym.
    missing_path = os.path.join(str(tmp_path), "brak.md")
    template = _formats.Template(missing_path)

    # Wczytanie musi się skończyć błędem z nazwą szablonu.
    with pytest.raises(_formats.FormatError, match="Nie można wczytać szablonu brak"):
        template.load()


@pytest.mark.parametrize(
    "template_text, expected_message_part",
    [
        ("Sam opis bez sekcji.\n", "brak sekcji"),
        ("## Cel\nTreść bez komentarza.\n", "brak komentarza z wymagalnością albo jest nieznana"),
        ("## Cel\n<!-- może: coś -->\n", "jest nieznana"),
        ("## Cel\n<!-- wymagane dla: -->\n", "po `dla:` brak roli"),
    ],
    ids=["bez sekcji", "bez komentarza", "nieznana wymagalność", "wymagane dla bez roli"],
)
def test_load_refuses_invalid_template(
    tmp_path,
    template_text: str,
    expected_message_part: str,
) -> None:
    """Zły szablon (bez sekcji, bez komentarza, z nieznaną wymagalnością, z `dla:` bez roli) kończy się błędem `FormatError`."""
    # Ścieżka błędnego szablonu w katalogu tymczasowym.
    template_path = os.path.join(str(tmp_path), "zly.md")

    # Zapis błędnego szablonu do pliku.
    with open(template_path, "w", encoding="utf-8") as template_file:
        template_file.write(template_text)

    # Utworzenie obiektu bez wczytywania, bo wczytanie ma się skończyć błędem.
    template = _formats.Template(template_path)

    # Wczytanie musi się skończyć błędem z opisem usterki.
    with pytest.raises(_formats.FormatError, match=expected_message_part):
        template.load()


# --- Sekcje wymagane ---

@pytest.mark.parametrize(
    "role, expected_names_lst",
    [
        ("kod", ["Cel", "Funkcje", "Braki wiedzy"]),
        ("skrypt", ["Cel", "Funkcje", "Braki wiedzy"]),
        ("konfiguracja", ["Cel", "Braki wiedzy"]),
    ],
    ids=["kod", "skrypt", "konfiguracja"],
)
def test_required_sections_depend_on_role(
    tmp_path,
    role: str,
    expected_names_lst: list[str],
) -> None:
    """Sekcja `wymagane dla: kod, skrypt` jest wymagana tylko dla tych ról, a `opcjonalne` nigdy."""
    # Wczytanie szablonu i pytanie o sekcje wymagane dla roli.
    template = make_template(tmp_path)
    required_names_lst = template.required_sections(role)

    # Sprawdzenie nazw w kolejności szablonu.
    assert required_names_lst == expected_names_lst


# --- Kontrola nagłówków ---

@pytest.mark.parametrize(
    "line_ending",
    ["\n", "\r\n"],
    ids=["LF", "CRLF"],
)
def test_check_headings_accepts_correct_document(
    tmp_path,
    line_ending: str,
) -> None:
    """Dokument z wymaganymi sekcjami w kolejności szablonu (bez opcjonalnej) nie ma problemów, także z końcami linii Windows."""
    # Poprawny dokument bez sekcji opcjonalnej `Dane`, z nagłówkiem pisanym przez kod.
    document_text = "# plik.py\n\n## Cel\nPobiera dane z API.\n\n## Funkcje\n- `pobierz()`\n\n## Braki wiedzy\nBrak.\n"
    document_text = document_text.replace("\n", line_ending)

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Dobra forma oznacza pustą listę problemów.
    assert problems_lst == []


@pytest.mark.parametrize(
    "role, expected_problems_lst",
    [
        ("kod", ["Brak wymaganej sekcji `## Funkcje`."]),
        ("konfiguracja", []),
    ],
    ids=["kod", "konfiguracja"],
)
def test_check_headings_requires_sections_by_role(
    tmp_path,
    role: str,
    expected_problems_lst: list[str],
) -> None:
    """Brak sekcji `Funkcje` jest problemem dla kodu, ale nie dla roli, której ta sekcja nie dotyczy."""
    # Dokument bez sekcji `Funkcje` i bez opcjonalnej `Dane`.
    document_text = "## Cel\nOpis.\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla danej roli.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, role)

    # Problem zgłasza się tylko tam, gdzie sekcja jest wymagana.
    assert problems_lst == expected_problems_lst


def test_check_headings_ignores_order_outside_sections_and_repeats(tmp_path):
    """Sekcja spoza szablonu, sekcja powtórzona i zła kolejność nie są problemami formy (decyzja O6 - odchudzenie)."""
    # Dokument z obcą sekcją `Historia`, dwiema sekcjami `Cel` i `Funkcje` przed `Cel`; wymagane sekcje mają treść.
    document_text = "## Funkcje\nA\n\n## Historia\nB\n\n## Cel\nC\n\n## Cel\nD\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Żaden z tych kształtów nie jest zgłaszany.
    assert problems_lst == []


@pytest.mark.parametrize(
    "goal_body, expected_problems_lst",
    [
        ("", ["Wymagana sekcja `## Cel` jest pusta."]),
        ("<!-- wymagane: Jedno zdanie o celu pliku. -->\n", ["Wymagana sekcja `## Cel` jest pusta."]),
        ("<!-- dev: notka dla dewelopera -->\n", ["Wymagana sekcja `## Cel` jest pusta."]),
        ("Brak.\n", []),
    ],
    ids=["bez treści", "sam komentarz", "sama notka dev", "słowo Brak"],
)
def test_check_headings_reports_empty_required_section(
    tmp_path,
    goal_body: str,
    expected_problems_lst: list[str],
) -> None:
    """Wymagana sekcja bez treści (także z samym komentarzem) jest problemem, a `Brak.` jest już treścią."""
    # Dokument, w którym zmienia się tylko treść wymaganej sekcji `Cel`.
    document_text = "## Cel\n" + goal_body + "\n## Funkcje\nA\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Pusta sekcja wymagana daje problem, słowo `Brak.` nie.
    assert problems_lst == expected_problems_lst


def test_check_headings_ignores_empty_optional_section(tmp_path):
    """Pusta sekcja opcjonalna nie jest problemem - uzupełnia ją `fill_empty_sections`."""
    # Dokument z pustą sekcją opcjonalną `Dane`.
    document_text = "## Cel\nA\n\n## Funkcje\nB\n\n## Dane\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Pusta sekcja opcjonalna nie daje problemu.
    assert problems_lst == []


def test_check_headings_reports_document_without_sections(tmp_path):
    """Dokument bez żadnego nagłówka `## ` dostaje problem ogólny i listę brakujących sekcji wymaganych."""
    # Dokument będący samym zdaniem, bez sekcji.
    document_text = "Samo zdanie bez sekcji.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Pierwszy problem jest ogólny, potem po jednym na każdą brakującą sekcję wymaganą.
    assert problems_lst[0] == "Dokument nie ma żadnej sekcji `## `."
    assert problems_lst[1:] == [
        "Brak wymaganej sekcji `## Cel`.",
        "Brak wymaganej sekcji `## Funkcje`.",
        "Brak wymaganej sekcji `## Braki wiedzy`.",
    ]


def test_check_headings_ignores_headings_inside_code_blocks(tmp_path):
    """Linia `## ` wewnątrz bloku kodu (przykład w treści sekcji) nie jest nagłówkiem sekcji."""
    # Dokument, w którym blok kodu w sekcji `Cel` zawiera linię wyglądającą jak nagłówek.
    document_text = "## Cel\n```\n## Obcy\n```\n\n## Funkcje\nA\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Linia w bloku kodu nie wywołuje problemu `sekcja spoza szablonu`.
    assert problems_lst == []


# --- Wycinanie sekcji ---

def test_cut_section_returns_body_without_comments(tmp_path):
    """Wycięta sekcja nie ma nagłówka, komentarzy ani pustych linii na brzegach, a podnagłówki `###` zostają."""
    # Dokument z komentarzem w sekcji `Cel` i podnagłówkiem `###` w jej treści.
    document_text = "## Cel\n<!-- komentarz -->\nPobiera dane.\n\n### Szczegóły\nSzczegół.\n\n## Funkcje\nA\n"

    # Wycięcie sekcji `Cel`.
    template = make_template(tmp_path)
    section_body = template.cut_section(document_text, "Cel")

    # Treść sięga do następnego nagłówka `## ` i zawiera podnagłówek.
    assert section_body == "Pobiera dane.\n\n### Szczegóły\nSzczegół."


def test_cut_section_returns_empty_text_for_absent_section(tmp_path):
    """Sekcja znana szablonowi, której w dokumencie nie ma, daje pusty tekst, a nie błąd."""
    # Dokument bez sekcji `Dane`.
    document_text = "## Cel\nA\n"

    # Wycięcie sekcji, której model nie napisał.
    template = make_template(tmp_path)
    section_body = template.cut_section(document_text, "Dane")

    # Brak sekcji to pusty tekst.
    assert section_body == ""


def test_cut_section_refuses_section_outside_template(tmp_path):
    """Pytanie o sekcję, której szablon nie ma, kończy się błędem `FormatError` (kod i szablon się rozjechały)."""
    # Wczytanie szablonu i pytanie o nazwę, której w nim nie ma.
    template = make_template(tmp_path)

    # Nieznana nazwa sekcji musi zakończyć się błędem z jej nazwą.
    with pytest.raises(_formats.FormatError, match="Historia"):
        template.cut_section("## Cel\nA\n", "Historia")


# --- Uzupełnianie pustych sekcji ---

@pytest.mark.parametrize(
    "document_text, expected_text",
    [
        (
            "## Cel\n\n## Funkcje\n- a\n\n## Dane\n<!-- opcjonalne: x -->\n\n## Braki wiedzy\nBrak.\n",
            "## Cel\n\n## Funkcje\n- a\n\n## Dane\nBrak.\n\n## Braki wiedzy\nBrak.\n",
        ),
        (
            "## Cel\nA\n\n## Dane\n",
            "## Cel\nA\n\n## Dane\nBrak.\n",
        ),
        (
            "## Cel\nA\n\n## Dane\nDane z API.\n",
            "## Cel\nA\n\n## Dane\nDane z API.\n",
        ),
        (
            "## Cel\nA\n\n## Historia\n\n## Dane\nB\n",
            "## Cel\nA\n\n## Historia\n\n## Dane\nB\n",
        ),
    ],
    ids=["w środku, wymagana zostaje pusta", "ostatnia sekcja", "sekcja z treścią", "sekcja spoza szablonu"],
)
def test_fill_empty_sections_fills_only_empty_optional_sections(
    tmp_path,
    document_text: str,
    expected_text: str,
) -> None:
    """Słowo `Brak.` dostaje tylko pusta sekcja opcjonalna szablonu; wymagana, obca i niepusta zostają bez zmian."""
    # Uzupełnienie pustych sekcji dla pliku z kodem.
    template = make_template(tmp_path)
    filled_text = template.fill_empty_sections(document_text, "kod")

    # Zmieniona jest wyłącznie pusta sekcja opcjonalna.
    assert filled_text == expected_text


# --- Dopisywanie pominiętych sekcji ---

TEMPLATE_WITH_LAST_OPTIONAL_SECTION_TEXT = SAMPLE_TEMPLATE_TEXT + """
## Uwagi
<!-- opcjonalne: Uwagi dla utrzymania. -->
"""


@pytest.mark.parametrize(
    "role, document_text, expected_text",
    [
        (
            "kod",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Braki wiedzy\nBrak.\n",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nBrak.\n\n## Braki wiedzy\nBrak.\n\n## Uwagi\nBrak.\n",
        ),
        (
            "konfiguracja",
            "## Cel\nA\n\n## Braki wiedzy\nBrak.\n",
            "## Cel\nA\n\n## Funkcje\nBrak.\n\n## Dane\nBrak.\n\n## Braki wiedzy\nBrak.\n\n## Uwagi\nBrak.\n",
        ),
        (
            "kod",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nB\n\n## Braki wiedzy\nBrak.",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nB\n\n## Braki wiedzy\nBrak.\n\n## Uwagi\nBrak.\n",
        ),
        (
            "kod",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nB\n\n## Braki wiedzy\nBrak.\n\n## Uwagi\nC\n",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nB\n\n## Braki wiedzy\nBrak.\n\n## Uwagi\nC\n",
        ),
        (
            "kod",
            "## Cel\nA\n\n## Funkcje\n- a\n",
            "## Cel\nA\n\n## Funkcje\n- a\n\n## Dane\nBrak.\n\n## Uwagi\nBrak.\n",
        ),
        (
            "kod",
            "Sam tekst bez sekcji.\n",
            "Sam tekst bez sekcji.\n",
        ),
    ],
    ids=[
        "w środku i na końcu",
        "kilka pominiętych po kolei, w tym sekcja wymagana tylko dla kodu",
        "koniec dokumentu bez znaku nowej linii",
        "nic nie brakuje",
        "wymagana sekcja nie jest dopisywana",
        "dokument bez sekcji",
    ],
)
def test_fill_empty_sections_adds_missing_optional_sections_in_template_order(
    tmp_path,
    role: str,
    document_text: str,
    expected_text: str,
) -> None:
    """Pominięta sekcja opcjonalna jest dopisywana z `Brak.` w kolejności szablonu; sekcji wymaganej i dokumentu bez sekcji kod nie dopisuje."""
    # Szablon z opcjonalną sekcją na końcu i uzupełnienie dokumentu dla roli z parametru.
    template = make_template(tmp_path, TEMPLATE_WITH_LAST_OPTIONAL_SECTION_TEXT)
    filled_text = template.fill_empty_sections(document_text, role)

    # Dopisane są tylko brakujące sekcje opcjonalne dla tej roli.
    assert filled_text == expected_text


# --- Szablon do promptu ---

def test_for_prompt_returns_sections_without_head(tmp_path):
    """Tekst do promptu zaczyna się od pierwszej sekcji, zawiera komentarze z instrukcjami i nie ma opisu sprzed sekcji."""
    # Wczytanie szablonu i pobranie tekstu do promptu.
    template = make_template(tmp_path)
    prompt_text = template.for_prompt()

    # Początek tekstu, komentarz z instrukcją i brak opisu szablonu dla ludzi.
    assert prompt_text.startswith("## Cel\n<!-- wymagane: Jedno zdanie o celu pliku. -->")
    assert "<!-- wymagane dla: kod, skrypt\nLista funkcji pliku. -->" in prompt_text
    assert "Opis szablonu dla ludzi" not in prompt_text
    assert prompt_text.endswith("Brak.\" -->\n")


# --- Komentarze dla dewelopera ---

SAMPLE_TEMPLATE_WITH_DEV_COMMENTS_TEXT = """<!-- dev: ZAKRES EDYCJI
Kto pisze: kod.
-->

# Szablon: notatka pliku

## Cel
<!-- dev: STAŁA NAZWA - Klasa (decodagents/klasa.py) czyta sekcję; zmiana wymaga zmiany stałej w Klasa; test_formats.py to wykryje -->
<!-- wymagane: Jedno zdanie o celu pliku. -->

## Dane
<!-- opcjonalne: Dane, z których plik korzysta. -->
<!-- dev: notka w sekcji opcjonalnej -->
"""


def test_load_ignores_dev_comments_when_reading_requirement(tmp_path):
    """Notka `dev:` stojąca przed komentarzem z wymagalnością nie przeszkadza w jego odczycie, a sekcje liczą się bez notek."""
    # Wczytanie szablonu, w którym pod nagłówkiem `Cel` notka `dev:` stoi przed komentarzem `wymagane`.
    template = make_template(tmp_path, SAMPLE_TEMPLATE_WITH_DEV_COMMENTS_TEXT)

    # Wymagalność każdej sekcji odczytana z komentarzy innych niż `dev:`.
    goal_requirement_dic = template.sections_dic["Cel"]
    data_requirement_dic = template.sections_dic["Dane"]
    goal_requirement = goal_requirement_dic["requirement"]
    data_requirement = data_requirement_dic["requirement"]

    # Sprawdzenie nazw sekcji i ich wymagalności.
    assert list(template.sections_dic) == ["Cel", "Dane"]
    assert goal_requirement == "wymagane"
    assert data_requirement == "opcjonalne"


def test_for_prompt_has_no_dev_comments(tmp_path):
    """Tekst do promptu nie zawiera komentarzy `dev:` (ani bloku na początku pliku, ani notek pod nagłówkami), a komentarze z wymagalnością zostają."""
    # Wczytanie szablonu z notkami `dev:` i pobranie tekstu do promptu.
    template = make_template(tmp_path, SAMPLE_TEMPLATE_WITH_DEV_COMMENTS_TEXT)
    prompt_text = template.for_prompt()

    # Same sekcje i komentarze z wymagalnością, bez pustych linii po usuniętych notkach.
    expected_prompt_text = (
        "## Cel\n<!-- wymagane: Jedno zdanie o celu pliku. -->\n\n"
        "## Dane\n<!-- opcjonalne: Dane, z których plik korzysta. -->\n"
    )
    assert prompt_text == expected_prompt_text


def test_check_headings_cut_section_and_fill_skip_dev_comments(tmp_path):
    """W dokumencie notki `dev:` nie są treścią sekcji: `cut_section` ich nie zwraca, a `fill_empty_sections` zastępuje je słowem `Brak.` (dla roli bez sekcji `Funkcje` dopisuje też tę sekcję)."""
    # Dokument z notką `dev:` w sekcji z treścią i jako jedyną zawartością sekcji opcjonalnej `Dane`.
    document_text = "## Cel\n<!-- dev: notka -->\nTreść celu.\n\n## Dane\n<!-- dev: notka -->\n\n## Braki wiedzy\nBrak.\n"
    template = make_template(tmp_path)

    # Kontrola nagłówków, wycięcie sekcji `Cel` i uzupełnienie pustych sekcji opcjonalnych.
    problems_lst = template.check_headings(document_text, "konfiguracja")
    goal_text = template.cut_section(document_text, "Cel")
    filled_text = template.fill_empty_sections(document_text, "konfiguracja")

    # Dobra forma, treść celu bez notki i sekcja `Dane` z `Brak.` zamiast notki.
    assert problems_lst == []
    assert goal_text == "Treść celu."
    assert filled_text == "## Cel\nTreść celu.\n\n## Funkcje\nBrak.\n\n## Dane\nBrak.\n\n## Braki wiedzy\nBrak.\n"


# --- Szablony z repozytorium ---

def get_repo_formats_dir() -> str:
    """Zwraca ścieżkę katalogu `formaty/` z repozytorium, liczoną od katalogu testów."""
    formats_dir = os.path.join(_helpers.REPO_DIR, "formaty")

    return formats_dir


def load_repo_template(
    template_file_name: str,
) -> _formats.Template:
    """Wczytuje szablon `formaty/<template_file_name>` z repozytorium i zwraca obiekt `Template`."""
    # Ścieżka szablonu w katalogu `formaty/`.
    template_path = os.path.join(get_repo_formats_dir(), template_file_name)

    # Wczytanie szablonu: błąd w pliku szablonu przerywa test z opisem usterki.
    template = _formats.Template(template_path)
    template.load()

    return template


def test_repo_note_template_has_all_sections_in_plan_order() -> None:
    """Szablon notatki z repozytorium ma trzynaście sekcji w kolejności z planu."""
    # Wczytanie szablonu notatki z repozytorium.
    template = load_repo_template("notatka.md")

    # Nazwy sekcji w kolejności szablonu.
    expected_names_lst = [
        "Cel", "Rola w przepływie", "Funkcje", "Czynności", "Dane", "Ustawienia", "Błędy i wyjątki",
        "Systemy i dostępy", "Wymagania środowiska", "Terminy", "Braki wiedzy", "Uwagi utrzymaniowe", "Niepewne",
    ]
    assert list(template.sections_dic) == expected_names_lst


@pytest.mark.parametrize(
    "role, expected_names_lst",
    [
        ("kod", ["Cel", "Rola w przepływie", "Funkcje", "Czynności", "Braki wiedzy"]),
        ("uruchamianie", ["Cel", "Rola w przepływie", "Czynności", "Braki wiedzy"]),
        ("konfiguracja", ["Cel", "Rola w przepływie", "Braki wiedzy"]),
    ],
    ids=["kod", "uruchamianie", "konfiguracja"],
)
def test_repo_note_template_required_sections_depend_on_role(
    role: str,
    expected_names_lst: list[str],
) -> None:
    """W szablonie notatki lista funkcji jest wymagana tylko dla kodu, a czynności dla kodu i plików uruchamiających."""
    # Wczytanie szablonu i pytanie o sekcje wymagane dla roli.
    template = load_repo_template("notatka.md")
    required_names_lst = template.required_sections(role)

    # Sprawdzenie nazw w kolejności szablonu.
    assert required_names_lst == expected_names_lst


def test_repo_note_example_needs_no_fixes() -> None:
    """Notatka wzorcowa robota 02 ma dobrą formę dla roli `kod` i nie ma pustych sekcji do uzupełnienia."""
    # Wczytanie szablonu notatki z repozytorium.
    template = load_repo_template("notatka.md")

    # Ścieżka notatki wzorcowej liczona od katalogu testów.
    example_path = os.path.join(os.path.dirname(__file__), "..", "przyklady", "notatki", "raport.py.md")

    # Odczyt notatki wzorcowej jako UTF-8.
    with open(example_path, encoding="utf-8") as example_file:
        example_text = example_file.read()

    # Kontrola nagłówków i uzupełnianie pustych sekcji.
    problems_lst = template.check_headings(example_text, "kod")
    filled_text = template.fill_empty_sections(example_text, "kod")

    # Dobra forma to brak problemów, a pełna notatka zostaje bez zmian.
    assert problems_lst == []
    assert filled_text == example_text


def test_repo_note_template_prompt_has_sections_without_header() -> None:
    """Tekst szablonu notatki do promptu zawiera wszystkie sekcje, a nie zawiera wzoru nagłówka pisanego przez kod."""
    # Wczytanie szablonu i pobranie tekstu do promptu.
    template = load_repo_template("notatka.md")
    prompt_text = template.for_prompt()

    # Tekst zaczyna się od pierwszej sekcji i nie ma wzoru nagłówka.
    assert prompt_text.startswith("## Cel\n")
    assert "Plik: `<plik>`" not in prompt_text

    # Każda sekcja szablonu ma w tekście swój nagłówek.
    for section_name in template.sections_dic:
        assert f"## {section_name}\n" in prompt_text


@pytest.mark.parametrize(
    "template_file_name, expected_names_lst, optional_names_lst",
    [
        ("plan.md", ["Podsumowanie", "Framework", "Wiedza"], []),
        ("recenzja.md", ["Uwagi"], []),
        ("przebieg_frameworku.md", ["Framework", "Etapy", "Ponowienia i błędy"], []),
        (
            "przebieg_transakcji.md",
            ["Czym jest transakcja", "Kroki", "Decyzje i rozgałęzienia", "Błędy biznesowe i techniczne", "Stany końcowe"],
            ["Decyzje i rozgałęzienia"],
        ),
        (
            "przebieg.md",
            ["Uruchomienie", "Kroki", "Pętle i rozgałęzienia", "Drogi zakończenia"],
            ["Pętle i rozgałęzienia"],
        ),
        ("pytania_kontrolne.md", ["Pytania"], []),
        (
            "index.md",
            [
                "O projekcie", "Jak czytać ten zestaw", "Punkty wejścia", "Kolejność czytania", "Spis notatek", "Pliki wyników",
                "Drzewo plików", "Pokrycie",
            ],
            ["Pokrycie"],
        ),
    ],
    ids=[
        "plan", "recenzja", "przebieg_frameworku", "przebieg_transakcji", "przebieg",
        "pytania_kontrolne", "index",
    ],
)
def test_repo_template_has_expected_sections(
    template_file_name: str,
    expected_names_lst: list[str],
    optional_names_lst: list[str],
) -> None:
    """Każdy szablon wyniku z repozytorium ma sekcje w kolejności z planu, a wymagane są wszystkie poza opcjonalnymi."""
    # Wczytanie szablonu i pytanie o sekcje wymagane (te szablony nie zależą od roli pliku).
    template = load_repo_template(template_file_name)
    required_names_lst = template.required_sections("kod")

    # Sekcje wymagane to wszystkie sekcje szablonu poza opcjonalnymi.
    expected_required_names_lst = [name for name in expected_names_lst if name not in optional_names_lst]

    # Sprawdzenie nazw sekcji i sekcji wymaganych w kolejności szablonu.
    assert list(template.sections_dic) == expected_names_lst
    assert required_names_lst == expected_required_names_lst


def test_every_repo_template_loads() -> None:
    """Każdy plik z `formaty/` poza `README.md` i `starting_prompt.md` wczytuje się jako szablon z co najmniej jedną sekcją."""
    # Pliki katalogu `formaty/`, które nie są szablonami.
    formats_dir = get_repo_formats_dir()
    non_template_names_lst = ["README.md", "starting_prompt.md"]

    # Wczytanie każdego szablonu: błąd w którymkolwiek przerywa test z nazwą szablonu i sekcji.
    for file_name in sorted(os.listdir(formats_dir)):
        # README i instrukcja dla modelu nie mają sekcji w formacie szablonu.
        if file_name in non_template_names_lst:
            continue

        template = load_repo_template(file_name)
        assert len(template.sections_dic) >= 1, file_name


def test_repo_review_template_accepts_no_remarks_as_content() -> None:
    """W recenzji sama linia `Brak uwag.` jest treścią wymaganej sekcji, a brak sekcji `Uwagi` jest problemem."""
    # Wczytanie szablonu recenzji i kontrola dwóch odpowiedzi recenzenta.
    template = load_repo_template("recenzja.md")
    problems_without_remarks_lst = template.check_headings("## Uwagi\nBrak uwag.\n", "kod")
    problems_without_section_lst = template.check_headings("Brak uwag.\n", "kod")

    # Odpowiedź z linią `Brak uwag.` jest poprawna, a odpowiedź bez nagłówka nie.
    assert problems_without_remarks_lst == []
    assert len(problems_without_section_lst) >= 1


def test_repo_index_template_has_fixed_text_for_code_to_copy() -> None:
    """Sekcje stałego tekstu w `index.md` mają treść do skopiowania, a sekcje składane przez kod mają same komentarze."""
    # Wczytanie szablonu i jego tekstu: kod wycina z niego sekcje tak samo jak z dokumentu.
    template = load_repo_template("index.md")
    with open(template.template_path, encoding="utf-8") as template_file:
        template_text = template_file.read()

    # Wycięcie sekcji ze stałym tekstem i jednej sekcji składanej przez kod.
    reading_text = template.cut_section(template_text, "Jak czytać ten zestaw")
    result_files_text = template.cut_section(template_text, "Pliki wyników")
    notes_list_text = template.cut_section(template_text, "Spis notatek")

    # Stały tekst opisuje przebieg warunkowo (z frameworkiem albo bez), a sekcja składana przez kod jest pusta.
    assert reading_text.startswith("Ten katalog zawiera notatki")
    assert "`notatki/przebieg_frameworku.md`" in result_files_text
    assert "`notatki/przebieg.md`" in result_files_text
    assert notes_list_text == ""


def test_repo_starting_prompt_is_plain_text_without_placeholders() -> None:
    """Instrukcja dla przyszłego modelu odsyła do `index.md` i nie ma znaczników do podstawienia (kopia bez zmian)."""
    # Odczyt instrukcji z katalogu `formaty/` i usunięcie z niej komentarzy dla dewelopera (do modelu trafia kopia bez nich).
    starting_prompt_path = os.path.join(get_repo_formats_dir(), "starting_prompt.md")
    with open(starting_prompt_path, encoding="utf-8") as starting_prompt_file:
        starting_prompt_template_text = starting_prompt_file.read()
    starting_prompt_text = _tools.remove_dev_comments(starting_prompt_template_text)

    # Instrukcja zaczyna pracę od indeksu, a nie ma w niej znaczników `{...}` ani `<robot>` i `<data>`.
    assert "`index.md`" in starting_prompt_text
    assert "{" not in starting_prompt_text
    assert "<robot>" not in starting_prompt_text
    assert "<data>" not in starting_prompt_text
    assert "dev:" not in starting_prompt_text


# --- Komentarze dev w szablonach z repozytorium ---

def read_repo_template_text(
    template_file_name: str,
) -> str:
    """Zwraca surowy tekst pliku `formaty/<template_file_name>` razem z komentarzami `dev:`."""
    # Odczyt pliku z katalogu `formaty/` jako UTF-8.
    template_path = os.path.join(get_repo_formats_dir(), template_file_name)
    with open(template_path, encoding="utf-8") as template_file:
        template_text = template_file.read()

    return template_text


def read_fixed_name_notes(
    template_file_name: str,
) -> dict:
    """Zwraca notki `STAŁA NAZWA` szablonu z repozytorium: nazwa sekcji -> linie jej notek; sekcje bez notki nie występują."""
    # Sekcje surowego tekstu szablonu (z komentarzami `dev:`).
    template_text = read_repo_template_text(template_file_name)
    template_lines_lst = template_text.split("\n")
    sections_lst = _tools.find_sections(template_lines_lst)

    # Notki w sekcjach: linie zaczynające się od `<!-- dev: STAŁA NAZWA`.
    fixed_name_notes_dic = {}
    for section_name, heading_index, end_index in sections_lst:
        # Linie notek tej sekcji.
        section_lines_lst = template_lines_lst[heading_index + 1:end_index]
        note_lines_lst = [section_line for section_line in section_lines_lst if section_line.startswith("<!-- dev: STAŁA NAZWA")]

        # Sekcja z notką trafia do wyniku.
        if note_lines_lst:
            fixed_name_notes_dic[section_name] = "\n".join(note_lines_lst)

    return fixed_name_notes_dic


@pytest.mark.parametrize(
    "template_file_name, expected_fixed_names_lst",
    [
        (
            "notatka.md",
            [
                "Cel", "Funkcje", "Czynności", "Błędy i wyjątki", "Braki wiedzy",
            ],
        ),
        ("plan.md", ["Podsumowanie", "Framework", "Wiedza"]),
        ("recenzja.md", ["Uwagi"]),
        ("przebieg_frameworku.md", []),
        ("przebieg_transakcji.md", []),
        ("przebieg.md", []),
        ("pytania_kontrolne.md", ["Pytania"]),
        ("index.md", ["O projekcie", "Punkty wejścia", "Kolejność czytania", "Spis notatek", "Drzewo plików", "Pokrycie"]),
        ("starting_prompt.md", []),
    ],
    ids=[
        "notatka", "plan", "recenzja", "przebieg_frameworku", "przebieg_transakcji", "przebieg",
        "pytania_kontrolne", "index", "starting_prompt",
    ],
)
def test_repo_template_starts_with_edit_scope_and_marks_fixed_names(
    template_file_name: str,
    expected_fixed_names_lst: list[str],
) -> None:
    """Każdy szablon zaczyna się blokiem `ZAKRES EDYCJI`, a lista jego sekcji o stałych nazwach zgadza się z notkami `STAŁA NAZWA`."""
    # Surowy tekst szablonu, jego pierwszy komentarz (do pierwszego `-->`) i notki `STAŁA NAZWA` w sekcjach.
    template_text = read_repo_template_text(template_file_name)
    edit_scope_block = template_text.split("-->", 1)[0]
    fixed_name_notes_dic = read_fixed_name_notes(template_file_name)

    # Pięć wpisów bloku w stałej kolejności, każdy w osobnej linii.
    expected_labels_lst = [
        "<!-- dev: ZAKRES EDYCJI\n", "\nKto pisze: ", "\nKto czyta: ", "\nBez zmiany kodu wolno: ", "\nWymaga zmiany kodu: ",
        "\nSekcje o stałych nazwach: ",
    ]
    label_positions_lst = [edit_scope_block.find(expected_label) for expected_label in expected_labels_lst]

    # Lista sekcji o stałych nazwach z ostatniej linii bloku: `brak` albo nazwy po przecinku.
    fixed_names_line = edit_scope_block.split("\nSekcje o stałych nazwach: ", 1)[1].strip()
    listed_fixed_names_lst = [] if fixed_names_line == "brak" else fixed_names_line.split(", ")

    # Blok jest na samym początku pliku, ma wszystkie wpisy w kolejności, a lista zgadza się z notkami i z oczekiwaną.
    assert template_text.startswith("<!-- dev: ZAKRES EDYCJI\n")
    assert label_positions_lst == sorted(label_positions_lst)
    assert min(label_positions_lst) == 0
    assert listed_fixed_names_lst == expected_fixed_names_lst
    assert list(fixed_name_notes_dic) == expected_fixed_names_lst


def test_repo_fixed_name_notes_have_required_form() -> None:
    """Każda notka `STAŁA NAZWA` w `formaty/` jest jedną linią z klasami i modułami, a klasy z początku powtarza zdanie o zmianie stałej."""
    # Postać notki: klasy z modułami, opis, zdanie o zmianie stałej w tych samych klasach i odwołanie do testu.
    module_pattern = r"\w+ \(decodagents/[a-z_/]+\.py\)"
    note_pattern = (
        rf"<!-- dev: STAŁA NAZWA - (?P<owners>{module_pattern}(?:, {module_pattern})*) (?P<action>[^;]+); "
        r"zmiana wymaga zmiany stałej w (?P<changed>\w+(?:, \w+)*); test_formats\.py to wykryje -->"
    )
    checked_notes_count = 0

    # Wszystkie notki ze wszystkich plików katalogu `formaty/` (README opisuje je tylko przykładem).
    for file_name in sorted(os.listdir(get_repo_formats_dir())):
        # README nie jest szablonem i nie ma notek.
        if file_name == "README.md":
            continue

        # Każda linia zaczynająca się od `STAŁA NAZWA` musi pasować do wzorca w całości.
        template_text = read_repo_template_text(file_name)
        for template_line in template_text.split("\n"):
            # Linie spoza notek pomijamy.
            if not template_line.startswith("<!-- dev: STAŁA NAZWA"):
                continue

            # Dopasowanie do wzorca i porównanie klas z początku notki z klasami ze zdania o zmianie stałej.
            note_match = re.fullmatch(note_pattern, template_line)
            assert note_match is not None, f"{file_name}: {template_line}"
            owners_text = note_match.group("owners")
            changed_text = note_match.group("changed")
            owner_names_lst = re.findall(r"(\w+) \(", owners_text)
            changed_names_lst = changed_text.split(", ")
            assert owner_names_lst == changed_names_lst, f"{file_name}: {template_line}"
            checked_notes_count += 1

    # Notek jest wiele, więc test nie przechodzi pusty.
    assert checked_notes_count >= 20


def test_repo_template_prompts_have_no_dev_comments() -> None:
    """Tekst do promptu każdego szablonu z `formaty/` jest bez komentarzy `dev:`, choć sam plik je ma."""
    # Pliki katalogu `formaty/`, które nie są szablonami.
    formats_dir = get_repo_formats_dir()
    non_template_names_lst = ["README.md", "starting_prompt.md"]

    # Każdy szablon: w pliku są komentarze `dev:`, a w tekście do promptu ich nie ma.
    for file_name in sorted(os.listdir(formats_dir)):
        # README i instrukcja dla modelu nie są wczytywane jako szablony.
        if file_name in non_template_names_lst:
            continue

        template_text = read_repo_template_text(file_name)
        prompt_text = load_repo_template(file_name).for_prompt()
        assert "<!-- dev:" in template_text, file_name
        assert "dev:" not in prompt_text, file_name


# Pozycje dopisuje krok, w którym powstaje klasa czytająca nazwę sekcji: (klasa, nazwa stałej w klasie, plik szablonu),
# np. (_planner.PlanCheck, "FRAMEWORK_SECTION", "plan.md").
@pytest.mark.parametrize(
    "owner_class, constant_name, template_file_name",
    [
        (_planner.PlanCheck, "SUMMARY_SECTION", "plan.md"),
        (_planner.PlanCheck, "FRAMEWORK_SECTION", "plan.md"),
        (_planner.PlanCheck, "KNOWLEDGE_SECTION", "plan.md"),
        (_file_note.FileNote, "GOAL_SECTION", "notatka.md"),
        (_file_note.FileNote, "STEPS_SECTION", "notatka.md"),
        (_file_note.FileNote, "ERRORS_SECTION", "notatka.md"),
        (_file_note.FileNote, "REMARKS_SECTION", "recenzja.md"),
        (_note_check.LineReferenceCheck, "FUNCTIONS_SECTION", "notatka.md"),
        (_note_check.LineReferenceCheck, "STEPS_SECTION", "notatka.md"),
        (_note_check.LineReferenceCheck, "ERRORS_SECTION", "notatka.md"),
        (_reports.NoteReports, "KNOWLEDGE_SECTION", "notatka.md"),
        (_examiner.QuestionCheck, "QUESTIONS_SECTION", "pytania_kontrolne.md"),
    ],
)
def test_class_section_name_constants_exist_in_templates(
    owner_class: type,
    constant_name: str,
    template_file_name: str,
) -> None:
    """Stała z nazwą sekcji w klasie istnieje jako sekcja w swoim szablonie, a notka `STAŁA NAZWA` tej sekcji wymienia klasę."""
    # Nazwa sekcji ze stałej klasy, sekcje szablonu i notki `STAŁA NAZWA` w szablonie.
    section_name = getattr(owner_class, constant_name)
    template = load_repo_template(template_file_name)
    fixed_name_notes_dic = read_fixed_name_notes(template_file_name)

    # Sekcja istnieje w szablonie i ma notkę, a notka wymienia klasę, która jej używa.
    assert section_name in template.sections_dic
    assert section_name in fixed_name_notes_dic
    assert owner_class.__name__ in fixed_name_notes_dic[section_name]


def test_index_writer_builds_exactly_the_sections_with_fixed_name_notes_in_index_template() -> None:
    """Sekcje składane przez `IndexWriter` (`SECTION_BUILDERS_DIC`) to dokładnie sekcje szablonu indeksu z notką `STAŁA NAZWA` wymieniającą `IndexWriter`; reszta jest kopiowana."""
    # Notki szablonu indeksu i sekcje szablonu
    template = load_repo_template("index.md")
    fixed_name_notes_dic = read_fixed_name_notes("index.md")
    builders_dic = _index_writer.IndexWriter.SECTION_BUILDERS_DIC

    # Klucze słownika to sekcje szablonu z notkami, każda notka wymienia klasę, a metody istnieją
    assert list(builders_dic) == list(fixed_name_notes_dic)
    assert all(section_name in template.sections_dic for section_name in builders_dic)
    assert all("IndexWriter" in note_text for note_text in fixed_name_notes_dic.values())
    assert all(hasattr(_index_writer.IndexWriter, method_name) for method_name in builders_dic.values())


def test_load_keeps_head_text_without_comments_and_document_text_without_dev_comments(tmp_path) -> None:
    """`head_text` to tekst przed pierwszą sekcją bez komentarzy (z pojedynczymi pustymi liniami), a `document_text` to cały szablon bez komentarzy `dev`, ale z pozostałymi."""
    template_text = (
        "<!-- dev: ZAKRES -->\n# Indeks: <robot>\n\n<!--\nOpis dla ludzi.\n-->\n\nWygenerowano: <data>\n<!-- dev: notka -->\n\n"
        "## Cel\n<!-- wymagane: Zdanie. -->\n\nStały tekst.\n"
    )
    template = make_template(tmp_path, template_text)

    # Nagłówek: tytuł i linia kodu, bez komentarzy i bez nadmiaru pustych linii
    assert template.head_text == "# Indeks: <robot>\n\nWygenerowano: <data>"

    # Dokument: bez komentarza `dev`, z komentarzem wymagalności, a sekcję można z niego wyciąć
    assert "dev:" not in template.document_text
    assert "<!-- wymagane: Zdanie. -->" in template.document_text
    assert template.cut_section(template.document_text, "Cel") == "Stały tekst."


# --- Linia `źródła z notatek` w szablonach przebiegów ---

def test_read_sources_returns_sections_from_sources_line_in_order(tmp_path):
    """`read_sources` zwraca nazwy sekcji z linii `źródła z notatek:` w kolejności z linii, bez spacji przy nazwach."""
    # Szablon z linią źródeł przed pierwszą sekcją.
    template_text = SAMPLE_TEMPLATE_TEXT.replace("## Cel", "źródła z notatek: Czynności,  Cel , Błędy i wyjątki\n\n## Cel", 1)
    template = make_template(tmp_path, template_text)

    # Nazwy w kolejności z linii.
    assert template.read_sources() == ["Czynności", "Cel", "Błędy i wyjątki"]


@pytest.mark.parametrize(
    "sources_line",
    ["", "źródła z notatek:", "źródła z notatek:  , "],
    ids=["brak linii", "pusta linia", "same przecinki"],
)
def test_read_sources_refuses_missing_or_empty_sources_line(tmp_path, sources_line):
    """Brak linii `źródła z notatek:` albo pusta lista kończy się `FormatError` z nazwą szablonu."""
    # Szablon bez listy źródeł.
    template = make_template(tmp_path, SAMPLE_TEMPLATE_TEXT.replace("## Cel", f"{sources_line}\n\n## Cel", 1))

    with pytest.raises(_formats.FormatError, match="notatka_pliku.*źródła z notatek"):
        template.read_sources()


@pytest.mark.parametrize("template_file_name", ["przebieg_frameworku.md", "przebieg_transakcji.md", "przebieg.md"])
def test_repo_flow_templates_name_existing_note_sections_as_sources(template_file_name: str) -> None:
    """Każdy szablon przebiegu ma niepustą listę źródeł, a każde źródło jest sekcją szablonu notatki (`cut_section` nie zgłosi rozjazdu)."""
    # Źródła szablonu przebiegu i sekcje szablonu notatki.
    sources_lst = load_repo_template(template_file_name).read_sources()
    note_template = load_repo_template("notatka.md")

    # Lista nie jest pusta, a nazwy istnieją w notatce.
    assert sources_lst
    assert all(source_name in note_template.sections_dic for source_name in sources_lst)
