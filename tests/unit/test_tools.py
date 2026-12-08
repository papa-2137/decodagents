"""Testy funkcji bezstanowych: odczyt obcych plików, numerowanie i liczenie linii, maskowanie sekretów, podział Markdown na sekcje, bezpieczna ścieżka, dopasowanie do wzorców nazw."""

import codecs
import os

import pytest

import decodagents.tools as _tools


POLISH_SAMPLE_TEXT = "# raport dzienny - zażółć gęślą jaźń\nOUTPUT_DIR = \"dane/wyjście\"\n"

SECRET_PATTERNS_LST = [
    r'''(?i)\b\w*(password|passwd|pwd|haslo|hasło|token|secret|api_?key)\b["']?\s*(?:=(?!=)|:)\s*(?!(?:str|int|bool|bytes|None|Any)\b)(?P<wartosc>"[^"\n]*"|'[^'\n]*'|[^\s,;()\[\]"']+(?![\[(\w.]))''',
    r"://[^/\s:@]+:(?P<wartosc>[^@\s/]+)@",
]


# --- Odczyt ---

def _write_bytes(
    tmp_path,
    file_bytes: bytes,
) -> str:
    """Zapisuje bajty do pliku w `tmp_path` i zwraca jego ścieżkę."""
    # Ustalenie ścieżki pliku testowego w katalogu tymczasowym.
    file_path = os.path.join(str(tmp_path), "plik.py")

    # Plik zapisujemy w trybie binarnym, żeby test sam wybierał kodowanie bajtów.
    with open(file_path, "wb") as opened_file:
        opened_file.write(file_bytes)

    return file_path


@pytest.mark.parametrize(
    "file_bytes",
    [
        POLISH_SAMPLE_TEXT.encode("utf-8"),
        codecs.BOM_UTF8 + POLISH_SAMPLE_TEXT.encode("utf-8"),
        codecs.BOM_UTF16_LE + POLISH_SAMPLE_TEXT.encode("utf-16-le"),
        codecs.BOM_UTF16_BE + POLISH_SAMPLE_TEXT.encode("utf-16-be"),
        POLISH_SAMPLE_TEXT.encode("cp1250"),
        POLISH_SAMPLE_TEXT.replace("\n", "\r\n").encode("cp1250"),
    ],
    ids=["utf-8", "utf-8-bom", "utf-16-le", "utf-16-be", "cp1250", "cp1250-crlf"],
)
def test_encodings_are_recognized(
    tmp_path,
    file_bytes: bytes,
) -> None:
    """Plik w każdym obsługiwanym kodowaniu czyta się jako ten sam tekst z końcami linii `\\n`."""
    # Zapisanie bajtów w danym kodowaniu do pliku i wczytanie go funkcją read_text_safe.
    file_path = _write_bytes(tmp_path, file_bytes)
    read_text = _tools.read_text_safe(file_path)

    # Sprawdzenie, czy odczytany tekst jest taki sam jak oryginał, z końcami linii `\n`.
    assert read_text == POLISH_SAMPLE_TEXT


def test_undecodable_bytes_are_replaced(
    tmp_path,
) -> None:
    """Bajty, których nie dekoduje ani UTF-8, ani cp1250, zamieniane są na znak zastępczy."""
    # Zapisanie bajtów, których nie da się odczytać żadnym kodowaniem (0x81 0x98 jest niepoprawne w UTF-8 i cp1250), i ich odczyt.
    file_path = _write_bytes(tmp_path, b"x = 1\n\x81\x98 koniec\r")
    read_text = _tools.read_text_safe(file_path)

    # Sprawdzenie, czy tekst wokół złych bajtów jest nienaruszony, `\r` zamieniony na `\n`, a złe bajty zastąpione znakiem zastępczym.
    assert read_text.startswith("x = 1\n")
    assert read_text.endswith(" koniec\n")
    assert "�" in read_text


def test_missing_file_raises_os_error(
    tmp_path,
) -> None:
    """Odczyt nieistniejącego pliku kończy się błędem OSError, a nie jest po cichu pominięty - decyduje wołający."""
    # Ścieżka pliku, którego nie ma w katalogu tymczasowym.
    missing_file_path = os.path.join(str(tmp_path), "brak.py")

    # Brak pliku musi zakończyć się błędem OSError.
    with pytest.raises(OSError):
        _tools.read_text_safe(missing_file_path)


