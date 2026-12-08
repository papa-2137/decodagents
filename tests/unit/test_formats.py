"""Testy `decodagents/formats.py`: wczytanie szablonu, wymagalność sekcji, kontrola nagłówków, wycinanie i uzupełnianie sekcji."""

import os

import pytest

import decodagents.formats as _formats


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
        ("## Cel\nTreść bez komentarza.\n", "brak komentarza z wymagalnością"),
        ("## Cel\n<!-- może: coś -->\n", "nieznana wymagalność"),
        ("## Cel\n<!-- wymagane dla: -->\n", "po `wymagane dla:` brak roli"),
        ("## Cel\n<!-- wymagane -->\n\n## Cel\n<!-- wymagane -->\n", "występuje dwa razy"),
    ],
    ids=["bez sekcji", "bez komentarza", "nieznana wymagalność", "wymagane dla bez roli", "powtórzona sekcja"],
)
def test_load_refuses_invalid_template(
    tmp_path,
    template_text: str,
    expected_message_part: str,
) -> None:
    """Zły szablon (bez sekcji, bez komentarza, z nieznaną wymagalnością, z powtórzoną sekcją) kończy się błędem `FormatError`."""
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


def test_check_headings_reports_section_outside_template_and_repeated(tmp_path):
    """Sekcja spoza szablonu i sekcja powtórzona są zgłaszane osobnymi problemami."""
    # Dokument z obcą sekcją `Historia` i dwiema sekcjami `Cel`.
    document_text = "## Cel\nA\n\n## Historia\nB\n\n## Cel\nC\n\n## Funkcje\nD\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Oba problemy w kolejności pierwszego wystąpienia nazw.
    assert problems_lst == ["Sekcja `## Cel` występuje 2 razy.", "Sekcja spoza szablonu: `## Historia`."]


def test_check_headings_reports_wrong_order(tmp_path):
    """Sekcje w innej kolejności niż w szablonie dają problem z pełną oczekiwaną kolejnością."""
    # Dokument, w którym `Funkcje` stoją przed `Cel`.
    document_text = "## Funkcje\nA\n\n## Cel\nB\n\n## Braki wiedzy\nBrak.\n"

    # Kontrola nagłówków dla pliku z kodem.
    template = make_template(tmp_path)
    problems_lst = template.check_headings(document_text, "kod")

    # Jedyny problem to kolejność, z listą w kolejności szablonu.
    assert problems_lst == ["Zła kolejność sekcji. Oczekiwana kolejność: Cel, Funkcje, Dane, Braki wiedzy."]


@pytest.mark.parametrize(
    "goal_body, expected_problems_lst",
    [
        ("", ["Wymagana sekcja `## Cel` jest pusta."]),
        ("<!-- wymagane: Jedno zdanie o celu pliku. -->\n", ["Wymagana sekcja `## Cel` jest pusta."]),
        ("Brak.\n", []),
    ],
    ids=["bez treści", "sam komentarz", "słowo Brak"],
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


# --- Szablony z repozytorium ---

def get_repo_formats_dir() -> str:
    """Zwraca ścieżkę katalogu `formaty/` z repozytorium, liczoną od katalogu testów."""
    formats_dir = os.path.join(os.path.dirname(__file__), "..", "..", "formaty")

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
        ("plan.md", ["Podsumowanie", "Framework", "Kolejność czytania", "Pliki"], []),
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
        (
            "przekroje.md",
            ["Dane i łańcuchy", "Błędy", "Ustawienia", "Systemy i dostępy", "Terminy"],
            ["Dane i łańcuchy", "Błędy", "Ustawienia", "Systemy i dostępy", "Terminy"],
        ),
        ("pytania_kontrolne.md", ["Pytania"], []),
        ("przeglad_indeksu.md", ["Co robi robot", "Przepływ od początku do końca", "Najważniejsze ryzyka"], []),
        (
            "index.md",
            [
                "Przegląd", "Jak czytać ten zestaw", "Kolejność czytania", "Spis notatek", "Pliki wyników",
                "Drzewo plików", "Pokrycie",
            ],
            ["Pokrycie"],
        ),
    ],
    ids=[
        "plan", "recenzja", "przebieg_frameworku", "przebieg_transakcji", "przebieg", "przekroje",
        "pytania_kontrolne", "przeglad_indeksu", "index",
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
    # Odczyt instrukcji z katalogu `formaty/`.
    starting_prompt_path = os.path.join(get_repo_formats_dir(), "starting_prompt.md")
    with open(starting_prompt_path, encoding="utf-8") as starting_prompt_file:
        starting_prompt_text = starting_prompt_file.read()

    # Instrukcja zaczyna pracę od indeksu, a nie ma w niej znaczników `{...}` ani `<robot>` i `<data>`.
    assert "`index.md`" in starting_prompt_text
    assert "{" not in starting_prompt_text
    assert "<robot>" not in starting_prompt_text
    assert "<data>" not in starting_prompt_text
