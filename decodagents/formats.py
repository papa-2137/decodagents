"""Szablony z `formaty/`: wczytanie, podział na sekcje, kontrola formy, wpisy i scalanie.

Istnieje, bo forma każdego pliku Markdown (sekcje, wymagalność, składnia linii czytanych
przez kod) jest opisana wyłącznie w szablonach (reguła 8 w `AGENTS.md`). Ten moduł jest
jedyną implementacją tej reguły: kod nie zna nazw sekcji, tylko pyta szablon.
Warstwa: rdzeń, używany przez agentów (szablon w prompcie, kontrola odpowiedzi modelu)
i przez kod, który czyta notatki.
"""

import os
import re

import decodagents.model as _model


# Słowa formatu wspólne dla wszystkich szablonów: pusta sekcja i pusta lista.
_EMPTY_SECTION = "Brak."
_EMPTY_LIST = "brak"
# Sposoby scalania kawałków - każdy ma implementację w `_merge_bodies`.
_MERGE_MODES = ["cel", "dopisz", "dopisz-numeruj", "unikalne"]
# Kto pisze sekcję: kod (pliki zbiorcze, szkielety) albo model (to trafia do promptu).
_WRITERS = ["kod", "model"]


# --- Błędy ---

class FormatError(Exception):
    """Błąd w samym szablonie: brak pliku, zła linia atrybutów, zły wzór linii.

    Po co: zły szablon to błąd zespołu, nie modelu - przebieg zatrzymuje się czytelnym
    komunikatem z nazwą szablonu i sekcji, zanim padnie pierwsze wywołanie modelu.
    """


# --- Podział dokumentu ---

def split_sections(
    text: str,
) -> _model.SplitDocument:
    """Dzieli dokument Markdown na część przed pierwszą sekcją `## ` i kolejne sekcje.

    Po co: kontrola formy, wczytanie szablonu i (w kolejnych krokach) wyciąganie wpisów
    pracują na tych samych sekcjach, podzielonych w jeden sposób.

    Uwaga: linie `## ` wewnątrz bloku kodu (```) nie zaczynają sekcji.
    """
    head_lines = []
    sections = []
    body_lines = []
    current = None
    in_code = False
    for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), start=1):
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            if current is not None:
                current.body = "\n".join(body_lines)
                sections.append(current)
            current = _model.DocumentSection(name=line[3:].strip(), body="", line=number)
            body_lines = []
        elif current is None:
            head_lines.append(line)
        else:
            body_lines.append(line)
    if current is not None:
        current.body = "\n".join(body_lines)
        sections.append(current)
    document = _model.SplitDocument(head="\n".join(head_lines), sections=sections)
    return document


def _without_comments(
    text: str,
) -> str:
    """Usuwa komentarze `<!-- -->`, zostawiając ich znaki nowej linii (numery linii się nie zmieniają)."""
    cleaned = re.sub(r"<!--.*?-->", lambda match: "\n" * match.group().count("\n"), text, flags=re.S)
    return cleaned


# --- Wzory linii ---

def _placeholders(
    pattern: str,
) -> list[tuple[str, str]]:
    """Zwraca pola wzoru jako pary (nazwa, rodzaj); rodzaj to "", "liczba" albo "lista"."""
    fields = []
    for text in re.findall(r"<([^<>]+)>", pattern):
        name, _, kind = text.partition(":")
        fields.append((name, kind))
    return fields


def _pattern_regex(
    pattern: str,
    named: bool,
) -> str:
    """Zamienia wzór z polami `<nazwa>` na wyrażenie regularne całej linii."""
    regex = ""
    for part in re.split(r"(<[^<>]+>)", pattern):
        if part.startswith("<") and part.endswith(">"):
            name, _, kind = part[1:-1].partition(":")
            body = r"\d+" if kind == "liczba" else ".+?"
            regex += f"(?P<{name}>{body})" if named else f"(?:{body})"
        else:
            regex += re.escape(part)
    full_regex = "^" + regex + "$"
    return full_regex


def _list_regex(
    item_pattern: str,
) -> str:
    """Zwraca wyrażenie regularne listy elementów według wzoru, oddzielonych przecinkami."""
    item = _pattern_regex(item_pattern, named=False)[1:-1]
    list_regex = f"^{item}(?:, {item})*$"
    return list_regex


