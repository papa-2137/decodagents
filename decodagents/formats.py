"""Szablony z `formaty/`: sekcje i ich wymagalność, kontrola nagłówków, wycinanie i uzupełnianie sekcji.

Istnieje, żeby forma plików Markdown była opisana w jednym miejscu - w szablonach - a kod nie znał nazw
sekcji. Szablon to zwykły Markdown: nagłówki `## ` sekcji i pod każdym komentarz z wymagalnością oraz
instrukcją dla modelu. Model pisze treść, a kod tylko sprawdza, czy są wymagane nagłówki we właściwej
kolejności, wycina sekcje po nagłówku i wpisuje `Brak.` w puste sekcje opcjonalne; treści sekcji nie czyta.
Szablony niosą też komentarze dla deweloperów (`<!-- dev: ... -->`: zakres edycji szablonu, sekcje o stałych
nazwach); `Template` pomija je tak, jakby ich nie było.
Warstwa: rdzeń; używany przez agentów i kod składający prompty.
"""

import os
import re

import decodagents.tools as _tools


# --- Błąd ---

class FormatError(Exception):
    """Błąd w samym szablonie (brak pliku, sekcja bez komentarza, nieznana wymagalność), z komunikatem dla zespołu.

    Po co: zły szablon to błąd zespołu, a nie modelu - przebieg zatrzymuje się czytelnym komunikatem
    z nazwą szablonu i sekcji, zanim padnie pierwsze wywołanie modelu.
    """


# --- Template ---

