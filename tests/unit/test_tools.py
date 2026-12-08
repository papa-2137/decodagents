"""Testy funkcji bezstanowych: odczyt obcych plików, numerowanie, maskowanie sekretów, bezpieczna ścieżka."""

import codecs
import os

import pytest

import decodagents.tools as _tools


TEXT = "# raport dzienny - zażółć gęślą jaźń\nOUTPUT_DIR = \"dane/wyjście\"\n"

SECRET_PATTERNS = [
    r'''(?i)\b\w*(password|passwd|pwd|haslo|hasło|token|secret|api_?key)\b["']?\s*(?:=(?!=)|:)\s*(?!(?:str|int|bool|bytes|None|Any)\b)(?P<wartosc>"[^"\n]*"|'[^'\n]*'|[^\s,;()\[\]"']+(?![\[(\w.]))''',
    r"://[^/\s:@]+:(?P<wartosc>[^@\s/]+)@",
]


# --- Odczyt ---

def _write_bytes(
    tmp_path,
    data: bytes,
) -> str:
    """Zapisuje bajty do pliku w `tmp_path` i zwraca jego ścieżkę."""
    path = os.path.join(str(tmp_path), "plik.py")
    with open(path, "wb") as file:
        file.write(data)
    return path


@pytest.mark.parametrize(
    "data",
    [
        TEXT.encode("utf-8"),
        codecs.BOM_UTF8 + TEXT.encode("utf-8"),
        codecs.BOM_UTF16_LE + TEXT.encode("utf-16-le"),
        codecs.BOM_UTF16_BE + TEXT.encode("utf-16-be"),
        TEXT.encode("cp1250"),
        TEXT.replace("\n", "\r\n").encode("cp1250"),
    ],
    ids=["utf-8", "utf-8-bom", "utf-16-le", "utf-16-be", "cp1250", "cp1250-crlf"],
)
def test_encodings_are_recognized(
    tmp_path,
    data: bytes,
) -> None:
    """Plik w każdym obsługiwanym kodowaniu czyta się jako ten sam tekst z końcami linii `\\n`."""
    path = _write_bytes(tmp_path, data)
    assert _tools.read_text_safe(path) == TEXT


def test_undecodable_bytes_are_replaced(
    tmp_path,
) -> None:
    """Bajty, których nie dekoduje ani UTF-8, ani cp1250, zamieniane są na znak zastępczy."""
    path = _write_bytes(tmp_path, b"x = 1\n\x81\x98 koniec\r")
    text = _tools.read_text_safe(path)
    assert text.startswith("x = 1\n")
    assert text.endswith(" koniec\n")
    assert "�" in text


def test_missing_file_raises_os_error(
    tmp_path,
) -> None:
    """Brak pliku nie jest ukrywany - decyduje wołający."""
    with pytest.raises(OSError):
        _tools.read_text_safe(os.path.join(str(tmp_path), "brak.py"))


# --- Numerowanie ---

def test_number_lines_from_one() -> None:
    """Numery od 1, wyrównane do szerokości największego numeru; końcowy znak nowej linii nie daje pustej linii."""
    text = "\n".join(f"linia {n}" for n in range(1, 11)) + "\n"
    numbered = _tools.number_lines(text).split("\n")
    assert numbered[0] == " 1 | linia 1"
    assert numbered[-1] == "10 | linia 10"
    assert len(numbered) == 10


def test_number_lines_of_chunk_keeps_file_numbers() -> None:
    """Kawałek pliku dostaje numery linii z całego pliku."""
    numbered = _tools.number_lines("a\n\nb", start=98)
    assert numbered == " 98 | a\n 99 | \n100 | b"


# --- Sekrety ---

@pytest.mark.parametrize(
    "line, expected",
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
    line: str,
    expected: str,
) -> None:
    """Wartość sekretu jest zamaskowana, nazwa klucza zostaje."""
    assert _tools.mask_secrets(line, SECRET_PATTERNS) == expected


def test_text_without_secrets_is_unchanged() -> None:
    """Tekst bez wartości sekretów - także odczyty zmiennych środowiskowych - zostaje bez zmian."""
    text = (
        'haslo = os.environ["OMNI_PASSWORD"]\n'
        'token = os.getenv("CRM_TOKEN")\n'
        '"Authorization": "Bearer " + os.environ["CRM_TOKEN"],\n'
        'OUTPUT_DIR = "dane/wyjscie"\n'
        'if haslo is None or haslo == "":\n'
        "def login(self, username: str, password: str):\n"
    )
    assert _tools.mask_secrets(text, SECRET_PATTERNS) == text


def test_masking_keeps_line_numbers() -> None:
    """Po maskowaniu liczba linii i ich kolejność się nie zmieniają."""
    text = 'a = 1\npassword = "x"\n\nb = 2\n'
    masked = _tools.mask_secrets(text, SECRET_PATTERNS)
    assert masked.split("\n") == ["a = 1", 'password = "***"', "", "b = 2", ""]


# --- Ścieżki ---

@pytest.mark.parametrize(
    "relative, parts",
    [
        ("index.md", ["index.md"]),
        ("notatki/pliki/src/a.py.md", ["notatki", "pliki", "src", "a.py.md"]),
        ("notatki/../index.md", ["index.md"]),
    ],
    ids=["plik", "podkatalogi", "kropki wewnątrz katalogu"],
)
def test_safe_join_returns_path_inside_root(
    tmp_path,
    relative: str,
    parts: list[str],
) -> None:
    """Ścieżka leżąca wewnątrz katalogu jest zwracana jako pełna, znormalizowana."""
    root = os.path.join(str(tmp_path), "wyniki")
    assert _tools.safe_join(root, relative) == os.path.join(os.path.abspath(root), *parts)


@pytest.mark.parametrize(
    "relative",
    ["../poza.md", "notatki/../../poza.md", "../wyniki2/plik.md", "", "."],
    ids=["w górę", "w górę z podkatalogu", "katalog o wspólnym przedrostku", "sam katalog", "kropka"],
)
def test_safe_join_refuses_path_outside_root(
    tmp_path,
    relative: str,
) -> None:
    """Wyjście poza katalog i sam katalog są odrzucane."""
    root = os.path.join(str(tmp_path), "wyniki")
    with pytest.raises(ValueError):
        _tools.safe_join(root, relative)


def test_safe_join_refuses_absolute_path(
    tmp_path,
) -> None:
    """Ścieżka bezwzględna nie przechodzi, nawet gdy wygląda jak część nazwy pliku robota."""
    root = os.path.join(str(tmp_path), "wyniki")
    absolute = os.path.abspath(os.path.join(os.sep, "inne", "plik.md"))
    with pytest.raises(ValueError):
        _tools.safe_join(root, absolute)