def _match_any(
    line: str,
    patterns: list[str],
) -> tuple[str | None, dict]:
    """Zwraca pierwszy wzór pasujący do linii i wartości jego pól albo (None, {})."""
    for pattern in patterns:
        match = re.match(_pattern_regex(pattern, named=True), line)
        if match is not None:
            result = (pattern, match.groupdict())
            return result
    no_match = (None, {})
    return no_match


def _classify_line(
    line: str,
    section: _model.TemplateSection,
) -> tuple[str, str | None, dict]:
    """Rozpoznaje linię sekcji (pusta, pozycja, podrzędna, inna) i zwraca pasujący wzór z polami."""
    text = line.strip()
    pattern, groups = None, {}
    if text == "":
        kind = "pusta"
    elif line[0] not in " \t":
        kind = "pozycja"
        pattern, groups = _match_any(text, section.patterns)
    elif text.startswith("- ") and section.sub_patterns:
        kind = "podrzedna"
        pattern, groups = _match_any(text, section.sub_patterns)
    else:
        kind = "inna"
    result = (kind, pattern, groups)
    return result


# --- Wczytanie szablonu ---

def _requirement_parts(
    requirement: str,
) -> list[tuple[str, list[str]]]:
    """Dzieli wymagalność na pary (słowo, role); pusta lista ról oznacza wszystkie role."""
    parts = []
    for word, roles in re.findall(r"(wymagane|opcjonalne)(?:\s*\(([^)]*)\))?", requirement):
        role_list = [role.strip() for role in roles.split(",") if role.strip()]
        parts.append((word, role_list))
    return parts


def is_required(
    section: _model.TemplateSection,
    role: str,
) -> bool:
    """Mówi, czy sekcja szablonu jest wymagana dla pliku o danej roli (np. `source`).

    Po co: wymagalność może zależeć od roli pliku (np. lista funkcji tylko dla kodu),
    a kod nie zna nazw sekcji - pyta szablon.
    """
    required = False
    for word, roles in _requirement_parts(section.requirement):
        if word == "wymagane" and (not roles or role in roles):
            required = True
    return required


def _check_requirement(
    requirement: str,
    where: str,
) -> None:
    """Sprawdza, czy tekst wymagalności składa się wyłącznie z rozpoznanych części."""
    rest = re.sub(r"(wymagane|opcjonalne)(?:\s*\(([^)]*)\))?", "", requirement)
    if not _requirement_parts(requirement) or rest.strip(" ,"):
        raise FormatError(
            f"{where}: nieznana wymagalność `{requirement}` "
            "(dozwolone: wymagane, opcjonalne, np. `wymagane (source), opcjonalne (config)`)"
        )


def _check_pattern(
    pattern: str,
    list_item_pattern: str,
    where: str,
) -> None:
    """Sprawdza nazwy i rodzaje pól wzoru oraz to, czy da się z niego zbudować wyrażenie."""
    names = []
    for name, kind in _placeholders(pattern):
        if not name.isidentifier():
            raise FormatError(f"{where}: zła nazwa pola <{name}> we wzorze: {pattern}")
        if kind not in ("", "liczba", "lista"):
            raise FormatError(f"{where}: nieznany rodzaj pola <{name}:{kind}> (dozwolone: liczba, lista): {pattern}")
        if kind == "lista" and not list_item_pattern:
            raise FormatError(f"{where}: pole <{name}:lista> wymaga linii `wzór elementu listy:`")
        if name in names:
            raise FormatError(f"{where}: pole <{name}> występuje we wzorze dwa razy: {pattern}")
        names.append(name)
    try:
        re.compile(_pattern_regex(pattern, named=True))
    except re.error as error:
        raise FormatError(f"{where}: nie da się użyć wzoru {pattern} ({error})") from error


def _parse_attributes(
    first_line: str,
    where: str,
) -> tuple[str, str, str, str]:
    """Czyta pierwszą linię komentarza: wymagalność, `linie`, `scalanie` (domyślnie dopisz) i `pisze` (domyślnie model)."""
    parts = [part.strip() for part in first_line.split("|")]
    requirement = parts[0]
    _check_requirement(requirement, where)
    attributes = {"scalanie": "dopisz", "pisze": "model"}
    for part in parts[1:]:
        key, separator, value = part.partition(":")
        if not separator or key.strip() not in ("scalanie", "linie", "pisze"):
            raise FormatError(f"{where}: nieznany atrybut `{part}` (dozwolone: linie, scalanie, pisze)")
        attributes[key.strip()] = value.strip()
    if not attributes.get("linie"):
        raise FormatError(f"{where}: brak atrybutu `linie` w pierwszej linii komentarza")
    if attributes["scalanie"] not in _MERGE_MODES:
        raise FormatError(
            f"{where}: nieznany sposób scalania `{attributes['scalanie']}` (dozwolone: {', '.join(_MERGE_MODES)})"
        )
    if attributes["pisze"] not in _WRITERS:
        raise FormatError(f"{where}: nieznana wartość `pisze: {attributes['pisze']}` (dozwolone: {', '.join(_WRITERS)})")
    result = (requirement, attributes["scalanie"], attributes["linie"], attributes["pisze"])
    return result


