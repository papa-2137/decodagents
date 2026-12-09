"""Pytania kontrolne z kodu jednego pliku robota: trzy pytania z miejscem odpowiedzi (`Gdzie w kodzie: plik:linia`).

Istnieje, bo człowiek, który sprawdza notatki w kilocode, potrzebuje pytań, na które odpowiedź wynika z samego kodu:
zadaje je modelowi czytającemu notatki i porównuje odpowiedzi z kodem we wskazanym miejscu. Egzaminator czyta kod
pliku bez notatki (agent `examiner`), a kod sprawdza, czy każde miejsce odpowiedzi wskazuje linię badanego pliku.
Warstwa: rdzeń (agent); wołany przez węzeł `examiner` grafu (`Send`, jeden na plik z notatką), części składa `IndexWriter`.
"""

import os
import re

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.technologies.base as _base


# --- QuestionCheck ---

class QuestionCheck:
    """Kontrola dodatkowa `Generation` dla pytań egzaminatora: trzy pytania, każde z miejscem odpowiedzi w badanym pliku.

    Po co: pytanie z miejscem w innym pliku albo w linii spoza pliku nie ma sprawdzalnej odpowiedzi, więc wraca do modelu
    jako usterka formy do poprawy.

    Uwaga: to klasa usługowa z jedną metodą `check(text)` (kontrakt kontroli dodatkowej). Sekcję pytań wycina
    `Template.cut_section`, a linie `Gdzie w kodzie: `<plik>`:<linia>` czyta wyrażenie regularne.
    """

    # Nazwa sekcji z pytaniami (musi być taka sama jak w `formaty/pytania_kontrolne.md`) i liczba pytań na plik
    QUESTIONS_SECTION = "Pytania"
    QUESTIONS_COUNT = 3

    def __init__(
        self,
        template: _formats.Template,
        source_path: str,
        line_count: int,
    ) -> None:
        self.template = template
        self.source_path = source_path
        self.line_count = line_count

    def check(
        self,
        text: str,
    ) -> list[str]:
        """Zwraca usterki pytań w `text`: zła liczba pytań, pytanie bez miejsca odpowiedzi, plik inny niż badany, linia poza plikiem.

        Czyta: `template`, `source_path`, `line_count`.
        """
        # Pytania (linie numerowane) i miejsca odpowiedzi (plik i linia) z sekcji pytań
        questions_text = self.template.cut_section(text, self.QUESTIONS_SECTION)
        questions_count = len(re.findall(r"^\d+\. ", questions_text, flags=re.M))
        places_lst = re.findall(r"^\s+Gdzie w kodzie: `([^`]*)`:(\d+)\s*$", questions_text, flags=re.M)

        # Liczba pytań i miejsc; każde pytanie ma mieć jedno miejsce
        problems_lst = []
        if questions_count != self.QUESTIONS_COUNT or len(places_lst) != questions_count:
            problems_lst.append(f"[{self.QUESTIONS_SECTION}] potrzeba dokładnie {self.QUESTIONS_COUNT} pytań, każde z jedną linią `Gdzie w kodzie: `<plik>`:<linia>`; jest pytań: {questions_count}, miejsc: {len(places_lst)}.")

        # Miejsce w badanym pliku i w jego liniach
        for place_path, place_line in places_lst:
            if place_path != self.source_path:
                problems_lst.append(f"[{self.QUESTIONS_SECTION}] miejsce `{place_path}`:{place_line} - wskazuj tylko plik `{self.source_path}`.")
            elif not 1 <= int(place_line) <= self.line_count:
                problems_lst.append(f"[{self.QUESTIONS_SECTION}] linia {place_line} poza plikiem `{self.source_path}` (ma {self.line_count} linii).")

        return problems_lst


# --- Examiner ---

