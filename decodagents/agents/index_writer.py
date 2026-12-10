"""Punkt wyjścia zestawu: `index.md`, `notatki/pytania_kontrolne.md` i raporty zbiorcze `braki_wiedzy.md` i `uwagi_recenzji.md`.

Istnieje, bo przyszły model musi od czegoś zacząć, a człowiek sprawdzający notatki chce mieć pytania kontrolne w jednym pliku.
Indeks mówi, co jest w katalogu wyników, w jakiej kolejności to czytać i czego w notatkach brakuje; składa go kod z planu,
notatek i skanu, bez modelu. Pliki zbiorcze też składa kod z gotowych wyników.
Warstwa: rdzeń (agent bez modelu); wołany po wszystkich egzaminatorach przez węzeł `index` grafu.
"""

import datetime
import os
import re

import decodagents.agents.examiner as _examiner
import decodagents.agents.file_note as _file_note
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.reports as _reports


# --- IndexWriter ---

class IndexWriter:
    """Składa i zapisuje `index.md`, `notatki/pytania_kontrolne.md` oraz (przez `NoteReports`) `braki_wiedzy.md` i `uwagi_recenzji.md`.

    Po co: jedno miejsce, które po wszystkich notatkach, przebiegach i pytaniach zamyka zestaw wyników i daje punkt wejścia.

    Uwaga: to feature z `run()`, bez modelu. Sekcje indeksu idą w kolejności szablonu `formaty/index.md`: sześć sekcji składa kod
    (`SECTION_BUILDERS_DIC`), pozostałe (stały tekst) kopiuje z szablonu, więc dodanie takiej sekcji nie wymaga zmiany kodu.
    Tylko pliki z notatką z tekstem wchodzą do spisów i odsyłaczy; pozostałe są w `Pokrycie` z powodem. Części pytań idą do
    `pytania_kontrolne.md` w kolejności czytania. Bez pytań pliki i tak powstają (z informacją o braku), żeby odsyłacze
    z indeksu nie prowadziły donikąd.
    """

    # Szablony (indeks, pytania, notatka z sekcją `Cel`), plik pytań i zapis braku pozycji
    INDEX_TEMPLATE_FILE = "index.md"
    QUESTIONS_TEMPLATE_FILE = "pytania_kontrolne.md"
    NOTE_TEMPLATE_FILE = "notatka.md"
    QUESTIONS_PATH = "notatki/pytania_kontrolne.md"
    NO_ITEMS_TEXT = "Brak."
    NO_QUESTIONS_TEXT = "Nie ułożono pytań kontrolnych."

    # Sekcje składane przez kod: nazwa (jak w `formaty/index.md`) -> metoda; inne sekcje szablonu kod kopiuje bez zmian
    SECTION_BUILDERS_DIC = {
        "O projekcie": "_build_summary",
        "Punkty wejścia": "_build_entrypoints",
        "Kolejność czytania": "_build_reading_order",
        "Spis notatek": "_build_notes_list",
        "Drzewo plików": "_build_tree",
        "Pokrycie": "_build_coverage",
    }

    # Koniec pierwszego zdania sekcji `Cel`
    SENTENCE_END_PATTERN = r"(?<=[.!?])\s"

    # Najwięcej znaków powodu braku notatki w sekcji `Pokrycie`
    REASON_MAX_LENGTH = 200

    def __init__(
        self,
        context: _context.RunContext,
        project_map: _model.ProjectMap,
        plan: _model.Plan,
        notes_lst: list[_model.NoteResult],
        questions_lst: list[tuple[str, str]],
    ) -> None:
        self.context = context
        self.project_map = project_map
        self.plan = plan
        self.notes_lst = notes_lst

        # Notatki z tekstem i części pytań po ścieżce pliku oraz kolejność czytania tylko dla plików z notatką
        self.notes_dic = {note.relative_path: note for note in notes_lst if note.note_text}
        self.questions_dic = dict(questions_lst)
        self.order_lst = [path for path in project_map.reading_order_lst if path in self.notes_dic]

        # Szablony po nazwie pliku wypełnia run()
        self.templates_dic = {}

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Zapisuje pytania kontrolne, raporty zbiorcze i `index.md` z wyników zebranych w stanie przebiegu."""
        self._load_templates()
        self._write_questions()
        _reports.NoteReports(self.context, self.notes_lst).run()
        self._write_index()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_templates(
        self,
    ) -> None:
        """Wczytuje szablony indeksu, pytań i notatki z katalogu formatów; zły szablon kończy się `FormatError`.

        Wypełnia: `templates_dic`. Czyta: `context`.
        """
        # Szablony z katalogu formatów z configu
        for template_file in (self.INDEX_TEMPLATE_FILE, self.QUESTIONS_TEMPLATE_FILE, self.NOTE_TEMPLATE_FILE):
            template = _formats.Template(os.path.join(self.context.config.formats_dir, template_file))
            template.load()
            self.templates_dic[template_file] = template

    def _write_questions(
        self,
    ) -> None:
        """Składa `notatki/pytania_kontrolne.md`: nagłówek z szablonu, potem dla każdego pliku w kolejności czytania `## <ścieżka>` i jego pytania.

        Czyta: `templates_dic`, `questions_dic`, `order_lst`.
        """
        # Pytania plików, które je dostały (sekcja `Pytania` bez nagłówka)
        template = self.templates_dic[self.QUESTIONS_TEMPLATE_FILE]
        questions_section = _examiner.QuestionCheck.QUESTIONS_SECTION
        blocks_lst = [f"## {path}\n\n{template.cut_section(self.questions_dic[path], questions_section)}" for path in self.order_lst if path in self.questions_dic]

        # Plik z nagłówkiem i pytaniami albo informacją o ich braku
        body_text = "\n\n".join(blocks_lst) or self.NO_QUESTIONS_TEXT
        self.context.output.write_text(self.QUESTIONS_PATH, f"{self._fill_head(template.head_text)}\n\n{body_text}\n")

    def _write_index(
        self,
    ) -> None:
        """Składa i zapisuje `index.md`: nagłówek z szablonu i sekcje w kolejności szablonu (zbudowane przez kod albo skopiowane).

        Pusta sekcja dostaje `Brak.`. Dopisuje linię do logu z liczbą notatek w spisie.
        Czyta: `templates_dic`, `order_lst`.
        """
        # Nagłówek, potem każda sekcja szablonu: składana metodą z `SECTION_BUILDERS_DIC` albo kopiowana z szablonu
        template = self.templates_dic[self.INDEX_TEMPLATE_FILE]
        blocks_lst = [self._fill_head(template.head_text)]
        for section_name in template.sections_dic:
            method_name = self.SECTION_BUILDERS_DIC.get(section_name)
            body_text = getattr(self, method_name)() if method_name else template.cut_section(template.document_text, section_name)
            blocks_lst.append(f"## {section_name}\n\n{body_text or self.NO_ITEMS_TEXT}")

        # Zapis w katalogu wyników i linia w logu
        self.context.output.write_text("index.md", "\n\n".join(blocks_lst) + "\n")
        self.context.run_log.write("index", f"index.md: {len(self.order_lst)} notatek w spisie, pytania: {len(self.questions_dic)} plików")

    def _fill_head(
        self,
        head_text: str,
    ) -> str:
        """Zwraca nagłówek szablonu z podstawionymi znacznikami `<robot>`, `<data>`, `<technologia>` i `<framework>` (nazwa z planu albo `brak`).

        Czyta: `project_map`, `plan`.
        """
        # Wartości znaczników; znacznika, którego nagłówek nie ma, podstawienie nie rusza
        values_dic = {"<robot>": self.project_map.project_name, "<data>": datetime.date.today().isoformat(), "<technologia>": self.project_map.technology_name, "<framework>": self.plan.framework_name or "brak"}
        for marker_text, value_text in values_dic.items():
            head_text = head_text.replace(marker_text, value_text)

        return head_text

    def _build_summary(
        self,
    ) -> str:
        """Zwraca sekcję `O projekcie`: podsumowanie robota z planu bez zmian."""
        return self.plan.summary_text.strip()

    def _build_entrypoints(
        self,
    ) -> str:
        """Zwraca sekcję `Punkty wejścia`: lista punktowana plików, od których robot startuje (odsyłacz do notatki i powód ze skanu); bez plików bez notatki."""
        return "\n".join(f"- {self._link(entry.relative_path)}: {entry.reason}" for entry in self.project_map.entrypoints_lst if entry.relative_path in self.notes_dic)

    def _build_reading_order(
        self,
    ) -> str:
        """Zwraca sekcję `Kolejność czytania`: lista numerowana odsyłaczy do notatek w kolejności czytania ze skanera."""
        return "\n".join(f"{number}. {self._link(path)}" for number, path in enumerate(self.order_lst, start=1))

    def _build_notes_list(
        self,
    ) -> str:
        """Zwraca sekcję `Spis notatek`: lista punktowana, w pozycji odsyłacz do notatki i pierwsze zdanie jej sekcji `Cel`.

        Czyta: `templates_dic`, `notes_dic`, `order_lst`.
        """
        # Pierwsze zdanie `Celu` każdej notatki (z połączonych linii)
        note_template = self.templates_dic[self.NOTE_TEMPLATE_FILE]
        items_lst = []
        for path in self.order_lst:
            goal_text = " ".join(note_template.cut_section(self.notes_dic[path].note_text, _file_note.FileNote.GOAL_SECTION).split())
            items_lst.append(f"- {self._link(path)}: {re.split(self.SENTENCE_END_PATTERN, goal_text, maxsplit=1)[0]}")

        return "\n".join(items_lst)

    def _build_tree(
        self,
    ) -> str:
        """Zwraca sekcję `Drzewo plików`: blok kodu ze wszystkimi plikami robota ze skanu i ich rolami."""
        tree_lines_lst = [f"{source_file.relative_path}  [{source_file.role}]" for source_file in self.project_map.files_lst]

        return "```\n" + "\n".join(tree_lines_lst) + "\n```"

    def _build_coverage(
        self,
    ) -> str:
        """Zwraca sekcję `Pokrycie`: pliki bez notatki z powodem, problemy notatek, pliki pominięte jako sekrety i puste; pusty tekst, gdy wszystko jest pokryte."""
        # Pliki bez notatki (powód z `NoteResult` w jednej linii, skrócony: błąd modelu bywa wielolinijkowy) i problemy formy lub linii, których nie udało się poprawić
        coverage_lst = []
        for note in self.notes_lst:
            if not note.note_text:
                coverage_lst.append(f"- `{note.relative_path}` - bez notatki: {' '.join(note.error_text.split())[:self.REASON_MAX_LENGTH] or 'brak tekstu'}")
            coverage_lst += [f"- `{note.relative_path}` - {problem_text}" for problem_text in note.problems_lst]

        # Pliki pominięte przez skaner
        coverage_lst += [f"- `{path}` - pominięty jako sekret (tylko metadane)" for path in self.project_map.secret_paths_lst]
        coverage_lst += [f"- `{path}` - pusty plik, bez notatki" for path in self.project_map.empty_paths_lst]

        return "\n".join(coverage_lst)

    def _link(
        self,
        relative_path: str,
    ) -> str:
        """Zwraca odsyłacz Markdown do notatki pliku (względem katalogu wyników)."""
        return f"[{relative_path}](notatki/pliki/{relative_path}.md)"