def _parse_section(
    section: _model.DocumentSection,
    template_name: str,
) -> _model.TemplateSection:
    """Buduje sekcję szablonu z komentarza pod nagłówkiem sekcji."""
    where = f"szablon {template_name}, sekcja `## {section.name}`"
    match = re.match(r"\s*<!--(.*?)-->", section.body, flags=re.S)
    if match is None:
        raise FormatError(f"{where}: sekcja bez komentarza z atrybutami")
    lines = match.group(1).strip().split("\n")
    requirement, merge, kind, writer = _parse_attributes(lines[0], where)
    result = _model.TemplateSection(
        name=section.name, requirement=requirement, merge=merge, lines=kind, instruction="", writer=writer,
    )
    instruction_lines = []
    for line in lines[1:]:
        values_match = re.match(r"wartości (\w+): (.+)$", line)
        if line.startswith("wzór podrzędny: "):
            result.sub_patterns.append(line[len("wzór podrzędny: "):].strip())
        elif line.startswith("wzór elementu listy: "):
            result.list_item_pattern = line[len("wzór elementu listy: "):].strip()
        elif line.startswith("wzór: "):
            result.patterns.append(line[len("wzór: "):].strip())
        elif values_match is not None:
            result.allowed_values[values_match.group(1)] = [value.strip() for value in values_match.group(2).split(",")]
        else:
            instruction_lines.append(line)
    result.instruction = "\n".join(instruction_lines).strip()
    if result.sub_patterns and not result.patterns:
        raise FormatError(f"{where}: `wzór podrzędny:` bez linii `wzór:`")
    all_patterns = result.patterns + result.sub_patterns + ([result.list_item_pattern] if result.list_item_pattern else [])
    for pattern in all_patterns:
        _check_pattern(pattern, result.list_item_pattern, where)
    field_names = [name for pattern in all_patterns for name, _ in _placeholders(pattern)]
    for name in result.allowed_values:
        if name not in field_names:
            raise FormatError(f"{where}: `wartości {name}` dotyczy pola, którego nie ma w żadnym wzorze")
    return result


def _parse_head(
    head: str,
    template: _model.Template,
) -> None:
    """Czyta nagłówek szablonu: tekst bez komentarzy i polecenia z komentarzy (wartości, opcjonalne, wzór elementu listy, kiedy czytać)."""
    where = f"szablon {template.name}, nagłówek"
    for comment in re.findall(r"<!--(.*?)-->", head, flags=re.S):
        for line in comment.strip().split("\n"):
            values_match = re.match(r"wartości (\w+): (.+)$", line)
            if values_match is not None:
                template.head_values[values_match.group(1)] = [value.strip() for value in values_match.group(2).split(",")]
            elif line.startswith("opcjonalne: "):
                template.head_optional += [name.strip() for name in line[len("opcjonalne: "):].split(",")]
            elif line.startswith("wzór elementu listy: "):
                template.head_list_item_pattern = line[len("wzór elementu listy: "):].strip()
            elif line.startswith("kiedy czytać: "):
                template.when_to_read = line[len("kiedy czytać: "):].strip()
    template.head = re.sub(r"\n{3,}", "\n\n", re.sub(r"<!--.*?-->", "", head, flags=re.S)).strip()
    patterns = [line for line in template.head.split("\n") if _placeholders(line)]
    if template.head_list_item_pattern:
        patterns.append(template.head_list_item_pattern)
    for pattern in patterns:
        _check_pattern(pattern, template.head_list_item_pattern, where)
    field_names = [name for pattern in patterns for name, _ in _placeholders(pattern)]
    for name in list(template.head_values) + template.head_optional:
        if name not in field_names:
            raise FormatError(f"{where}: `{name}` dotyczy pola, którego nie ma w nagłówku")