class Template:
    """Szablon pliku Markdown z `formaty/`: lista sekcji `## ` z wymagalnością oraz operacje na sekcjach dokumentu.

    Po co: jedno miejsce, z którego prompt, kontrola odpowiedzi modelu i kod czytający notatki biorą wiedzę
    o sekcjach pliku, ich kolejności i wymagalności. Kod nie wpisuje nazw sekcji w logikę, tylko pyta szablon.

    Komentarz pod nagłówkiem sekcji ma jedną z trzech postaci: `<!-- wymagane: instrukcja -->`,
    `<!-- opcjonalne: instrukcja -->` albo `<!-- wymagane dla: kod, konfiguracja -->` (sekcja wymagana tylko
    dla plików o wymienionych rolach; instrukcja może stać w kolejnych liniach komentarza).

    Komentarze dla deweloperów `<!-- dev: ... -->` (także wielolinijkowe) są pomijane we wszystkich operacjach:
    nie wchodzą do `for_prompt`, nie są liczone jako treść sekcji ani jako komentarz z wymagalnością,
    a przy sprawdzaniu nagłówków i wycinaniu sekcji nie istnieją. Komentarze `wymagane`/`opcjonalne` działają jak dotąd.

    Uwaga: to klasa usługowa z kilkoma metodami publicznymi, więc nie ma `run()`. Konstruktor niczego nie
    czyta z dysku - plik szablonu czyta `load()`, którą trzeba wywołać przed pozostałymi metodami.
    Treść tekstu przed pierwszą sekcją szablonu (opis szablonu, wzór nagłówka pisanego przez kod) jest dla
    ludzi i kodu; do promptu trafiają same sekcje.
    """

    def __init__(
        self,
        template_path: str,
    ) -> None:
        self.template_path = os.path.abspath(template_path)

        # Nazwa szablonu: nazwa pliku bez rozszerzenia (do komunikatów błędów)
        template_file_name = os.path.basename(self.template_path)
        self.template_name = os.path.splitext(template_file_name)[0]

        # Sekcje szablonu w kolejności z pliku: nazwa sekcji -> słownik z kluczami `requirement` (`wymagane` albo
        # `opcjonalne`) i `roles_lst` (role, dla których sekcja jest wymagana; pusta lista oznacza wszystkie role)
        self.sections_dic = {}

        # Tekst sekcji szablonu od pierwszego nagłówka `## ` do końca pliku, w postaci wklejanej do promptu
        self.prompt_text = None

        # Tekst przed pierwszą sekcją (tytuł i linie nagłówka, które pisze kod) oraz cały szablon, oba bez komentarzy
        self.head_text = None
        self.document_text = None

    # --- Wczytanie szablonu ---

    def load(
        self,
    ) -> None:
        """Wczytuje plik szablonu i zapamiętuje jego sekcje; zły szablon kończy się `FormatError` z nazwą szablonu i sekcji.

        Sprawdza, czy plik istnieje i da się go odczytać, czy ma co najmniej jedną sekcję `## ` i czy pod
        każdym nagłówkiem stoi komentarz z wymagalnością: `wymagane`, `opcjonalne` albo `wymagane dla: <rola>[, <rola>]`.

        Po co: szablon jest wczytywany raz, a błąd w nim wychodzi na starcie, a nie w połowie przebiegu.

        Komentarze `<!-- dev: ... -->` są usuwane z tekstu przed analizą, więc nie przeszkadzają w odczycie
        wymagalności (komentarz z wymagalnością nie musi stać pierwszy) i nie trafiają do `prompt_text`.

        Wypełnia: `sections_dic`, `prompt_text`, `head_text`, `document_text`. Czyta: `template_path`.
        """
        # Odczyt pliku szablonu i podział na linie
        template_text = self._read_template_file()
        template_lines_lst = self._split_lines(template_text)

        # Sekcje `## ` szablonu; szablon bez żadnej sekcji nie opisuje formy niczego
        sections_lst = _tools.find_sections(template_lines_lst)
        if not sections_lst:
            raise FormatError(f"szablon {self.template_name}: brak sekcji `## ` w pliku {self.template_path}")

        # Wymagalność każdej sekcji z komentarza pod jej nagłówkiem
        for section_name, heading_index, end_index in sections_lst:
            section_body = "\n".join(template_lines_lst[heading_index + 1:end_index])
            self.sections_dic[section_name] = self._parse_requirement(section_name, section_body)

        # Tekst do promptu: od pierwszego nagłówka sekcji do końca pliku
        first_heading_index = sections_lst[0][1]
        prompt_body = "\n".join(template_lines_lst[first_heading_index:])
        self.prompt_text = prompt_body.strip("\n") + "\n"

        # Nagłówek pisany przez kod (tekst przed pierwszą sekcją bez komentarzy) i cały szablon bez komentarzy `dev`
        head_text = re.sub(r"<!--.*?-->", "", "\n".join(template_lines_lst[:first_heading_index]), flags=re.S)
        self.head_text = re.sub(r"\n{3,}", "\n\n", head_text).strip()
        self.document_text = "\n".join(template_lines_lst)

    def read_sources(
        self,
    ) -> list[str]:
        """Zwraca nazwy sekcji notatek wskazane w linii `źródła z notatek: <sekcja>, <sekcja>` szablonu, w kolejności z linii.

        Po co: szablon przebiegu sam mówi, z których sekcji notatek plików ma pisać model, więc dodanie
        sekcji przebiegu i jej źródeł nie wymaga zmiany kodu.

        Uwaga: linia stoi przed pierwszą sekcją (poza promptem). Brak linii albo pusta lista kończy się `FormatError`;
        czy nazwy są sekcjami notatki, sprawdza `cut_section` szablonu notatki przy użyciu.
        Czyta: `template_path`.
        """
        # Linia ze źródłami: tekst po dwukropku, rozdzielony przecinkami
        template_text = self._read_template_file()
        sources_match = re.search(r"^źródła z notatek:[ \t]*(.*)$", template_text, flags=re.M)
        sources_text = sources_match.group(1) if sources_match else ""
        sources_lst = [source_name.strip() for source_name in sources_text.split(",") if source_name.strip()]

        # Szablon bez tej linii albo z pustą listą nie wskazuje, z czego pisać
        if not sources_lst:
            raise FormatError(f"szablon {self.template_name}: brak linii `źródła z notatek: <sekcja>, <sekcja>` albo jest pusta")

        return sources_lst

    def _read_template_file(
        self,
    ) -> str:
        """Odczytuje plik szablonu jako tekst UTF-8; brak pliku albo błąd odczytu kończy się `FormatError`.

        Czyta: `template_path`.
        """
        # Odczyt pliku; błąd systemu plików zamieniamy na błąd szablonu z jego ścieżką
        try:
            with open(self.template_path, encoding="utf-8") as template_file:
                template_text = template_file.read()
        except OSError as os_error:
            raise FormatError(f"Nie można wczytać szablonu {self.template_name}: {self.template_path} ({os_error})") from os_error

        return template_text

    def _parse_requirement(
        self,
        section_name: str,
        section_body: str,
    ) -> dict:
        """Czyta wymagalność sekcji z pierwszego komentarza `<!-- -->` w jej treści i zwraca ją jako słownik.

        Słownik ma klucze `requirement` (`wymagane` albo `opcjonalne`) i `roles_lst` (role z `wymagane dla:`,
        a dla zwykłego `wymagane` i `opcjonalne` pusta lista). Brak komentarza, nieznana wymagalność i
        `wymagane dla:` bez żadnej roli kończą się `FormatError`.
        Czyta: `template_name`.
        """
        # Pierwszy komentarz w treści sekcji (brak komentarza daje pusty tekst) i jego początek: `wymagane`, `opcjonalne` albo `wymagane dla:` z rolami
        comment_match = re.search(r"<!--(.*?)-->", section_body, flags=re.S)
        comment_text = comment_match.group(1).strip() if comment_match else ""
        requirement_match = re.match(r"(wymagane|opcjonalne)\b(?:\s+dla:[ \t]*([^\n]*))?", comment_text)

        # Brak komentarza albo komentarz, który nie zaczyna się żadną ze znanych wymagalności
        if requirement_match is None:
            raise FormatError(
                f"szablon {self.template_name}, sekcja `## {section_name}`: pod nagłówkiem brak komentarza z wymagalnością albo jest nieznana "
                f"(dozwolone: `<!-- wymagane -->`, `<!-- opcjonalne -->`, `<!-- wymagane dla: <rola> -->`)"
            )

        # Wymagalność i lista ról (pusta, gdy po wymagalności nie ma `dla:`)
        requirement = requirement_match.group(1)
        roles_text = requirement_match.group(2) or ""
        roles_lst = [role_name.strip() for role_name in roles_text.split(",") if role_name.strip()]

        # Lista ról po `dla:` nie może być pusta
        if requirement_match.group(2) is not None and not roles_lst:
            raise FormatError(f"szablon {self.template_name}, sekcja `## {section_name}`: po `dla:` brak roli")

        section_requirement_dic = {"requirement": requirement, "roles_lst": roles_lst}
        return section_requirement_dic

    # --- Sekcje wymagane ---

    def required_sections(
        self,
        role: str,
    ) -> list[str]:
        """Zwraca nazwy sekcji wymaganych dla pliku o roli `role` (np. `kod`), w kolejności szablonu.

        Po co: wymagalność sekcji może zależeć od roli pliku (np. lista funkcji tylko dla kodu), a kod nie
        zna nazw sekcji - pyta szablon.

        Czyta: `sections_dic`.
        """
        # Nazwy sekcji wymaganych dla tej roli, w kolejności z szablonu
        required_names_lst = [section_name for section_name in self.sections_dic if self._is_required(section_name, role)]

        return required_names_lst

    # --- Kontrola nagłówków ---

    def check_headings(
        self,
        text: str,
        role: str,
    ) -> list[str]:
        """Sprawdza nagłówki dokumentu `text` według szablonu i zwraca listę problemów; pusta lista oznacza dobrą formę.

        Zgłasza: dokument bez żadnej sekcji `## `, brak sekcji wymaganej dla roli `role` i wymaganą sekcję
        bez treści (komentarze `<!-- -->` się nie liczą). Nie sprawdza kolejności sekcji, sekcji spoza szablonu
        ani powtórzeń - czytelnik i tak dostaje to, co napisał model, a pilnowanie tego kosztowałoby więcej
        kodu niż daje. Sekcja opcjonalna może być pominięta albo pusta (obie sytuacje uzupełnia `fill_empty_sections`).

        Po co: model pisze Markdown, a kod potrzebuje stałych nagłówków; problemy w czytelnej postaci
        wracają do modelu przy ponowieniu.

        Uwaga: tekst przed pierwszą sekcją nie jest sprawdzany - nagłówek dokumentu pisze kod. Komentarze
        `<!-- dev: ... -->` w dokumencie są pomijane (nie liczą się jako treść sekcji).
        """
        # Nazwy sekcji dokumentu w kolejności występowania
        document_lines_lst = self._split_lines(text)
        sections_lst = _tools.find_sections(document_lines_lst)
        found_names_lst = [section_name for section_name, heading_index, end_index in sections_lst]

        # Dokument bez żadnej sekcji
        problems_lst = []
        if not found_names_lst:
            problems_lst.append("Dokument nie ma żadnej sekcji `## `.")

        # Każda sekcja wymagana dla roli musi być w dokumencie i mieć treść
        for section_name in self.required_sections(role):
            # Brak sekcji albo sekcja bez treści (`cut_section` zwraca pusty tekst także dla sekcji, której brak)
            if section_name not in found_names_lst:
                problems_lst.append(f"Brak wymaganej sekcji `## {section_name}`.")
            elif self.cut_section(text, section_name) == "":
                problems_lst.append(f"Wymagana sekcja `## {section_name}` jest pusta.")

        return problems_lst

    # --- Wycinanie i uzupełnianie sekcji ---

    def cut_section(
        self,
        text: str,
        section_name: str,
    ) -> str:
        """Zwraca treść sekcji `section_name` z dokumentu `text`: bez nagłówka, bez komentarzy `<!-- -->` i bez pustych linii na brzegach.

        Po co: kod podaje agentowi wybrane sekcje notatek (np. `Cel` i `Czynności`) bez znajomości reszty
        dokumentu i bez parsowania treści.

        Uwaga: brak sekcji w dokumencie daje pusty tekst (model mógł ją pominąć). Nazwa sekcji, której nie
        ma w szablonie, kończy się `FormatError` - kod i szablon się rozjechały. Sekcja `Brak.` zwraca
        tekst `Brak.`. Przy powtórzonej sekcji liczy się pierwsze wystąpienie.
        Czyta: `sections_dic`, `template_name`.
        """
        # Pytanie o sekcję, której szablon nie ma, to błąd kodu albo szablonu
        if section_name not in self.sections_dic:
            raise FormatError(f"szablon {self.template_name}: nie ma sekcji `## {section_name}`")

        # Sekcje dokumentu
        document_lines_lst = self._split_lines(text)
        sections_lst = _tools.find_sections(document_lines_lst)

        # Treść pierwszej sekcji o tej nazwie; gdy dokument jej nie ma, wynikiem jest pusty tekst
        section_body = ""
        for found_name, heading_index, end_index in sections_lst:
            # Pierwsze wystąpienie szukanej sekcji kończy przeszukiwanie
            if found_name == section_name:
                section_body = self._read_section_body(document_lines_lst, heading_index, end_index)
                break

        return section_body

    def fill_empty_sections(
        self,
        text: str,
        role: str,
    ) -> str:
        """Wpisuje `Brak.` w sekcje dokumentu, które są puste albo których w ogóle brakuje, a nie są wymagane dla roli `role`; reszta tekstu zostaje bez zmian.

        Po co: pusta albo pominięta sekcja opcjonalna to najczęstsza usterka formy, a poprawka jest czysto
        mechaniczna - kod robi ją sam zamiast płacić za kolejne wywołanie modelu. Dzięki temu czytelnik
        notatki widzi każdą sekcję szablonu, a „Brak.” znaczy, że autor sprawdził i nic nie znalazł.

        Uwaga: sekcja z samym komentarzem `<!-- -->` też jest pusta i dostaje `Brak.` w miejsce komentarza.
        Pustej sekcji wymaganej nie uzupełnia - zostaje problemem formy zgłaszanym przez `check_headings`,
        tak samo jak brak sekcji wymaganej. Sekcji spoza szablonu nie rusza. Brakującą sekcję dopisuje
        w kolejności szablonu: przed pierwszą późniejszą sekcją szablonu obecną w dokumencie, a gdy takiej
        nie ma, na końcu. Dokumentu bez żadnej sekcji `## ` nie zmienia (to problem formy, a nie brak sekcji).
        Końce linii `\\r\\n` zamienia na `\\n`.
        """
        # Sekcje dokumentu
        document_lines_lst = self._split_lines(text)
        sections_lst = _tools.find_sections(document_lines_lst)

        # Sekcje od ostatniej do pierwszej, żeby zmiana jednej nie przesuwała numerów linii pozostałych
        for section_name, heading_index, end_index in reversed(sections_lst):
            # Sekcja znana szablonowi, niewymagana dla roli i bez treści
            section_body = self._read_section_body(document_lines_lst, heading_index, end_index)
            section_is_fillable = (
                section_name in self.sections_dic
                and not self._is_required(section_name, role)
                and section_body == ""
            )

            # Treść sekcji (razem z komentarzem) zastąpiona słowem `Brak.` i pustą linią przed następnym nagłówkiem
            if section_is_fillable:
                filled_body_lines_lst = ["Brak.", ""]
                document_lines_lst[heading_index + 1:end_index] = filled_body_lines_lst

        # Sekcje opcjonalne, których w dokumencie w ogóle nie ma, dopisane w kolejności szablonu
        self._add_missing_sections(document_lines_lst, role)

        filled_text = "\n".join(document_lines_lst)
        return filled_text

    def _add_missing_sections(
        self,
        document_lines_lst: list[str],
        role: str,
    ) -> None:
        """Dopisuje do linii dokumentu sekcje szablonu, których w nim nie ma i które nie są wymagane dla roli `role`, każdą z treścią `Brak.`.

        Zmienia listę `document_lines_lst` w miejscu. Czyta: `sections_dic`.
        """
        # Nazwy sekcji szablonu w kolejności z pliku
        template_names_lst = list(self.sections_dic)

        # Od ostatniej do pierwszej sekcji szablonu, żeby dopisana sekcja była już widoczna, gdy szukamy miejsca dla wcześniejszej
        for template_position in range(len(template_names_lst) - 1, -1, -1):
            # Sekcje dokumentu w jego aktualnym kształcie i nazwy sekcji szablonu, które w kolejności leżą dalej
            section_name = template_names_lst[template_position]
            sections_lst = _tools.find_sections(document_lines_lst)
            found_names_lst = [found_name for found_name, heading_index, end_index in sections_lst]
            later_names_lst = template_names_lst[template_position + 1:]

            # Brakuje sekcji opcjonalnej w dokumencie, który ma jakiekolwiek sekcje
            section_is_missing = (
                bool(found_names_lst)
                and section_name not in found_names_lst
                and not self._is_required(section_name, role)
            )

            # Miejsce wstawienia: przed pierwszą późniejszą sekcją szablonu obecną w dokumencie, inaczej na końcu
            insert_index = len(document_lines_lst)
            for found_name, heading_index, end_index in sections_lst:
                if found_name in later_names_lst:
                    insert_index = heading_index
                    break

            # Dopisanie sekcji z `Brak.`; na końcu dokumentu bez pustej linii na końcu najpierw pusta linia oddzielająca
            if section_is_missing:
                last_line_is_filled = bool(document_lines_lst) and document_lines_lst[-1] != ""
                if insert_index == len(document_lines_lst) and last_line_is_filled:
                    document_lines_lst.append("")
                    insert_index += 1
                added_lines_lst = [f"## {section_name}", "Brak.", ""]
                document_lines_lst[insert_index:insert_index] = added_lines_lst

    # --- Szablon do promptu ---

    def for_prompt(
        self,
    ) -> str:
        """Zwraca tekst szablonu do wklejenia w prompt: sekcje `## ` z komentarzami (wymagalność i instrukcja dla modelu).

        Po co: model dostaje dokładnie tę formę, którą potem sprawdza `check_headings`.

        Uwaga: tekst przed pierwszą sekcją szablonu (opis szablonu, wzór nagłówka pisanego przez kod) nie
        jest częścią wyniku, a komentarze `<!-- dev: ... -->` są z niego usunięte. Wołać po `load()`.
        Czyta: `prompt_text`.
        """
        # Tekst sekcji zapamiętany przy wczytaniu szablonu
        prompt_text = self.prompt_text

        return prompt_text

    # --- Wspólne ---

    def _split_lines(
        self,
        text: str,
    ) -> list[str]:
        """Dzieli tekst na linie, traktując `\\r\\n` jak `\\n` i pomijając komentarze `<!-- dev: ... -->`.

        Tekst z Windows i od modelu ma różne końce linii. Komentarze dla dewelopera znikają razem z liniami,
        w których stoją, więc numery linii liczą się już po ich usunięciu.
        """
        # Ujednolicenie końców linii
        text_with_unix_newlines = text.replace("\r\n", "\n")

        # Usunięcie komentarzy dla dewelopera: dla kodu i modelu ich nie ma
        text_without_dev_comments = _tools.remove_dev_comments(text_with_unix_newlines)

        # Podział na linie
        text_lines_lst = text_without_dev_comments.split("\n")

        return text_lines_lst

    def _read_section_body(
        self,
        document_lines_lst: list[str],
        heading_index: int,
        end_index: int,
    ) -> str:
        """Zwraca treść sekcji z linii dokumentu: od linii po nagłówku do `end_index`, bez komentarzy `<!-- -->` i bez pustych brzegów."""
        # Linie sekcji złożone w tekst, z usuniętymi komentarzami
        body_lines_lst = document_lines_lst[heading_index + 1:end_index]
        body_text = "\n".join(body_lines_lst)
        body_without_comments = re.sub(r"<!--.*?-->", "", body_text, flags=re.S)

        # Treść bez pustych linii i spacji na brzegach
        section_body = body_without_comments.strip()
        return section_body

    def _is_required(
        self,
        section_name: str,
        role: str,
    ) -> bool:
        """Mówi, czy sekcja `section_name` z szablonu jest wymagana dla roli `role`.

        Sekcja jest wymagana, gdy ma wymagalność `wymagane` i albo nie ma listy ról (wszystkie role), albo
        rola `role` jest na tej liście. Czyta: `sections_dic`.
        """
        # Wymagalność i role sekcji z szablonu
        section_requirement_dic = self.sections_dic[section_name]
        requirement = section_requirement_dic["requirement"]
        roles_lst = section_requirement_dic["roles_lst"]

        # Wymagana, gdy ma wymagalność `wymagane` i dotyczy wszystkich ról albo tej roli
        is_required = requirement == "wymagane" and (not roles_lst or role in roles_lst)
        return is_required
