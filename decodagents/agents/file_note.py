"""Autor notatki pliku: z kodu jednego pliku robota, wiedzy przypisanej plikowi i planu powstaje notatka w formacie `formaty/notatka.md`.

Istnieje, bo notatka pliku jest podstawowym produktem programu: przyszły model odpowiada na pytania o robota
wyłącznie z notatek. Autor dostaje kod z numerami linii (po zamaskowaniu sekretów), jednostki kodu z zakresami,
wskazówkę i framework z planu oraz tylko te pliki wiedzy, które planista przypisał temu plikowi.
Warstwa: agenci, węzeł `file_note` grafu (jeden obiekt na plik); wynik zapisuje w `notatki/pliki/<ścieżka>.md`
i przekazuje dalej jako `NoteResult`.
"""

import datetime
import os

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.technologies.base as _base
import decodagents.tools as _tools


# --- FileNote ---

class FileNote:
    """Pisze i zapisuje notatkę jednego pliku robota jednym wywołaniem modelu i zwraca ją jako `NoteResult`.

    Po co: jedno miejsce zna drogę od pliku robota do notatki: odczyt i przygotowanie kodu, dobór wiedzy,
    prompt, wywołanie modelu z kontrolą formy, nagłówek od kodu i zapis pliku. Kolejne kroki (recenzja,
    poprawka z uwag, kontrola numerów linii, kawałki dla długich plików) dochodzą do `run()` jako osobne metody.

    Uwaga: to feature z `run()`. Plik, którego model nie zobaczy (rola bez notatki, rozmiar ponad
    `analysis.max_file_size_kb`, nieczytelny), nie powoduje wywołania modelu: wynik ma wtedy pustą notatkę
    i powód w `error_text`. Plik dłuższy niż `analysis.chunk_lines` jest na razie opisywany w jednym wywołaniu
    (z ostrzeżeniem w logu). Błędy modelu (`LlmError`) i wiedzy (`KnowledgeError`) przechodzą do wołającego,
    który decyduje, czy przebieg idzie dalej. Atrybutów (poza wynikiem `run()`) nie czytamy z zewnątrz.
    """

    # Linie nagłówka notatki pisane przez kod (muszą być takie same jak w `formaty/notatka.md`)
    TITLE_TEMPLATE = "# Notatka: <plik>"
    FILE_LINE_TEMPLATE = "Plik: `<plik>`"
    ROLE_LINE_TEMPLATE = "Rola: <rola>"
    GENERATED_LINE_TEMPLATE = "Wygenerowano: <data>"

    # Katalog notatek plików w katalogu wyników i adnotacja przy pustym pliku wiedzy
    NOTES_DIR = "notatki/pliki"
    EMPTY_KNOWLEDGE_TEXT = "(plik wiedzy jest pusty - zespół nie ma jeszcze wiedzy na ten temat)"

    def __init__(
        self,
        context: _context.RunContext,
        project_map: _model.ProjectMap,
        plan: _model.Plan,
        source_file: _model.SourceFile,
    ) -> None:
        # Wspólne obiekty przebiegu, mapa projektu ze skanu, plan robota i opisywany plik
        self.context = context
        self.project_map = project_map
        self.plan = plan
        self.source_file = source_file

        # Nazwa agenta w configu, w logu i w katalogu `prompts/`
        self.agent_name = "analyst"

        # Szablon notatki, powód pominięcia pliku (pusty, gdy model ma go zobaczyć) i kod z numerami linii dla modelu
        self.template = None
        self.skip_reason = ""
        self.code_text = ""

        # Wiedza przypisana plikowi (lista słowników ze ścieżką i treścią) i dane do promptu
        self.knowledge_blocks_lst = []
        self.prompt_data_dic = None

        # Odpowiedź modelu, usterki, które w niej zostały po poprawkach, i ścieżka zapisanej notatki
        self.generated_text = ""
        self.problems_lst = []
        self.note_text = ""
        self.note_path = ""

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> _model.NoteResult:
        """Pisze i zapisuje notatkę pliku i zwraca ją jako `NoteResult`; plik pominięty daje wynik z powodem w `error_text`.

        Kolejność: szablon notatki, odczyt i przygotowanie kodu, a gdy model ma plik zobaczyć: dobór wiedzy,
        dane do promptu, wywołanie modelu, zapis notatki; na końcu linia w logu i wynik. Recenzja (jedna runda),
        poprawka z uwag i kontrola numerów linii wejdą po wywołaniu modelu, przed zapisem.
        """
        self._load_template()
        self._read_code()

        # Plik, którego model nie zobaczy, pomija dalsze kroki
        if self.skip_reason == "":
            self._select_knowledge()
            self._build_prompt_data()
            self._write_note()
            self._save_note()

        self._write_note_log()
        note_result = self._build_result()

        return note_result

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_template(
        self,
    ) -> None:
        """Wczytuje szablon notatki `formaty/notatka.md`; zły szablon kończy się `FormatError`.

        Wypełnia: `template`. Czyta: `context`.
        """
        # Szablon notatki z katalogu formatów z configu
        template_path = os.path.join(self.context.config.formats_dir, "notatka.md")
        self.template = _formats.Template(template_path)
        self.template.load()

    def _read_code(
        self,
    ) -> None:
        """Przygotowuje kod pliku dla modelu albo ustala powód, dla którego model plikowi się nie przyjrzy.

        Kod jest odczytany przez technologię robota, zamaskowany (wartości sekretów z configu) i dopiero potem
        zamieniony przez `Technology.prepare_code` na postać z numerami linii oryginału.
        Wypełnia: `skip_reason`, `code_text`. Czyta: `project_map`, `source_file`, `context`.
        """
        # Powód pominięcia: rola bez notatki albo rozmiar ponad limit
        self.skip_reason = self._find_skip_reason()

        # Kod dla modelu tylko dla pliku, który model ma zobaczyć
        if self.skip_reason == "":
            self._load_code_text()

    def _find_skip_reason(
        self,
    ) -> str:
        """Zwraca powód, dla którego plik nie może trafić do modelu, albo pusty tekst, gdy może.

        Pliki bez notatki (sekrety, puste, zależności, dokumentacja, inne) nie są otwierane, a plik większy niż
        `analysis.max_file_size_kb` (rozmiar z systemu plików) jest pomijany bez wywołania modelu.
        """
        # Ścieżki plików, które dostają notatkę, i rozmiar pliku w KB wobec limitu z configu
        note_paths_lst = [note_file.relative_path for note_file in self.project_map.note_files_lst]
        size_kb = self.source_file.size_bytes // 1024
        limit_kb = self.context.config.max_file_size_kb
        size_limit_bytes = limit_kb * 1024

        # Pierwszy napotkany powód; pusty tekst oznacza, że plik można opisać
        skip_reason = ""
        if self.source_file.relative_path not in note_paths_lst:
            skip_reason = f"plik nie dostaje notatki (rola: {self.source_file.role})"
        elif self.source_file.size_bytes > size_limit_bytes:
            skip_reason = f"plik pominięty: ma {size_kb} KB, a limit to {limit_kb} KB (analysis.max_file_size_kb)"

        return skip_reason

    def _load_code_text(
        self,
    ) -> None:
        """Czyta plik przez technologię robota, maskuje sekrety i zapisuje kod z numerami linii; nieczytelny plik ustawia powód pominięcia.

        Technologia jest tworzona z nazwy zapisanej w mapie projektu (`TechnologyLoader.create`), z listą plików
        bez sekretów, tak jak robił to skaner.
        Wypełnia: `code_text`, `skip_reason`. Czyta: `project_map`, `source_file`, `context`.
        """
        # Technologia robota z nazwy w mapie i z listą plików, których treść wolno czytać
        readable_paths_lst = [
            project_file.relative_path
            for project_file in self.project_map.files_lst
            if project_file.role != "sekret"
        ]
        loader = _base.TechnologyLoader(self.context.config, self.project_map.project_root, readable_paths_lst)
        technology = loader.create(self.project_map.technology_name)

        # Odczyt pliku; nieczytelny plik kończy się powodem pominięcia, a nie wyjątkiem
        original_text = None
        try:
            original_text = technology.read_file(self.source_file.relative_path)
        except (OSError, ValueError) as read_error:
            self.skip_reason = f"nie udało się odczytać pliku ({read_error})"

        # Maskowanie sekretów, a dopiero potem postać dla modelu (numery linii oryginału zostają)
        if original_text is not None:
            masked_text = _tools.mask_secrets(original_text, self.context.config.secret_values_lst)
            self.code_text = technology.prepare_code(self.source_file.relative_path, masked_text)

    def _select_knowledge(
        self,
    ) -> None:
        """Czyta pliki wiedzy, które planista przypisał temu plikowi; `wiedza/index.md` dochodzi do promptu osobno.

        Pusty plik wiedzy trafia do promptu z adnotacją, żeby autor wpisał go w „Braki wiedzy”.
        Błąd pliku wiedzy (`KnowledgeError`) przechodzi do wołającego.
        Wypełnia: `knowledge_blocks_lst`. Czyta: `plan`, `source_file`, `context`.
        """
        # Ścieżki wiedzy przypisane plikowi w planie (plik bez wpisu nie dostaje wiedzy)
        assigned_paths_lst = self.plan.knowledge_paths_dic.get(self.source_file.relative_path, [])

        # Treść każdego przypisanego pliku wiedzy
        self.knowledge_blocks_lst = []
        for knowledge_path in assigned_paths_lst:
            knowledge_text = self.context.knowledge.read_file(knowledge_path)

            # Pusty plik wiedzy z adnotacją, żeby autor wpisał go w „Braki wiedzy”
            if knowledge_text == "":
                knowledge_text = self.EMPTY_KNOWLEDGE_TEXT

            knowledge_block_dic = {"sciezka": knowledge_path, "tresc": knowledge_text}
            self.knowledge_blocks_lst.append(knowledge_block_dic)

    def _build_prompt_data(
        self,
    ) -> None:
        """Składa dane dla `prompts/analyst/user.md`: opis pliku, kontekst z planu, wiedzę, kod i szablon notatki.

        Wypełnia: `prompt_data_dic`. Czyta: `project_map`, `plan`, `source_file`, `knowledge_blocks_lst`,
        `code_text`, `template`.
        """
        # Jednostki kodu pliku z zakresami linii i punkty wejścia robota
        units_lst = [
            {"nazwa": unit.unit_name, "od": unit.start_line, "do": unit.end_line}
            for unit in self.source_file.units_lst
        ]
        entrypoints_lst = [
            {"plik": entrypoint.relative_path, "powod": entrypoint.reason}
            for entrypoint in self.project_map.entrypoints_lst
        ]

        # Wskazówka planisty dla pliku i framework z planu (bez frameworka: `brak`)
        hint_text = self.plan.hints_dic.get(self.source_file.relative_path, "")
        framework_name = self.plan.framework_name or "brak"

        # Dane promptu; nazwy kluczy to zmienne szablonu `user.md`
        self.prompt_data_dic = {
            "plik": self.source_file.relative_path,
            "rola": self.source_file.role,
            "robot": self.project_map.project_name,
            "technologia": self.project_map.technology_name,
            "framework": framework_name,
            "podsumowanie": self.plan.summary_text,
            "wskazowka": hint_text,
            "jednostki": units_lst,
            "punkty_wejscia": entrypoints_lst,
            "wiedza": self.knowledge_blocks_lst,
            "kod": self.code_text,
            "szablon": self.template.for_prompt(),
        }

    def _write_note(
        self,
    ) -> None:
        """Woła model analityka przez `Generation`, które sprawdza formę notatki dla roli pliku i prosi o poprawki.

        Plik dłuższy niż `analysis.chunk_lines` dostaje ostrzeżenie w logu i jest opisywany w jednym wywołaniu.
        Błąd modelu (`LlmError`) przechodzi do wołającego.
        Wypełnia: `generated_text`, `problems_lst`. Czyta: `context`, `prompt_data_dic`, `template`, `source_file`.
        """
        # Ostrzeżenie o długim pliku, który idzie do modelu w całości
        chunk_lines = self.context.config.chunk_lines
        if self.source_file.line_count > chunk_lines:
            self.context.run_log.write(
                self.agent_name,
                f"{self.source_file.relative_path}: {self.source_file.line_count} linii, więcej niż "
                f"analysis.chunk_lines ({chunk_lines}) - plik opisywany w jednym wywołaniu",
            )

        # Wywołanie modelu; kontrole dodatkowe (numery linii) dojdą w kolejnych krokach
        extra_checks_lst = []
        self.generated_text, self.problems_lst = self.context.generation.generate(
            self.agent_name,
            self.prompt_data_dic,
            self.template,
            self.source_file.role,
            extra_checks_lst,
            self.source_file.relative_path,
        )

    def _save_note(
        self,
    ) -> None:
        """Zapisuje notatkę w `notatki/pliki/<ścieżka>.md` z nagłówkiem pisanym przez kod (tytuł, plik, rola, data).

        Wypełnia: `note_path`, `note_text`. Czyta: `source_file`, `generated_text`, `context`.
        """
        # Nagłówek: tytuł, plik, rola i dzień wygenerowania; pod nim sekcje od modelu
        relative_path = self.source_file.relative_path
        today_text = datetime.date.today().isoformat()
        title_line = self.TITLE_TEMPLATE.replace("<plik>", relative_path)
        file_line = self.FILE_LINE_TEMPLATE.replace("<plik>", relative_path)
        role_line = self.ROLE_LINE_TEMPLATE.replace("<rola>", self.source_file.role)
        generated_line = self.GENERATED_LINE_TEMPLATE.replace("<data>", today_text)
        header_text = "\n".join([title_line, "", file_line, role_line, generated_line])
        self.note_text = header_text + "\n\n" + self.generated_text.strip() + "\n"

        # Zapis w katalogu wyników; struktura katalogów jak w robocie
        note_relative_path = f"{self.NOTES_DIR}/{relative_path}.md"
        self.note_path = self.context.output.write_text(note_relative_path, self.note_text)

    def _write_note_log(
        self,
    ) -> None:
        """Zapisuje w logu pod nazwą agenta linię o zapisanej notatce albo o powodzie pominięcia pliku.

        Czyta: `skip_reason`, `source_file`, `note_path`, `context`.
        """
        # Linia o wyniku dla pliku
        relative_path = self.source_file.relative_path
        if self.skip_reason == "":
            log_text = f"{relative_path}: notatka zapisana: {self.note_path}"
        else:
            log_text = f"{relative_path}: pominięty - {self.skip_reason}"
        self.context.run_log.write(self.agent_name, log_text)

    def _build_result(
        self,
    ) -> _model.NoteResult:
        """Składa `NoteResult` z tekstu notatki, usterek formy, które zostały po poprawkach, i powodu pominięcia.

        Czyta: `source_file`, `note_text`, `problems_lst`, `skip_reason`.
        """
        # Wynik dla pliku; pominięty plik ma pustą notatkę i powód w `error_text`
        note_result = _model.NoteResult(
            relative_path=self.source_file.relative_path,
            note_text=self.note_text,
            problems_lst=self.problems_lst,
            error_text=self.skip_reason,
        )

        return note_result