def load_template(
    formats_dir: str,
    name: str,
) -> _model.Template:
    """Wczytuje szablon `<formats_dir>/<name>.md`: wzór nagłówka i sekcje w kolejności z pliku.

    Po co: jedno miejsce, z którego prompt, kontrola formy, odczyt notatek i kod piszący
    pliki zbiorcze biorą wiedzę o nagłówku, sekcjach, ich wymagalności, zachowaniu przy
    scalaniu i składni linii.

    Uwaga: szablon bez sekcji jest dozwolony, gdy ma nagłówek (np. plik wiedzy, którego
    treść jest dowolna). Klucz `linie` (poza `brak`) jest w szablonie unikalny.
    """
    path = os.path.join(formats_dir, name + ".md")
    try:
        with open(path, "r", encoding="utf-8") as file:
            text = file.read()
    except OSError as error:
        raise FormatError(f"Nie można wczytać szablonu {name}: {path} ({error})") from error
    document = split_sections(text)
    template = _model.Template(name=name, sections=[])
    _parse_head(document.head, template)
    if not document.sections and not template.head:
        raise FormatError(f"Szablon {name} nie ma ani nagłówka, ani sekcji `## `: {path}")
    for section in document.sections:
        if section.name in [known.name for known in template.sections]:
            raise FormatError(f"szablon {name}: sekcja `## {section.name}` występuje dwa razy")
        parsed = _parse_section(section, name)
        if parsed.lines != "brak" and parsed.lines in [known.lines for known in template.sections]:
            raise FormatError(f"szablon {name}: klucz `linie: {parsed.lines}` występuje w dwóch sekcjach")
        template.sections.append(parsed)
    return template


# --- Kontrola formy ---

def _check_section_list(
    document: _model.SplitDocument,
    template: _model.Template,
    role: str,
) -> list[str]:
    """Sprawdza zestaw sekcji: brakujące, spoza szablonu, powtórzone i kolejność."""
    problems = []
    expected = [section.name for section in template.sections]
    found = [section.name for section in document.sections]
    if not found:
        problems.append("Dokument nie ma żadnej sekcji `## `.")
    for name in sorted(set(found), key=found.index):
        if name not in expected:
            problems.append(f"Sekcja spoza szablonu: `## {name}`.")
        elif found.count(name) > 1:
            problems.append(f"Sekcja `## {name}` występuje {found.count(name)} razy.")
    for section in template.sections:
        if section.name not in found:
            hint = "wymagana" if is_required(section, role) else f"opcjonalna - wpisz w niej: {_EMPTY_SECTION}"
            problems.append(f"Brak sekcji `## {section.name}` ({hint}).")
    known = [name for name in sorted(set(found), key=found.index) if name in expected]
    if known != sorted(known, key=expected.index):
        problems.append("Zła kolejność sekcji. Oczekiwana kolejność: " + ", ".join(expected) + ".")
    return problems


def _check_values(
    pattern: str,
    groups: dict,
    section: _model.TemplateSection,
    where: str,
) -> list[str]:
    """Sprawdza wartości pól linii: listę dozwolonych wartości i składnię list."""
    problems = []
    for name, kind in _placeholders(pattern):
        value = groups[name].strip()
        allowed = section.allowed_values.get(name)
        if allowed is not None and value not in allowed:
            problems.append(f"{where}: wartość `{value}` w polu <{name}> spoza listy: {', '.join(allowed)}.")
        if kind == "lista" and value != _EMPTY_LIST and re.match(_list_regex(section.list_item_pattern), value) is None:
            problems.append(
                f"{where}: lista w polu <{name}> nie pasuje do wzoru `{section.list_item_pattern}` "
                f"(elementy oddzielone przecinkami albo {_EMPTY_LIST}): {value}"
            )
    return problems


def _check_lines(
    section: _model.DocumentSection,
    body: str,
    template_section: _model.TemplateSection,
) -> list[str]:
    """Sprawdza linie sekcji czytanej przez kod: pozycje, linie podrzędne i wartości pól."""
    problems = []
    label = f"[{section.name}]"
    items = []
    current = None
    for offset, line in enumerate(body.split("\n"), start=1):
        number = section.line + offset
        text = line.strip()
        where = f"{label} linia {number}"
        kind, pattern, groups = _classify_line(line, template_section)
        if kind == "pozycja":
            current = None
            if pattern is None:
                expected = " albo ".join(f"`{known}`" for known in template_section.patterns)
                problems.append(f"{where} nie pasuje do wzoru {expected}: {text}")
            else:
                problems += _check_values(pattern, groups, template_section, where)
                current = (number, [])
                items.append(current)
        elif kind == "podrzedna":
            if pattern is None:
                expected = ", ".join(f"`{known}`" for known in template_section.sub_patterns)
                problems.append(f"{where} nie pasuje do żadnego wzoru podrzędnego ({expected}): {text}")
            else:
                problems += _check_values(pattern, groups, template_section, where)
                if current is not None:
                    current[1].append(pattern)
    for number, matched in items:
        for pattern in template_section.sub_patterns:
            count = matched.count(pattern)
            if count == 0:
                problems.append(f"{label} pozycja z linii {number}: brak linii `{pattern}`.")
            elif count > 1:
                problems.append(f"{label} pozycja z linii {number}: linia `{pattern}` występuje {count} razy.")
    return problems