# --- Numerowanie i liczenie linii ---

def test_number_lines_from_one() -> None:
    """Numery od 1, wyrównane do szerokości największego numeru; końcowy znak nowej linii nie daje pustej linii."""
    # Przygotowanie tekstu z 10 linii zakończonego znakiem nowej linii i ponumerowanie go.
    source_text = "\n".join(f"linia {line_number}" for line_number in range(1, 11)) + "\n"
    numbered_lines_lst = _tools.number_lines(source_text).split("\n")

    # Sprawdzenie, czy numery są wyrównane do szerokości "10", a po ostatniej linii nie ma pustej, numerowanej linii.
    assert numbered_lines_lst[0] == " 1 | linia 1"
    assert numbered_lines_lst[-1] == "10 | linia 10"
    assert len(numbered_lines_lst) == 10


def test_number_lines_of_chunk_keeps_file_numbers() -> None:
    """Kawałek pliku dostaje numery linii z całego pliku."""
    # Numerowanie trzech linii kawałka, który w całym pliku zaczyna się od linii 98.
    numbered_text = _tools.number_lines("a\n\nb", first_line_number=98)

    # Sprawdzenie, czy numery to 98, 99 i 100, wyrównane do szerokości trzech cyfr.
    assert numbered_text == " 98 | a\n 99 | \n100 | b"


@pytest.mark.parametrize(
    "source_text, expected_line_count",
    [
        ("", 0),
        ("a", 1),
        ("a\n", 1),
        ("a\n\nb\n", 3),
        ("\n", 1),
        ("a\n\n", 2),
    ],
    ids=["pusty", "bez końcowego znaku nowej linii", "z końcowym znakiem nowej linii", "pusta linia w środku", "sama nowa linia", "pusta linia na końcu"],
)
def test_count_lines_matches_number_lines(
    source_text: str,
    expected_line_count: int,
) -> None:
    """Liczba linii zgadza się z tym, ile linii numeruje `number_lines`; końcowy znak nowej linii nie dodaje linii."""
    # Liczba linii tekstu i liczba linii po ponumerowaniu tego samego tekstu (pusty tekst nie ma linii do numerowania).
    line_count = _tools.count_lines(source_text)
    numbered_line_count = len(_tools.number_lines(source_text).split("\n")) if source_text else 0

    # Sprawdzenie obu liczb z oczekiwaną.
    assert line_count == expected_line_count
    assert numbered_line_count == expected_line_count


# --- Sekrety ---

@pytest.mark.parametrize(
    "source_line, expected_masked_line",
    [
        ('DB_PASSWORD = "Tajne123!"', 'DB_PASSWORD = "***"'),
        ("api_key='sk-abc.def'", "api_key='***'"),
        ("  haslo: Zima2026", "  haslo: ***"),
        ('"token": "eyJhbGciOi"', '"token": "***"'),
        ('conn = "Server=db01;User Id=sa;Password=Tajne123;"', 'conn = "Server=db01;User Id=sa;Password=***;"'),
        ("url = postgres://robot:Sekret99@db01:5432/rpa", "url = postgres://robot:***@db01:5432/rpa"),
        ('client.login(user, password="abc".strip())', 'client.login(user, password="***".strip())'),
    ],
    ids=["stała", "klucz api", "yaml", "json", "napis połączenia", "adres url", "argument"],
)
def test_secret_values_are_masked(
    source_line: str,
    expected_masked_line: str,
) -> None:
    """Wartość sekretu jest zamaskowana, nazwa klucza zostaje."""
    # Zamaskowanie linii z sekretem wzorcami z configu.
    masked_line = _tools.mask_secrets(source_line, SECRET_PATTERNS_LST)

    # Sprawdzenie, czy zamaskowana jest tylko wartość, a nazwa klucza i reszta linii zostały.
    assert masked_line == expected_masked_line


def test_text_without_secrets_is_unchanged() -> None:
    """Tekst bez wartości sekretów - także odczyty zmiennych środowiskowych - zostaje bez zmian."""
    # Tekst z samymi odczytami zmiennych środowiskowych, porównaniami i definicją funkcji z parametrem password, bez wartości sekretów.
    source_text = (
        'haslo = os.environ["OMNI_PASSWORD"]\n'
        'token = os.getenv("CRM_TOKEN")\n'
        '"Authorization": "Bearer " + os.environ["CRM_TOKEN"],\n'
        'OUTPUT_DIR = "dane/wyjscie"\n'
        'if haslo is None or haslo == "":\n'
        "def login(self, username: str, password: str):\n"
    )

    # Maskowanie takiego tekstu nie może niczego zmienić.
    masked_text = _tools.mask_secrets(source_text, SECRET_PATTERNS_LST)
    assert masked_text == source_text