class Examiner:
    """Układa trzy pytania kontrolne z kodu jednego pliku robota i zwraca je jako sekcję `Pytania` w formie szablonu.

    Po co: człowiek ocenia, czy notatki wystarczają, pytając o rzeczy, które widać w kodzie; pytania nie mogą wynikać
    z notatek, więc egzaminator ich nie dostaje (ani wiedzy, ani planu).

    Uwaga: to feature z `run()`. Własne błędy łapie sam (jak `FlowWriter`): wyjątek (model, szablon, odczyt pliku) daje
    pusty tekst, linię błędu w logu i wpis w `problems_lst`; usterki formy, które zostały po poprawkach, idą do `problems_lst`,
    a pytania są zwracane. Wołający pomija plik, który zwrócił pusty tekst.
    """

    # Nazwa agenta (prompty w `prompts/examiner/`, model w configu) i szablon części pytań
    AGENT_NAME = "examiner"
    TEMPLATE_FILE = "pytania_kontrolne.md"

    def __init__(
        self,
        context: _context.RunContext,
        project_map: _model.ProjectMap,
        source_file: _model.SourceFile,
    ) -> None:
        self.context = context
        self.project_map = project_map
        self.source_file = source_file

        # Usterki po poprawkach i błąd pliku, z prefiksem agenta (węzeł dopisuje je do `problems_lst` stanu)
        self.problems_lst = []

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> str:
        """Zwraca sekcję `Pytania` dla pliku (tekst w formie szablonu) albo pusty tekst, gdy pytań nie udało się ułożyć.

        Kolejność: szablon, kod pliku z numerami linii, wywołanie modelu z kontrolą miejsc.
        """
        # Błąd jednego pliku nie zatrzymuje przebiegu
        questions_text = ""
        try:
            template = self._load_template()
            code_text = self._read_code()
            questions_text = self._generate(template, code_text)
        except Exception as raised_error:
            self.context.run_log.write_error(self.AGENT_NAME, raised_error)
            self.problems_lst.append(f"[{self.AGENT_NAME}] {self.source_file.relative_path}: {type(raised_error).__name__}: {raised_error}")

        return questions_text

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_template(
        self,
    ) -> _formats.Template:
        """Wczytuje szablon części pytań (`formaty/pytania_kontrolne.md`) i zwraca go; zły szablon kończy się `FormatError`.

        Czyta: `context`.
        """
        # Szablon z katalogu formatów z configu
        template = _formats.Template(os.path.join(self.context.config.formats_dir, self.TEMPLATE_FILE))
        template.load()

        return template

    def _read_code(
        self,
    ) -> str:
        """Zwraca kod pliku dla modelu (zamaskowane sekrety, numery linii); błąd odczytu przechodzi do `run()`.

        Czyta: `project_map`, `source_file`, `context`.
        """
        # Loader z listą plików bez sekretów, jak w `FileNote`; odczyt robi wspólna metoda loadera
        readable_paths_lst = [project_file.relative_path for project_file in self.project_map.files_lst if project_file.role != "sekret"]
        loader = _base.TechnologyLoader(self.context.config, self.project_map.project_root, readable_paths_lst)
        code_text = loader.read_code(self.project_map.technology_name, self.source_file.relative_path)

        return code_text

    def _generate(
        self,
        template: _formats.Template,
        code_text: str,
    ) -> str:
        """Woła model z kodem pliku i kontrolą miejsc, dopisuje usterki, które zostały, do `problems_lst` i zwraca tekst pytań.

        Czyta: `context`, `project_map`, `source_file`.
        """
        # Dane promptu; nazwy kluczy to zmienne szablonu `prompts/examiner/user.md`
        prompt_data_dic = {
            "plik": self.source_file.relative_path,
            "rola": self.source_file.role,
            "robot": self.project_map.project_name,
            "kod": code_text,
            "szablon": template.for_prompt(),
        }

        # Wywołanie modelu; rola pliku nie ma tu znaczenia, a jedyna kontrola dodatkowa to kontrola miejsc
        place_check = QuestionCheck(template, self.source_file.relative_path, self.source_file.line_count)
        questions_text, form_problems_lst = self.context.generation.generate(self.AGENT_NAME, prompt_data_dic, template, "", [place_check], self.source_file.relative_path)
        self.problems_lst.extend(f"[{self.AGENT_NAME}] {self.source_file.relative_path}: {problem_text}" for problem_text in form_problems_lst)

        return questions_text
