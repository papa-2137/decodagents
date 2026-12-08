"""Funkcje bezstanowe: odczyt obcych plików, numerowanie linii, maskowanie sekretów, bezpieczna ścieżka.

Istnieje, bo roboty piszą ludzie na Windows: pliki są w UTF-8 z BOM i bez, w cp1250, czasem w UTF-16.
Jedno miejsce odczytu sprawia, że problem kodowań nie wraca w każdym module, a obcy plik nigdy nie przerywa
przebiegu błędem dekodowania. Tu też leży ochrona przed wyciekiem sekretu do modelu i przed zapisem poza
katalogiem wyników.
Warstwa: narzędzia bezstanowe, bez wiedzy o projekcie, agentach i formatach; wszystko, co ma stan,
jest klasą-feature w swoim module.
"""

import codecs
import os
import re


# --- Odczyt ---

def _decode(
    data: bytes,
) -> str:
    """Dekoduje bajty: BOM (UTF-8, UTF-16 LE/BE), potem ścisły UTF-8, cp1250, na końcu UTF-8 z zamianą złych bajtów."""
    boms = [
        (codecs.BOM_UTF8, "utf-8"),
        (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"),
    ]
    for bom, encoding in boms:
        if data.startswith(bom):
            text = data[len(bom):].decode(encoding, errors="replace")
            return text
    for encoding in ("utf-8", "cp1250"):
        try:
            text = data.decode(encoding)
            return text
        except UnicodeDecodeError:
            pass
    text = data.decode("utf-8", errors="replace")
    return text


def read_text_safe(
    path: str,
) -> str:
    """Czyta plik analizowanego projektu jako tekst, z rozpoznaniem kodowania; końce linii zawsze `\\n`.

    Kolejność: BOM (UTF-8, UTF-16 LE, UTF-16 BE), bez BOM ścisły UTF-8, potem cp1250,
    a na końcu UTF-8 z zamianą złych bajtów na znak zastępczy.

    Po co: obce pliki mają różne kodowania; jedno miejsce odczytu daje wszystkim modułom
    ten sam, poprawny tekst i nigdy nie kończy się błędem dekodowania.

    Uwaga: cp1250 dekoduje prawie każdy ciąg bajtów, więc plik w innym kodowaniu 8-bitowym
    (np. cp1252) przeczyta się bez błędu, ale z innymi znakami w miejscach liter spoza ASCII.
    Błąd dostępu do pliku (`OSError`) nie jest tu łapany - decyduje wołający.
    """
    with open(path, "rb") as file:
        data = file.read()
    text = _decode(data).replace("\r\n", "\n").replace("\r", "\n")
    return text


# --- Numerowanie ---

def number_lines(
    text: str,
    start: int = 1,
) -> str:
    """Zwraca tekst z numerem przed każdą linią (`  12 | kod`), numerując od `start`.

    Po co: model cytuje plik:linia; numery w prompcie muszą być numerami linii w całym
    pliku, także gdy analizuje tylko kawałek (wtedy `start` to pierwsza linia kawałka).

    Uwaga: numery są wyrównane do prawej do szerokości największego numeru; końcowy znak
    nowej linii nie daje pustej, numerowanej linii.
    """
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    width = len(str(start + max(len(lines) - 1, 0)))
    numbered = "\n".join(f"{start + index:>{width}} | {line}" for index, line in enumerate(lines))
    return numbered


# --- Sekrety ---

def _mask_value(
    value: str,
) -> str:
    """Zwraca zamaskowaną wartość; cudzysłowy wokół wartości zostają."""
    quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'"
    masked = f"{value[0]}***{value[0]}" if quoted else "***"
    return masked


def _mask_match(
    match: re.Match,
) -> str:
    """Składa dopasowanie z zamaskowaną grupą `wartosc`."""
    start = match.start("wartosc") - match.start()
    end = match.end("wartosc") - match.start()
    whole = match.group(0)
    replaced = whole[:start] + _mask_value(match.group("wartosc")) + whole[end:]
    return replaced


def mask_secrets(
    text: str,
    patterns: list[str],
) -> str:
    """Zamienia na `***` wartości sekretów: grupę `wartosc` każdego dopasowania wzorców, linia po linii.

    Po co: hasła i tokeny wpisane w kod albo config robota nie mogą trafić do modelu;
    nazwa klucza zostaje, więc model nadal wie, że w tym miejscu jest hasło.

    Uwaga: maskowanie działa w obrębie jednej linii, więc liczba i numery linii się nie zmieniają.
    Każdy wzorzec musi mieć grupę `wartosc` (sprawdza to `Config` dla `scan.secret_values`).
    """
    compiled = [re.compile(pattern) for pattern in patterns]
    lines = text.split("\n")
    for index, line in enumerate(lines):
        for regex in compiled:
            line = regex.sub(_mask_match, line)
        lines[index] = line
    masked_text = "\n".join(lines)
    return masked_text


# --- Ścieżki ---

def safe_join(
    root: str,
    relative: str,
) -> str:
    """Łączy katalog ze ścieżką względną i zwraca pełną ścieżkę leżącą wewnątrz katalogu.

    Po co: zapis i odczyt, których ścieżka powstaje z nazwy pliku obcego robota, nie mogą wyjść
    poza katalog (przez `..` ani przez ścieżkę bezwzględną).

    Uwaga: błąd (`ValueError`) także dla samego katalogu - wynik ma być zawsze elementem w środku.
    """
    directory = os.path.abspath(root)
    target = os.path.normpath(os.path.join(directory, relative))
    try:
        inside = os.path.commonpath([directory, target]) == directory and target != directory
    except ValueError:
        inside = False
    if not inside:
        raise ValueError(f"Ścieżka wychodzi poza katalog {directory}: {relative}")
    return target