def test_masking_keeps_line_numbers() -> None:
    """Po maskowaniu liczba linii i ich kolejność się nie zmieniają."""
    # Zamaskowanie tekstu z jednym sekretem w drugiej linii.
    source_text = 'a = 1\npassword = "x"\n\nb = 2\n'
    masked_text = _tools.mask_secrets(source_text, SECRET_PATTERNS_LST)

    # Sprawdzenie, czy zmieniła się tylko linia z sekretem, a pozostałe (także pusta i końcowa) zostały na swoich miejscach.
    assert masked_text.split("\n") == ["a = 1", 'password = "***"', "", "b = 2", ""]


# --- Markdown ---

def test_find_sections_returns_names_and_line_ranges() -> None:
    """Każda sekcja `## ` dostaje nazwę, numer linii nagłówka i numer linii za końcem; tekst przed pierwszą sekcją jest pomijany."""
    # Dokument z tekstem przed sekcjami, dwiema sekcjami (druga z podsekcją) i pustą linią na końcu.
    markdown_lines_lst = ["# Tytuł", "wstęp", "## Cel", "tekst", "", "## Dane  ", "### Podsekcja", "tekst", ""]
    sections_lst = _tools.find_sections(markdown_lines_lst)

    # Sprawdzenie, czy sekcje mają nazwy bez spacji na brzegach, a podsekcja `###` została w sekcji Dane.
    assert sections_lst == [("Cel", 2, 5), ("Dane", 5, 9)]


def test_find_sections_ignores_headings_inside_code_blocks() -> None:
    """Linia `## ` wewnątrz bloku kodu nie zaczyna sekcji, a po zamknięciu bloku nagłówki znów działają."""
    # Dokument z blokiem kodu zawierającym nagłówek i sekcją po bloku.
    markdown_lines_lst = ["## Cel", "```markdown", "## To nie sekcja", "```", "## Dane", "tekst"]
    sections_lst = _tools.find_sections(markdown_lines_lst)

    # Sprawdzenie, czy sekcje to tylko Cel i Dane.
    assert sections_lst == [("Cel", 0, 4), ("Dane", 4, 6)]


def test_find_sections_returns_empty_list_without_sections() -> None:
    """Dokument bez nagłówków `## ` (także pusty) daje pustą listę sekcji."""
    # Dokument z samym nagłówkiem pierwszego poziomu i pusty dokument.
    only_title_lst = ["# Tytuł", "tekst"]
    empty_document_lst = [""]

    # Sprawdzenie, czy w obu dokumentach nie ma sekcji.
    assert _tools.find_sections(only_title_lst) == []
    assert _tools.find_sections(empty_document_lst) == []


@pytest.mark.parametrize(
    "markdown_text, expected_text",
    [
        ("a\n<!-- dev: notka -->\nb\n", "a\nb\n"),
        ("a\n<!-- dev: ZAKRES\nwiele linii\n-->\n\nb\n", "a\n\nb\n"),
        ("tekst <!-- dev: notka --> dalej\n", "tekst  dalej\n"),
        ("<!-- dev: a --> reszta\n<!-- wymagane: b -->\nc\n", " reszta\n<!-- wymagane: b -->\nc\n"),
        ("<!--dev: bez spacji-->\r\nb\r\n", "b\r\n"),
        ("  <!-- dev: z wcięciem -->\nb\n", "b\n"),
        ("b\n<!-- dev: na końcu bez nowej linii -->", "b\n"),
        (
            "<!-- wymagane: zostaje -->\n<!-- opcjonalne: zostaje -->\n<!-- developer: zostaje -->\n",
            "<!-- wymagane: zostaje -->\n<!-- opcjonalne: zostaje -->\n<!-- developer: zostaje -->\n",
        ),
    ],
    ids=[
        "cała linia", "kilka linii", "w środku linii", "dalszy komentarz nietknięty", "CRLF bez spacji",
        "z wcięciem", "na końcu pliku", "inne komentarze zostają",
    ],
)
def test_remove_dev_comments_removes_only_dev_comments(
    markdown_text: str,
    expected_text: str,
) -> None:
    """Komentarze `<!-- dev: ... -->` znikają (cała linia razem z końcem linii), a pozostałe komentarze i tekst zostają."""
    # Usunięcie komentarzy dla dewelopera z tekstu.
    text_without_dev_comments = _tools.remove_dev_comments(markdown_text)

    # Sprawdzenie, czy zniknęły tylko komentarze `dev:`.
    assert text_without_dev_comments == expected_text


