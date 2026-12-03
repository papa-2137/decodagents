"""Testy odczytu obcych plików (`decodagents/files.py`)."""

import codecs
import os

import pytest

import decodagents.files as _files


TEXT = "# raport dzienny - zażółć gęślą jaźń\nOUTPUT_DIR = \"dane/wyjście\"\n"


# --- Dane testowe ---

def _write_bytes(
    tmp_path,
    data: bytes,
) -> str:
    """Zapisuje bajty do pliku w `tmp_path` i zwraca jego ścieżkę."""
    path = os.path.join(str(tmp_path), "plik.py")
    with open(path, "wb") as file:
        file.write(data)
    return path


# --- Odczyt ---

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
    assert _files.read_text_safe(path) == TEXT


def test_undecodable_bytes_are_replaced(
    tmp_path,
) -> None:
    """Bajty, których nie dekoduje ani UTF-8, ani cp1250, zamieniane są na znak zastępczy."""
    path = _write_bytes(tmp_path, b"x = 1\n\x81\x98 koniec\r")
    text = _files.read_text_safe(path)
    assert text.startswith("x = 1\n")
    assert text.endswith(" koniec\n")
    assert "�" in text


def test_missing_file_raises_os_error(
    tmp_path,
) -> None:
    """Brak pliku nie jest ukrywany - decyduje wołający."""
    with pytest.raises(OSError):
        _files.read_text_safe(os.path.join(str(tmp_path), "brak.py"))


# --- Numerowanie ---

def test_number_lines_from_one() -> None:
    """Numery od 1, wyrównane do szerokości największego numeru; końcowy znak nowej linii nie daje pustej linii."""
    text = "\n".join(f"linia {n}" for n in range(1, 11)) + "\n"
    numbered = _files.number_lines(text).split("\n")
    assert numbered[0] == " 1 | linia 1"
    assert numbered[-1] == "10 | linia 10"
    assert len(numbered) == 10


def test_number_lines_of_chunk_keeps_file_numbers() -> None:
    """Kawałek pliku dostaje numery linii z całego pliku."""
    numbered = _files.number_lines("a\n\nb", start=98)
    assert numbered == " 98 | a\n 99 | \n100 | b"