def _check_section_body(
    section: _model.DocumentSection,
    template_section: _model.TemplateSection,
    role: str,
) -> list[str]:
    """Sprawdza treść jednej sekcji: pustą, z samym `Brak.` i linie według wzorów."""
    problems = []
    label = f"[{section.name}]"
    body = _without_comments(section.body)
    content = body.strip()
    required = is_required(template_section, role)
    if content == "":
        problems.append(f"{label} Wymagana sekcja jest pusta." if required else f"{label} Pusta sekcja - wpisz w niej: {_EMPTY_SECTION}")
    elif content == _EMPTY_SECTION:
        if required:
            problems.append(f"{label} Wymagana sekcja nie może zawierać tylko: {_EMPTY_SECTION}")
    elif template_section.patterns:
        problems += _check_lines(section, body, template_section)
    return problems


def check_form(
    text: str,
    template: _model.Template,
    role: str,
) -> list[str]:
    """Sprawdza formę dokumentu według szablonu i zwraca listę problemów (pusta = forma dobra).

    Sprawdza: brakujące, nadmiarowe i powtórzone sekcje, kolejność, puste sekcje
    (wymagalność zależna od roli pliku) oraz linie według wzorów w sekcjach czytanych przez kod.

    Po co: model pisze Markdown, a kod potrzebuje stałej formy (agregaty, indeks); problemy
    w czytelnej postaci wracają do modelu przy ponowieniu.

    Uwaga: część przed pierwszą sekcją nie jest sprawdzana - nagłówek pisze kod.
    Komentarze `<!-- -->` w dokumencie są pomijane.
    """
    document = split_sections(text)
    problems = _check_section_list(document, template, role)
    by_name = {section.name: section for section in template.sections}
    for section in document.sections:
        template_section = by_name.get(section.name)
        if template_section is not None:
            problems += _check_section_body(section, template_section, role)
    return problems


# --- Uzupełnienie formy ---

def fill_empty_sections(
    text: str,
    template: _model.Template,
    role: str,
) -> str:
    """Wpisuje `Brak.` w sekcje opcjonalne (dla roli), które model zostawił puste; reszta tekstu bez zmian.

    Po co: pusta sekcja opcjonalna to najczęstszy problem formy, a poprawka jest czysto
    mechaniczna - kod robi ją sam, zamiast płacić za kolejne wywołanie modelu.

    Uwaga: sekcja z samym komentarzem `<!-- -->` też jest pusta. Pustej sekcji wymaganej
    nie uzupełnia - zostaje problemem formy dla modelu.
    """
    optional = {section.name for section in template.sections if not is_required(section, role)}
    lines = text.split("\n")
    result = []
    current = None
    body = []

    def flush() -> None:
        """Dopisuje treść bieżącej sekcji, z `Brak.`, gdy jest pusta i opcjonalna."""
        content = _without_comments("\n".join(body)).strip()
        if current in optional and content == "":
            while body and body[-1].strip() == "":
                body.pop()
            body.append(_EMPTY_SECTION)
            body.append("")
        result.extend(body)

    for line in lines:
        if line.startswith("## "):
            flush()
            result.append(line)
            current = line[3:].strip()
            body = []
        elif current is None:
            result.append(line)
        else:
            body.append(line)
    flush()
    filled = "\n".join(result)
    return filled


# --- Wpisy ---

def _split_list(
    value: str,
    item_pattern: str,
) -> list[dict[str, str]]:
    """Dzieli wartość pola-listy na elementy według wzoru elementu (przecinek w nazwie nie przeszkadza)."""
    items = []
    if value == _EMPTY_LIST:
        return items
    item_regex = _pattern_regex(item_pattern, named=True)
    buffer = ""
    for piece in value.split(", "):
        buffer = piece if buffer == "" else buffer + ", " + piece
        match = re.match(item_regex, buffer)
        if match is not None:
            items.append({name: text.strip() for name, text in match.groupdict().items()})
            buffer = ""
    return items


