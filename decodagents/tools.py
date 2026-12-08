"""Funkcje bezstanowe: odczyt obcych plików, numerowanie i liczenie linii, maskowanie sekretów, podział Markdown na sekcje, usuwanie komentarzy dla dewelopera, bezpieczna ścieżka, dopasowanie ścieżki do wzorców nazw.

Istnieje, bo roboty piszą ludzie na Windows: pliki są w UTF-8 z BOM i bez, w cp1250, czasem w UTF-16.
Jedno miejsce odczytu sprawia, że problem kodowań nie wraca w każdym module, a obcy plik nigdy nie przerywa
przebiegu błędem dekodowania. Tu też leży ochrona przed wyciekiem sekretu do modelu i przed zapisem poza
katalogiem wyników.
Warstwa: narzędzia bezstanowe, bez wiedzy o projekcie, agentach i formatach; wszystko, co ma stan,
jest klasą-feature w swoim module.
"""

import codecs
import fnmatch
import os
import re


# --- Odczyt ---

def _decode(
    file_bytes: bytes,
) -> str:
    """Zamienia bajty pliku na tekst, wybierając kodowanie według ustalonej kolejności.

    Najpierw szuka na początku bajtów znacznika kolejności (BOM) UTF-8, UTF-16 little-endian lub
    UTF-16 big-endian i odcina go. Gdy BOM-u nie ma, próbuje ścisłego UTF-8, potem cp1250.
    Gdy żadne z nich nie pasuje, dekoduje jako UTF-8 i zamienia niepasujące bajty na znak zastępczy.
    Nie zmienia końców linii - robi to `read_text_safe`.
    """
    # Sprawdzamy po kolei, czy bajty zaczynają się od znacznika kolejności (BOM) UTF-8, UTF-16 LE albo UTF-16 BE.
    known_boms_lst = [
        (codecs.BOM_UTF8, "utf-8"),
        (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"),
    ]
    for bom_bytes, encoding_name in known_boms_lst:
        # Rozpoznany BOM rozstrzyga o kodowaniu, więc po odcięciu go od razu zwracamy tekst.
        if file_bytes.startswith(bom_bytes):
            decoded_text = file_bytes[len(bom_bytes):].decode(encoding_name, errors="replace")
            return decoded_text

    # Bez BOM-u próbujemy kolejno ścisłego UTF-8 i cp1250; pierwsze kodowanie, które pasuje, wygrywa.
    strict_encodings_lst = ["utf-8", "cp1250"]
    for encoding_name in strict_encodings_lst:
        # Ścisłe dekodowanie kończy się błędem, gdy bajty nie są poprawne w danym kodowaniu.
        try:
            decoded_text = file_bytes.decode(encoding_name)
            return decoded_text
        except UnicodeDecodeError:
            pass

    # Ostatnia deska ratunku: UTF-8 z zamianą niepasujących bajtów na znak zastępczy, żeby odczyt nigdy nie zawiódł.
    decoded_text = file_bytes.decode("utf-8", errors="replace")
    return decoded_text


def read_text_safe(
    file_path: str,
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
    # Plik czytamy jako surowe bajty, bo kodowanie dopiero rozpoznajemy.
    with open(file_path, "rb") as opened_file:
        file_bytes = opened_file.read()

    # Rozpoznanie kodowania i ujednolicenie końców linii do `\n` (Windows i stare Mac używają `\r\n` i `\r`).
    file_text = _decode(file_bytes).replace("\r\n", "\n").replace("\r", "\n")
    return file_text


# --- Numerowanie i liczenie linii ---

def _split_lines(
    text_to_split: str,
) -> list[str]:
    """Dzieli tekst na linie; końcowy znak nowej linii nie daje pustej linii na końcu.

    Po co: numerowanie i liczenie linii muszą zgadzać się co do tego, ile linii ma plik,
    więc korzystają z jednego podziału.
    """
    # Podział tekstu na linie.
    text_lines_lst = text_to_split.split("\n")

    # Tekst zakończony znakiem nowej linii daje po podziale pustą linię na końcu; usuwamy ją, bo nie jest linią pliku.
    if text_lines_lst and text_lines_lst[-1] == "":
        text_lines_lst = text_lines_lst[:-1]

    return text_lines_lst


def number_lines(
    text_to_number: str,
    first_line_number: int = 1,
) -> str:
    """Zwraca tekst z numerem przed każdą linią (`  12 | kod`), numerując od `first_line_number`.

    Po co: model cytuje plik:linia; numery w prompcie muszą być numerami linii w całym
    pliku, także gdy analizuje tylko kawałek (wtedy `first_line_number` to pierwsza linia kawałka).

    Uwaga: numery są wyrównane do prawej do szerokości największego numeru; końcowy znak
    nowej linii nie daje pustej, numerowanej linii.
    """
    # Podział tekstu na linie (bez pustej linii po końcowym znaku nowej linii, żeby nie dostała numeru).
    text_lines_lst = _split_lines(text_to_number)

    # Obliczenie szerokości największego numeru (do wyrównania do prawej) i zbudowanie tekstu z numerami.
    number_width = len(str(first_line_number + max(len(text_lines_lst) - 1, 0)))
    numbered_text = "\n".join(
        f"{first_line_number + line_offset:>{number_width}} | {line_text}"
        for line_offset, line_text in enumerate(text_lines_lst)
    )
    return numbered_text


def count_lines(
    text_to_count: str,
) -> int:
    """Zwraca liczbę linii tekstu tak, jak liczy je `number_lines`: pusty tekst ma 0 linii, końcowy znak nowej linii nie dodaje linii.

    Po co: skaner zapisuje w mapie projektu liczbę linii każdego pliku z notatką, a numery linii
    w notatkach i kontrola linii opierają się na tym samym liczeniu.
    """
    # Liczba linii z tego samego podziału, którego używa numerowanie.
    text_lines_lst = _split_lines(text_to_count)
    line_count = len(text_lines_lst)

    return line_count


# --- Sekrety ---

def _mask_value(
    secret_value: str,
) -> str:
    """Zwraca zamaskowaną wartość sekretu, czyli `***`; jeśli wartość jest w cudzysłowie, cudzysłowy zostają."""
    # Ustalenie, czy wartość jest otoczona takimi samymi cudzysłowami, i zbudowanie zamaskowanej wartości z ich zachowaniem.
    is_quoted = len(secret_value) >= 2 and secret_value[0] == secret_value[-1] and secret_value[0] in "\"'"
    masked_value = f"{secret_value[0]}***{secret_value[0]}" if is_quoted else "***"
    return masked_value


def _mask_match(
    secret_match: re.Match,
) -> str:
    """Zwraca dopasowany fragment tekstu, w którym grupa `wartosc` jest zastąpiona zamaskowaną wartością.

    Reszta dopasowania (np. nazwa klucza i znak `=`) zostaje bez zmian.
    """
    # Ustalenie położenia grupy wartosc wewnątrz dopasowanego fragmentu.
    secret_start = secret_match.start("wartosc") - secret_match.start()
    secret_end = secret_match.end("wartosc") - secret_match.start()
    matched_text = secret_match.group(0)

    # Złożenie fragmentu: początek dopasowania, zamaskowana wartość, koniec dopasowania.
    masked_match = matched_text[:secret_start] + _mask_value(secret_match.group("wartosc")) + matched_text[secret_end:]
    return masked_match


def mask_secrets(
    text_to_mask: str,
    secret_patterns_lst: list[str],
) -> str:
    """Zamienia na `***` wartości sekretów: grupę `wartosc` każdego dopasowania wzorców, linia po linii.

    Po co: hasła i tokeny wpisane w kod albo config robota nie mogą trafić do modelu;
    nazwa klucza zostaje, więc model nadal wie, że w tym miejscu jest hasło.

    Uwaga: maskowanie działa w obrębie jednej linii, więc liczba i numery linii się nie zmieniają.
    Każdy wzorzec musi mieć grupę `wartosc` (sprawdza to `Config` dla `scan.secret_values`).
    """
    # Skompilowanie wzorców i podział tekstu na linie.
    compiled_patterns_lst = [re.compile(secret_pattern) for secret_pattern in secret_patterns_lst]
    text_lines_lst = text_to_mask.split("\n")

    # Maskujemy każdą linię osobno, żeby liczba i numery linii się nie zmieniły.
    for line_index, line_text in enumerate(text_lines_lst):
        # Do tej samej linii stosujemy po kolei wszystkie wzorce.
        for compiled_pattern in compiled_patterns_lst:
            line_text = compiled_pattern.sub(_mask_match, line_text)

        # Zapisanie zamaskowanej linii na miejscu oryginalnej.
        text_lines_lst[line_index] = line_text

    # Złożenie linii z powrotem w jeden tekst.
    masked_text = "\n".join(text_lines_lst)
    return masked_text


# --- Markdown ---

def find_sections(
    markdown_lines_lst: list[str],
) -> list[tuple[str, int, int]]:
    """Znajduje w liniach dokumentu Markdown sekcje `## nazwa` i zwraca listę trójek (nazwa, numer linii nagłówka, numer linii za końcem sekcji).

    Po co: kontrola nagłówków, wycinanie sekcji i uzupełnianie pustych sekcji pracują na tych samych
    sekcjach, podzielonych w jeden sposób.

    Uwaga: numery to indeksy na liście linii (od zera). Sekcja kończy się przed następnym nagłówkiem `## `
    albo na końcu dokumentu, więc jej treść to linie od numeru nagłówka plus jeden do numeru końca (bez niego).
    Nagłówki `### ` i niższe należą do sekcji. Linia `## ` wewnątrz bloku kodu (między liniami zaczynającymi
    się od ```) nie zaczyna sekcji. Tekst przed pierwszą sekcją nie należy do żadnej sekcji.
    """
    # Nazwy sekcji i numery linii ich nagłówków; stan "w bloku kodu" zmienia każda linia zaczynająca się od trzech grawisów.
    section_names_lst = []
    heading_indexes_lst = []
    inside_code_block = False

    # Przejście po liniach dokumentu w poszukiwaniu nagłówków `## ` poza blokami kodu.
    for line_index, markdown_line in enumerate(markdown_lines_lst):
        # Linia otwierająca albo zamykająca blok kodu zmienia stan.
        if markdown_line.startswith("```"):
            inside_code_block = not inside_code_block

        # Nagłówek sekcji poza blokiem kodu: zapamiętanie nazwy bez spacji na brzegach i numeru linii.
        if not inside_code_block and markdown_line.startswith("## "):
            section_names_lst.append(markdown_line[3:].strip())
            heading_indexes_lst.append(line_index)

    # Koniec każdej sekcji to początek następnej, a ostatniej - koniec dokumentu.
    end_indexes_lst = heading_indexes_lst[1:] + [len(markdown_lines_lst)]
    sections_lst = list(zip(section_names_lst, heading_indexes_lst, end_indexes_lst))
    return sections_lst


def remove_dev_comments(
    markdown_text: str,
) -> str:
    """Usuwa z tekstu Markdown komentarze dla dewelopera: każdy komentarz od `<!-- dev:` do najbliższego `-->`, także wielolinijkowy.

    Po co: szablony w `formaty/` niosą notatki dla osób, które je zmieniają (zakres edycji szablonu, nazwy
    sekcji czytane przez kod). Model, kontrola nagłówków i przyszły czytelnik wyników nie mają ich widzieć.

    Uwaga: komentarz stojący w osobnych liniach znika razem z tymi liniami, więc nie zostaje po nim pusta
    linia; komentarz w środku linii znika sam, a reszta linii zostaje. Komentarz jest rozpoznawany po słowie
    `dev:` zaraz po `<!--` (białe znaki między nimi są dozwolone). Inne komentarze, np. `<!-- wymagane: ... -->`,
    zostają bez zmian. Końce linii `\\r\\n` poza usuniętymi komentarzami nie są zmieniane.
    """
    # Komentarze zajmujące całe linie znikają razem z końcem linii, żeby nie zostawiać po nich pustych linii.
    dev_lines_pattern = r"^[ \t]*<!--\s*dev:(?:(?!-->).)*-->[ \t]*(?:\r?\n|\Z)"
    text_without_dev_lines = re.sub(dev_lines_pattern, "", markdown_text, flags=re.S | re.M)

    # Komentarze w środku linii znikają same; reszta linii zostaje.
    dev_inline_pattern = r"<!--\s*dev:(?:(?!-->).)*-->"
    text_without_dev_comments = re.sub(dev_inline_pattern, "", text_without_dev_lines, flags=re.S)

    return text_without_dev_comments


# --- Ścieżki ---

def safe_join(
    root_directory: str,
    relative_path: str,
) -> str:
    """Łączy katalog ze ścieżką względną i zwraca pełną ścieżkę leżącą wewnątrz katalogu.

    Po co: zapis i odczyt, których ścieżka powstaje z nazwy pliku obcego robota, nie mogą wyjść
    poza katalog (przez `..` ani przez ścieżkę bezwzględną).

    Uwaga: błąd (`ValueError`) także dla samego katalogu - wynik ma być zawsze elementem w środku.
    """
    # Ustalenie bezwzględnej ścieżki katalogu i bezwzględnej, znormalizowanej ścieżki po dołączeniu części względnej.
    root_absolute = os.path.abspath(root_directory)
    joined_path = os.path.normpath(os.path.join(root_absolute, relative_path))

    # Ustalenie, czy połączona ścieżka leży wewnątrz katalogu (wspólna część ścieżek to katalog, a ścieżka nie jest samym katalogiem).
    paths_to_compare_lst = [root_absolute, joined_path]
    try:
        is_inside_root = os.path.commonpath(paths_to_compare_lst) == root_absolute and joined_path != root_absolute
    except ValueError:
        # Na Windows ścieżki z różnych dysków zgłaszają ValueError, co też znaczy "poza katalogiem".
        is_inside_root = False

    # Ścieżka poza katalogiem (albo równa katalogowi) jest odrzucana.
    if not is_inside_root:
        raise ValueError(f"Ścieżka wychodzi poza katalog {root_absolute}: {relative_path}")

    return joined_path


# --- Wzorce nazw ---

def matches_any_pattern(
    relative_path: str,
    patterns_lst: list[str],
) -> bool:
    """Mówi, czy ścieżka względna (z `/`) pasuje do któregoś ze wzorców `fnmatch`, bez rozróżniania wielkości liter.

    Po co: jedna reguła dopasowania dla wszystkich wzorców z `config.yaml` (`scan.ignore`, `scan.roles`,
    `scan.secret_files`), więc zespół wie, jak je pisać.

    Uwaga: wzorzec bez `/` porównujemy z samą nazwą pliku (ostatnim członem ścieżki), wzorzec z `/`
    z całą ścieżką. W `fnmatch` gwiazdka pasuje także do `/`, więc `docs/*` obejmuje też `docs/a/b.md`.
    """
    # Ścieżka i jej ostatni człon (nazwa pliku lub katalogu) małymi literami.
    path_lower = relative_path.lower()
    name_lower = path_lower.rsplit("/", 1)[-1]

    # Szukamy pierwszego wzorca, który pasuje: wzorzec ze znakiem `/` porównujemy z całą ścieżką, pozostałe z nazwą.
    is_matching = False
    for pattern_text in patterns_lst:
        # Porównywany tekst zależy od tego, czy wzorzec zawiera `/`.
        pattern_lower = pattern_text.lower()
        compared_text = path_lower if "/" in pattern_lower else name_lower

        # Pierwsze dopasowanie kończy szukanie.
        if fnmatch.fnmatchcase(compared_text, pattern_lower):
            is_matching = True
            break

    return is_matching
