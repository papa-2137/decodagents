"""Odczyt plików analizowanego projektu: rozpoznanie kodowania i numerowanie linii dla modelu.

Istnieje, bo roboty piszą ludzie na Windows: pliki w UTF-8 z BOM i bez, w cp1250, czasem
w UTF-16 (eksporty, skrypty PowerShell). Jedna funkcja odczytu sprawia, że problem kodowań
nie wraca w każdym module, a obcy plik nigdy nie przerywa przebiegu błędem dekodowania
(reguła 3 w `AGENTS.md`).
Maskuje też wartości sekretów przed wysłaniem tekstu do modelu (reguła 15).
Warstwa: rdzeń, używany przez skaner, technologie i agentów (kod dla modelu).
"""

import codecs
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

    Uwaga: numery są wyrównane do prawej do szerokości największego numeru.
    """
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    width = len(str(start + max(len(lines) - 1, 0)))
    numbered = "\n".join(f"{start + index:>{width}} | {line}" for index, line in enumerate(lines))
    return numbered


# --- Sekrety ---

def _masked(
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
    replaced = whole[:start] + _masked(match.group("wartosc")) + whole[end:]
    return replaced


def mask_secrets(
    text: str,
    patterns: list[str],
) -> str:
    """Zamienia na `***` wartości sekretów: grupę `wartosc` każdego dopasowania wzorców, linia po linii.

    Po co: hasła i tokeny wpisane w kod albo config robota nie mogą trafić do modelu (reguła 15);
    nazwa klucza zostaje, więc model nadal wie, że w tym miejscu jest hasło.

    Uwaga: maskowanie działa w obrębie jednej linii, więc liczba i numery linii się nie zmieniają.
    Wzorce pochodzą z `scan.secret_values` (config sprawdza, że mają grupę `wartosc`).
    """
    compiled = [re.compile(pattern) for pattern in patterns]
    lines = text.split("\n")
    for index, line in enumerate(lines):
        for regex in compiled:
            line = regex.sub(_mask_match, line)
        lines[index] = line
    masked_text = "\n".join(lines)
    return masked_text