def _add_fields(
    entry: _model.NoteEntry,
    pattern: str,
    groups: dict,
    section: _model.TemplateSection,
) -> None:
    """Dopisuje do wpisu pola z dopasowanej linii; pola-listy dzieli na elementy."""
    for name, kind in _placeholders(pattern):
        value = groups[name].strip()
        entry.fields[name] = value
        if kind == "lista":
            entry.lists[name] = _split_list(value, section.list_item_pattern)


def extract_entries(
    text: str,
    template: _model.Template,
) -> list[_model.NoteEntry]:
    """Wyciąga z dokumentu wpisy z linii pasujących do wzorów szablonu, w kolejności z dokumentu.

    Każda pozycja (linia bez wcięcia pasująca do `wzór:`) to jeden wpis; pola z jej linii
    podrzędnych trafiają do tego samego wpisu. Rodzaj wpisu to atrybut `linie` sekcji.

    Po co: agregaty (`dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md`) i indeks
    liczy kod z notatek, bez modelu i bez znajomości nazw sekcji.

    Uwaga: linie niepasujące do wzorów są pomijane - zgłasza je `check_form`.
    """
    entries = []
    by_name = {section.name: section for section in template.sections}
    for section in split_sections(text).sections:
        template_section = by_name.get(section.name)
        if template_section is None or not template_section.patterns:
            continue
        current = None
        for offset, line in enumerate(_without_comments(section.body).split("\n"), start=1):
            kind, pattern, groups = _classify_line(line, template_section)
            if kind == "pozycja":
                current = None
                if pattern is not None:
                    current = _model.NoteEntry(kind=template_section.lines, section=section.name, note_line=section.line + offset)
                    entries.append(current)
            if pattern is not None and current is not None:
                _add_fields(current, pattern, groups, template_section)
    return entries


# --- Nagłówek ---

def read_head(
    text: str,
    template: _model.Template,
) -> tuple[_model.NoteEntry, list[str]]:
    """Czyta nagłówek dokumentu według wzoru nagłówka szablonu; zwraca pola jako wpis i listę problemów.

    Linie nagłówka dokumentu są dopasowywane do linii szablonu z polami `<x>`; pola-listy są
    dzielone na elementy. Problemy: brak linii nagłówka (poza polami `opcjonalne`) i wartość
    spoza `wartości`.

    Po co: nagłówki plików wiedzy (i innych plików pisanych przez ludzi) czyta kod bez
    znajomości nazw linii - zna je tylko szablon.

    Uwaga: linie dokumentu niepasujące do żadnego wzoru są pomijane; wpis ma rodzaj `naglowek`.
    """
    patterns = [line for line in template.head.split("\n") if _placeholders(line)]
    head = _without_comments(split_sections(text).head)
    entry = _model.NoteEntry(kind="naglowek", section="", note_line=0)
    found = []
    for line in head.split("\n"):
        pattern, groups = _match_any(line.strip(), patterns)
        if pattern is not None and pattern not in found:
            found.append(pattern)
            for name, kind in _placeholders(pattern):
                entry.fields[name] = groups[name].strip()
                if kind == "lista":
                    entry.lists[name] = _split_list(groups[name].strip(), template.head_list_item_pattern)
    problems = []
    for pattern in patterns:
        names = [name for name, _ in _placeholders(pattern)]
        if pattern not in found and not set(names) <= set(template.head_optional):
            problems.append(f"Brak linii nagłówka `{pattern}`.")
    for name, allowed in template.head_values.items():
        value = entry.fields.get(name)
        if value is not None and value not in allowed:
            problems.append(f"Nagłówek: wartość `{value}` w polu <{name}> spoza listy: {', '.join(allowed)}.")
    result = (entry, problems)
    return result


# --- Scalanie ---

def _blocks(
    body: str,
) -> list[str]:
    """Dzieli treść sekcji na pozycje: linia bez wcięcia razem z wciętymi liniami pod nią."""
    blocks = []
    for line in body.split("\n"):
        if line.strip() == "":
            continue
        if line[0] in " \t" and blocks:
            blocks[-1] += "\n" + line
        else:
            blocks.append(line)
    return blocks


def _fill_pattern(
    pattern: str,
    groups: dict,
) -> str:
    """Składa linię ze wzoru, wstawiając wartości pól."""
    line = re.sub(r"<([^<>]+)>", lambda match: groups[match.group(1).partition(":")[0]], pattern)
    return line