# --- Ścieżki ---

@pytest.mark.parametrize(
    "relative_path, expected_path_parts_lst",
    [
        ("index.md", ["index.md"]),
        ("notatki/pliki/src/a.py.md", ["notatki", "pliki", "src", "a.py.md"]),
        ("notatki/../index.md", ["index.md"]),
    ],
    ids=["plik", "podkatalogi", "kropki wewnątrz katalogu"],
)
def test_safe_join_returns_path_inside_root(
    tmp_path,
    relative_path: str,
    expected_path_parts_lst: list[str],
) -> None:
    """Ścieżka leżąca wewnątrz katalogu jest zwracana jako pełna, znormalizowana."""
    # Połączenie katalogu wyników ze ścieżką względną leżącą wewnątrz tego katalogu.
    results_root = os.path.join(str(tmp_path), "wyniki")
    joined_path = _tools.safe_join(results_root, relative_path)

    # Sprawdzenie, czy wynik to bezwzględna, znormalizowana ścieżka w katalogu wyników.
    assert joined_path == os.path.join(os.path.abspath(results_root), *expected_path_parts_lst)


@pytest.mark.parametrize(
    "relative_path",
    ["../poza.md", "notatki/../../poza.md", "../wyniki2/plik.md", "", "."],
    ids=["w górę", "w górę z podkatalogu", "katalog o wspólnym przedrostku", "sam katalog", "kropka"],
)
def test_safe_join_refuses_path_outside_root(
    tmp_path,
    relative_path: str,
) -> None:
    """Ścieżka prowadząca poza katalog wyników (albo będąca samym katalogiem) kończy się błędem ValueError."""
    results_root = os.path.join(str(tmp_path), "wyniki")

    # Ścieżka poza katalogiem musi zostać odrzucona błędem ValueError.
    with pytest.raises(ValueError):
        _tools.safe_join(results_root, relative_path)


def test_safe_join_refuses_absolute_path(
    tmp_path,
) -> None:
    """Ścieżka bezwzględna nie przechodzi, nawet gdy wygląda jak część nazwy pliku robota."""
    # Katalog wyników i bezwzględna ścieżka do pliku w zupełnie innym miejscu.
    results_root = os.path.join(str(tmp_path), "wyniki")
    absolute_path = os.path.abspath(os.path.join(os.sep, "inne", "plik.md"))

    # Ścieżka bezwzględna musi zostać odrzucona błędem ValueError.
    with pytest.raises(ValueError):
        _tools.safe_join(results_root, absolute_path)


# --- Wzorce nazw ---

@pytest.mark.parametrize(
    "relative_path, patterns_lst, expected_is_matching",
    [
        ("main.py", ["*.py"], True),
        ("src/modul/main.py", ["*.py"], True),
        ("src/Modul.PY", ["*.py"], True),
        ("src/venv", ["venv"], True),
        ("src/venv2", ["venv"], False),
        ("docs/a/b.md", ["docs/*"], True),
        ("src/docs/a.md", ["docs/*"], False),
        ("main.py", ["*.md", "*.py"], True),
        ("main.py", [], False),
    ],
    ids=["rozszerzenie", "nazwa w podkatalogu", "wielkość liter", "nazwa katalogu", "inna nazwa katalogu", "wzorzec ze ścieżką",
         "wzorzec ze ścieżką nie pasuje głębiej", "drugi wzorzec", "brak wzorców"],
)
def test_matches_any_pattern(
    relative_path: str,
    patterns_lst: list[str],
    expected_is_matching: bool,
) -> None:
    """Wzorzec bez `/` pasuje do nazwy pliku w dowolnym podkatalogu, wzorzec z `/` do całej ścieżki; wielkość liter nie ma znaczenia."""
    # Dopasowanie ścieżki do wzorców.
    is_matching = _tools.matches_any_pattern(relative_path, patterns_lst)

    # Sprawdzenie wyniku.
    assert is_matching is expected_is_matching