def _renumber(
    block: str,
    section: _model.TemplateSection,
    number: int,
) -> tuple[str, bool]:
    """Wpisuje numer w pierwsze pole liczbowe wzoru pozycji; zwraca pozycję i to, czy pasowała do wzoru."""
    first_line, separator, rest = block.partition("\n")
    pattern, groups = _match_any(first_line, section.patterns)
    numeric = [] if pattern is None else [name for name, kind in _placeholders(pattern) if kind == "liczba"]
    if not numeric:
        unchanged = (block, False)
        return unchanged
    groups[numeric[0]] = str(number)
    renumbered = (_fill_pattern(pattern, groups) + separator + rest, True)
    return renumbered


def _merge_bodies(
    bodies: list[str],
    section: _model.TemplateSection,
) -> str:
    """Scala treści jednej sekcji z kolejnych kawałków według atrybutu `scalanie`."""
    if not bodies:
        return _EMPTY_SECTION
    if section.merge == "cel":
        merged = "\n\n".join(bodies)
    elif section.merge == "dopisz":
        merged = "\n".join(bodies)
    elif section.merge == "dopisz-numeruj":
        blocks = []
        number = 1
        for block in [block for body in bodies for block in _blocks(body)]:
            block, numbered = _renumber(block, section, number)
            number += 1 if numbered else 0
            blocks.append(block)
        merged = "\n".join(blocks)
    else:
        blocks = []
        for block in [block for body in bodies for block in _blocks(body)]:
            if block.strip() not in [known.strip() for known in blocks]:
                blocks.append(block)
        merged = "\n".join(blocks)
    return merged


def merge_notes(
    notes: list[str],
    template: _model.Template,
) -> str:
    """Scala dokumenty kawałków tego samego pliku w jeden dokument, sekcja po sekcji.

    Część przed sekcjami bierze z pierwszego kawałka. Sekcje układa w kolejności szablonu,
    pomija treści identyczne z wcześniejszym kawałkiem i scala według atrybutu `scalanie`:
    `cel` - treści jako kolejne akapity,
    `dopisz` - treści jedna pod drugą, `dopisz-numeruj` - pozycje z ciągłą numeracją
    (pierwsze pole liczbowe wzoru), `unikalne` - pozycje bez powtórzeń. Sekcja, która
    we wszystkich kawałkach jest pusta albo ma `Brak.`, dostaje `Brak.`.

    Po co: długi plik analizuje kilku analityków po kawałku, a notatka ma być jedna -
    scala ją kod, bez dodatkowego wywołania modelu.

    Uwaga: komentarze `<!-- -->` z kawałków są usuwane; sekcje spoza szablonu giną.
    """
    documents = [split_sections(note) for note in notes]
    parts = [documents[0].head.strip("\n")] if documents and documents[0].head.strip() else []
    for template_section in template.sections:
        bodies = []
        for document in documents:
            for section in document.sections:
                body = _without_comments(section.body).strip()
                if section.name == template_section.name and body not in ("", _EMPTY_SECTION, *bodies):
                    bodies.append(body)
        parts.append(f"## {template_section.name}\n{_merge_bodies(bodies, template_section)}")
    merged_text = "\n\n".join(parts) + "\n"
    return merged_text


# --- Pliki pisane przez kod ---

def section_by_lines(
    template: _model.Template,
    key: str,
) -> _model.TemplateSection:
    """Zwraca sekcję szablonu o kluczu treści `linie: <key>`.

    Po co: kod piszący plik zbiorczy znajduje sekcję po kluczu, nie po nazwie (reguła 8).

    Uwaga: brak sekcji o takim kluczu to `FormatError` - kod i szablon się rozjechały.
    """
    for section in template.sections:
        if section.lines == key:
            return section
    raise FormatError(f"szablon {template.name}: brak sekcji z `linie: {key}`")


def _fill_value(
    value: object,
    kind: str,
    item_pattern: str,
) -> str:
    """Zamienia wartość pola na tekst: liczba na cyfry, lista na elementy według wzoru oddzielone przecinkami albo `brak`."""
    if kind != "lista":
        text = str(value)
        return text
    items = []
    for item in value:
        groups = item if isinstance(item, dict) else {name: str(item) for name, _ in _placeholders(item_pattern)}
        items.append(_fill_pattern(item_pattern, {name: str(text) for name, text in groups.items()}))
    text = ", ".join(items) if items else _EMPTY_LIST
    return text


def fill_line(
    section: _model.TemplateSection,
    fields: dict[str, object],
    pattern_index: int = 0,
) -> str:
    """Składa linię pozycji sekcji ze wzoru szablonu i wartości pól.

    Po co: pliki zbiorcze pisze kod, a składnię linii zna tylko szablon - kod podaje
    same wartości pól (nazwy pól są w szablonie).

    Uwaga: pole `<x:lista>` przyjmuje listę napisów (dla wzoru elementu z jednym polem)
    albo słowników pól elementu; pusta lista daje `brak`. Brak wartości pola to `KeyError`.
    """
    pattern = section.patterns[pattern_index]
    values = {name: _fill_value(fields[name], kind, section.list_item_pattern) for name, kind in _placeholders(pattern)}
    line = _fill_pattern(pattern, values)
    return line


def render_head(
    template: _model.Template,
    head_fields: dict[str, object],
) -> str:
    """Zwraca nagłówek dokumentu według wzoru nagłówka szablonu, z wypełnionymi polami (bez końcowej nowej linii).

    Po co: w plikach mieszanych (np. plan, notatka) nagłówek pisze kod, a sekcje model -
    kod dokleja nagłówek do odpowiedzi modelu.

    Uwaga: linie bez pól są kopiowane bez zmian; brak wartości pola to `KeyError`.
    """
    head_lines = []
    for line in template.head.split("\n"):
        names = _placeholders(line)
        head_lines.append(_fill_pattern(line, {name: str(head_fields[name]) for name, _ in names}) if names else line)
    head = "\n".join(head_lines)
    return head


def section_text(
    text: str,
    template: _model.Template,
    key: str,
) -> str:
    """Zwraca treść sekcji dokumentu o kluczu `linie: <key>` z szablonu: bez komentarzy, bez pustych brzegów.

    Po co: kod czyta sekcję z wolnym tekstem (np. podsumowanie plannera) bez znajomości jej nazwy.

    Uwaga: brak sekcji w dokumencie daje pusty tekst; sekcja z samym `Brak.` - też pusty tekst.
    """
    name = section_by_lines(template, key).name
    body = ""
    for section in split_sections(text).sections:
        if section.name == name:
            body = _without_comments(section.body).strip()
            break
    if body == _EMPTY_SECTION:
        body = ""
    return body


def render_document(
    template: _model.Template,
    head_fields: dict[str, object],
    bodies: dict[str, list[str]],
) -> str:
    """Składa dokument według szablonu: nagłówek z polami i wszystkie sekcje w kolejności z szablonu.

    Po co: jedna droga dla każdego pliku, który pisze kod (mapa, index, agregaty) - wynik
    ma te same sekcje i tę samą formę, którą sprawdza `check_form`.

    Uwaga: `bodies` to klucz `linie` sekcji → linie treści; sekcja bez treści dostaje
    `Brak.`. Linie nagłówka bez pól są kopiowane bez zmian.
    """
    parts = [render_head(template, head_fields)]
    for section in template.sections:
        body = bodies.get(section.lines) or [_EMPTY_SECTION]
        parts.append(f"## {section.name}\n" + "\n".join(body))
    text = "\n\n".join(parts) + "\n"
    return text


# --- Szablon do promptu ---

def template_for_prompt(
    template: _model.Template,
) -> str:
    """Zwraca szablon do wklejenia w prompt: sekcje modelu z wymagalnością, instrukcją, wzorami i wartościami.

    Po co: model dostaje dokładnie tę formę, którą potem sprawdza `check_form`, bez
    atrybutów technicznych (`scalanie`, `linie`, `pisze`), bez nagłówka i bez sekcji
    pisanych przez kod.
    """
    blocks = []
    for section in [known for known in template.sections if known.writer == "model"]:
        lines = [section.requirement]
        if section.instruction:
            lines.append(section.instruction)
        lines += [f"wzór: {pattern}" for pattern in section.patterns]
        lines += [f"wzór podrzędny: {pattern}" for pattern in section.sub_patterns]
        if section.list_item_pattern:
            lines.append(f"wzór elementu listy: {section.list_item_pattern}")
        lines += [f"wartości {name}: {', '.join(values)}" for name, values in section.allowed_values.items()]
        comment = "\n".join(lines)
        blocks.append(f"## {section.name}\n<!-- {comment}\n-->")
    prompt_text = "\n\n".join(blocks) + "\n"
    return prompt_text
