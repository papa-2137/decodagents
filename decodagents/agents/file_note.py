"""Autor notatki pliku: z kodu jednego pliku robota, wiedzy z planu robota i podsumowania powstaje notatka w formacie `formaty/notatka.md`.

Istnieje, bo notatka pliku jest podstawowym produktem programu: przyszły model odpowiada na pytania o robota
wyłącznie z notatek. Autor dostaje kod z numerami linii (po zamaskowaniu sekretów), jednostki kodu z zakresami,
podsumowanie i framework z planu oraz pliki wiedzy, które planista wskazał dla całego robota.
Warstwa: agenci, węzeł `file_note` grafu (jeden obiekt na plik); wynik zapisuje w `notatki/pliki/<ścieżka>.md`
i przekazuje dalej jako `NoteResult`.
"""

import datetime
import os

import decodagents.chunks as _chunks
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.note_check as _note_check
import decodagents.technologies.base as _base
import decodagents.tools as _tools


# --- FileNote ---

class FileNote:
    """Pisze i zapisuje notatkę jednego pliku robota (jednym wywołaniem modelu albo po kawałkach), poddaje ją jednej rundzie recenzji i zwraca ją jako `NoteResult`.

    Po co: jedno miejsce zna drogę od pliku robota do notatki: odczyt i przygotowanie kodu, dobór wiedzy,
    prompt, wywołanie modelu z kontrolą formy i numerów linii, recenzja z poprawką, nagłówek od kodu i zapis pliku.

    Uwaga: to feature z `run()`. Plik, którego model nie zobaczy (rola bez notatki, rozmiar ponad
    `analysis.max_file_size_kb`, nieczytelny), nie powoduje wywołania modelu: wynik ma wtedy pustą notatkę
    i powód w `error_text`. Plik dłuższy niż `analysis.chunk_lines` linii jest opisywany po kawałkach
    (`CodeChunks`): analityk pisze notatkę każdego kawałka (z celem, czynnościami i błędami poprzednich),
    a redaktor składa z nich jedną notatkę pliku. Recenzent widzi cały kod i gotową notatkę; przy uwagach plik
    bez kawałków poprawia analityk (z kodem), a plik po kawałkach redaktor (bez kodu); drugiej recenzji nie ma.
    Awaria recenzji albo poprawki nie psuje pliku: notatka zostaje w wersji sprzed nieudanego kroku (błąd jest
    w logu, a `remarks_applied` jest fałszem). Błędy analityka i redaktora (pisania notatki) (`LlmError`) i wiedzy (`KnowledgeError`) przechodzą do wołającego,
    który decyduje, czy przebieg idzie dalej. Atrybutów (poza wynikiem `run()`) nie czytamy z zewnątrz.
    """

    # Linie nagłówka notatki pisane przez kod (muszą być takie same jak w `formaty/notatka.md`)
    TITLE_TEMPLATE = "# Notatka: <plik>"
    FILE_LINE_TEMPLATE = "Plik: `<plik>`"
    ROLE_LINE_TEMPLATE = "Rola: <rola>"
    GENERATED_LINE_TEMPLATE = "Wygenerowano: <data>"

    # Sekcje notatki kawałka, które trafiają do promptu kolejnego kawałka (muszą być takie same jak w `formaty/notatka.md`)
    GOAL_SECTION = "Cel"
    STEPS_SECTION = "Czynności"
    ERRORS_SECTION = "Błędy i wyjątki"
    EMPTY_SECTION_TEXT = "brak"

    # Agent składający notatki kawałków w jedną notatkę pliku
    EDITOR_AGENT_NAME = "editor"

    # Agent recenzji, sekcja z uwagami w odpowiedzi recenzenta (z `formaty/recenzja.md`) i zapis braku uwag
    REVIEWER_AGENT_NAME = "reviewer"
    REMARKS_SECTION = "Uwagi"
    NO_REMARKS_TEXTS = ("Brak uwag.", "Brak.")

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

        # Szablon notatki, szablon recenzji, powód pominięcia pliku (pusty, gdy model ma go zobaczyć) i kod z numerami linii dla modelu
        self.template = None
        self.review_template = None
        self.skip_reason = ""
        self.code_text = ""

        # Wiedza z planu robota (lista słowników ze ścieżką i treścią) i dane do promptu
        self.knowledge_blocks_lst = []
        self.prompt_data_dic = None

        # Kod pliku po liniach, zakresy kawałków (jeden zakres - plik w całości) i notatki kawałków dla redaktora
        self.code_lines_lst = []
        self.chunk_ranges_lst = []
        self.chunk_notes_lst = []

        # Kontrola funkcji i numerów linii notatki względem jednostek pliku
        self.line_check = None

        # Uwagi recenzji (teksty `[sekcja] opis`) i informacja, czy poprawka według nich została naniesiona
        self.remarks_lst = []
        self.remarks_applied = False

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
            self._review_note()
            self._apply_remarks()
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
        """Wczytuje szablony notatki (`formaty/notatka.md`) i recenzji (`formaty/recenzja.md`); zły szablon kończy się `FormatError`.

        Wypełnia: `template`, `review_template`. Czyta: `context`.
        """
        # Szablony z katalogu formatów z configu
        self.template = _formats.Template(os.path.join(self.context.config.formats_dir, "notatka.md"))
        self.template.load()
        self.review_template = _formats.Template(os.path.join(self.context.config.formats_dir, "recenzja.md"))
        self.review_template.load()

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
        """Czyta pliki wiedzy z planu robota (te same dla każdego pliku); `wiedza/index.md` dochodzi do promptu osobno.

        Pusty plik wiedzy trafia do promptu z adnotacją, żeby autor wpisał go w „Braki wiedzy”.
        Błąd pliku wiedzy (`KnowledgeError`) przechodzi do wołającego.
        Wypełnia: `knowledge_blocks_lst`. Czyta: `plan`, `context`.
        """
        # Treść każdego pliku wiedzy z planu robota
        self.knowledge_blocks_lst = []
        for knowledge_path in self.plan.knowledge_paths_lst:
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

        # Framework z planu (bez frameworka: `brak`)
        framework_name = self.plan.framework_name or "brak"

        # Dane promptu; nazwy kluczy to zmienne szablonu `user.md`
        self.prompt_data_dic = {
            "plik": self.source_file.relative_path,
            "rola": self.source_file.role,
            "robot": self.project_map.project_name,
            "technologia": self.project_map.technology_name,
            "framework": framework_name,
            "podsumowanie": self.plan.summary_text,
            "jednostki": units_lst,
            "punkty_wejscia": entrypoints_lst,
            "wiedza": self.knowledge_blocks_lst,
            "kod": self.code_text,
            "kawalek": None,
            "poprawka": None,
            "szablon": self.template.for_prompt(),
        }

    def _write_note(
        self,
    ) -> None:
        """Pisze notatkę pliku: jednym wywołaniem analityka albo, gdy plik ma więcej linii niż `analysis.chunk_lines`, po kawałkach z redaktorem.

        Kawałki wyznacza `CodeChunks` po granicach jednostek kodu; plik krótki to jeden kawałek, czyli zwykłe wywołanie.
        Błąd modelu (`LlmError`) przechodzi do wołającego.
        Wypełnia: `generated_text`, `problems_lst`, `code_lines_lst`, `chunk_ranges_lst`, `line_check`. Czyta: `code_text`, `source_file`, `context`.
        """
        # Podział kodu (jedna linia kodu dla modelu na linię pliku) na kawałki według jednostek pliku
        self.code_lines_lst = self.code_text.split("\n")
        chunks = _chunks.CodeChunks(self.source_file.units_lst, len(self.code_lines_lst), self.context.config.chunk_lines)
        self.chunk_ranges_lst = chunks.run()

        # Kontrola funkcji i numerów linii dla każdej odpowiedzi modelu (notatka pliku, kawałka i redaktora)
        self.line_check = _note_check.LineReferenceCheck(self.template, self.source_file.units_lst, len(self.code_lines_lst))

        # Jedno wywołanie dla pliku w całości, a dla długiego pliku kawałki i redakcja
        if len(self.chunk_ranges_lst) == 1:
            self.generated_text, self.problems_lst = self._generate(self.agent_name, self.prompt_data_dic, self.source_file.relative_path)
        else:
            self._write_chunk_notes()
            self._edit_chunk_notes()

    def _generate(
        self,
        agent_name: str,
        prompt_data_dic: dict,
        target: str,
    ) -> tuple[str, list[str]]:
        """Woła model agenta `agent_name` przez `Generation` (kontrola formy notatki dla roli pliku, prośby o poprawki) i zwraca tekst oraz usterki.

        Kontrola dodatkowa to `LineReferenceCheck`: funkcje i numery linii w notatce muszą zgadzać się z kodem,
        a rozbieżności wracają do modelu jak usterki formy.
        Czyta: `context`, `template`, `source_file`, `line_check`. Parametr `target` to opis w logu.
        """
        # Wywołanie modelu z kontrolą formy dla roli pliku i kontrolą numerów linii
        extra_checks_lst = [self.line_check]
        generated_pair = self.context.generation.generate(agent_name, prompt_data_dic, self.template, self.source_file.role, extra_checks_lst, target)

        return generated_pair

    def _write_chunk_notes(
        self,
    ) -> None:
        """Pisze notatkę każdego kawałka kodu po kolei; kawałek dostaje cel, czynności i błędy poprzednich kawałków.

        Poprzednie kawałki dają kontekst bez powtarzania kodu (np. `break` w kawałku 1, skutek w kawałku 2).
        Usterki notatek kawałków nie są zapisywane - liczą się usterki notatki po redakcji.
        Wypełnia: `chunk_notes_lst`. Czyta: `chunk_ranges_lst`, `code_lines_lst`, `source_file`, `context`.
        """
        # Zakresy kawałków w logu
        relative_path = self.source_file.relative_path
        ranges_text = ", ".join(f"{first_line}-{last_line}" for first_line, last_line in self.chunk_ranges_lst)
        self.context.run_log.write(
            self.agent_name,
            f"{relative_path}: {len(self.code_lines_lst)} linii - kawałki ({len(self.chunk_ranges_lst)}): {ranges_text}",
        )

        # Kolejne kawałki: prompt z kontekstem poprzednich, notatka kawałka i jej streszczenie dla następnych
        self.chunk_notes_lst = []
        earlier_lst = []
        for number, (first_line, last_line) in enumerate(self.chunk_ranges_lst, start=1):
            chunk_data_dic = self._build_chunk_data(number, first_line, last_line, earlier_lst)
            target = f"{relative_path} [kawałek {number}/{len(self.chunk_ranges_lst)}, linie {first_line}-{last_line}]"
            chunk_text, chunk_problems_lst = self._generate(self.agent_name, chunk_data_dic, target)
            self.chunk_notes_lst.append({"nr": number, "od": first_line, "do": last_line, "tekst": chunk_text.strip()})
            earlier_lst.append({
                "od": first_line,
                "do": last_line,
                "cel": self.template.cut_section(chunk_text, self.GOAL_SECTION) or self.EMPTY_SECTION_TEXT,
                "czynnosci": self.template.cut_section(chunk_text, self.STEPS_SECTION) or self.EMPTY_SECTION_TEXT,
                "bledy": self.template.cut_section(chunk_text, self.ERRORS_SECTION) or self.EMPTY_SECTION_TEXT,
            })

    def _build_chunk_data(
        self,
        number: int,
        first_line: int,
        last_line: int,
        earlier_lst: list[dict],
    ) -> dict:
        """Zwraca dane promptu analityka dla kawałka: kod z linii `first_line`-`last_line` (numery bezwzględne), jednostki zachodzące na te linie i opis kawałka.

        Czyta: `prompt_data_dic`, `code_lines_lst`, `chunk_ranges_lst`. Parametr `earlier_lst` to streszczenia poprzednich kawałków.
        """
        # Jednostki, które zachodzą na linie kawałka
        units_lst = [unit_dic for unit_dic in self.prompt_data_dic["jednostki"] if unit_dic["od"] <= last_line and unit_dic["do"] >= first_line]

        # Opis kawałka dla promptu: numer, liczba kawałków, zakres, długość pliku i poprzednie kawałki
        chunk_dic = {
            "nr": number,
            "z": len(self.chunk_ranges_lst),
            "od": first_line,
            "do": last_line,
            "wszystkich": len(self.code_lines_lst),
            "wczesniej": list(earlier_lst),
        }

        # Dane całego pliku z podmienionym kodem, jednostkami i opisem kawałka
        chunk_data_dic = dict(self.prompt_data_dic)
        chunk_data_dic.update({"kod": "\n".join(self.code_lines_lst[first_line - 1:last_line]), "jednostki": units_lst, "kawalek": chunk_dic})

        return chunk_data_dic

    def _edit_chunk_notes(
        self,
    ) -> None:
        """Woła redaktora, który składa notatki kawałków w jedną notatkę pliku (sekcje od `Cel`, bez nagłówka).

        Redaktor nie widzi kodu, tylko notatki kawałków i jednostki całego pliku. Wynik przechodzi kontrolę formy dla roli pliku.
        Wypełnia: `generated_text`, `problems_lst`. Czyta: `chunk_notes_lst`, `source_file`.
        """
        # Dane dla redaktora z notatkami kawałków i wywołanie modelu
        editor_data_dic = self._build_editor_data()
        editor_data_dic["kawalki"] = self.chunk_notes_lst
        target = f"{self.source_file.relative_path} [redakcja {len(self.chunk_notes_lst)} kawałków]"
        self.generated_text, self.problems_lst = self._generate(self.EDITOR_AGENT_NAME, editor_data_dic, target)

    def _build_editor_data(
        self,
    ) -> dict:
        """Zwraca dane promptu redaktora bez notatek kawałków i bez poprawki: plik, rola, liczba linii, jednostki całego pliku i szablon odpowiedzi.

        Czyta: `source_file`, `code_lines_lst`, `prompt_data_dic`, `template`.
        """
        # Dane wspólne dla składania notatki z kawałków i dla poprawki po recenzji
        editor_data_dic = {
            "plik": self.source_file.relative_path,
            "rola": self.source_file.role,
            "wszystkich": len(self.code_lines_lst),
            "jednostki": self.prompt_data_dic["jednostki"],
            "kawalki": [],
            "poprawka": None,
            "szablon": self.template.for_prompt(),
        }

        return editor_data_dic

    def _review_note(
        self,
    ) -> None:
        """Recenzent porównuje notatkę z całym kodem i wiedzą pliku i zwraca uwagi (jedna runda); awaria recenzji zostawia notatkę bez uwag.

        Uwagi to teksty `[sekcja] opis`; `Brak uwag.` daje pustą listę. Błąd recenzji (np. modelu) trafia do logu,
        a przebieg idzie dalej.
        Wypełnia: `remarks_lst`. Czyta: `prompt_data_dic`, `generated_text`, `review_template`, `source_file`, `context`.
        """
        # Dane notatki pliku z notatką do oceny i szablonem recenzji zamiast szablonu notatki
        relative_path = self.source_file.relative_path
        review_data_dic = dict(self.prompt_data_dic)
        review_data_dic.update({"notatka": self.generated_text.strip(), "szablon": self.review_template.for_prompt()})

        # Recenzja bez roli pliku (szablon recenzji nie ma sekcji zależnych od roli) i bez kontroli dodatkowych
        self.remarks_lst = []
        try:
            review_text, _ = self.context.generation.generate(
                self.REVIEWER_AGENT_NAME, review_data_dic, self.review_template, "", [], f"{relative_path} (recenzja)"
            )
            self.remarks_lst = self._read_remarks(review_text)
            self.context.run_log.write(self.REVIEWER_AGENT_NAME, f"{relative_path}: recenzja - uwag: {len(self.remarks_lst)}")
        except Exception as review_error:
            self.context.run_log.write_error(self.REVIEWER_AGENT_NAME, review_error)
            self.context.run_log.write(self.REVIEWER_AGENT_NAME, f"{relative_path}: recenzja nieudana - notatka bez uwag")

    def _read_remarks(
        self,
        review_text: str,
    ) -> list[str]:
        """Zwraca uwagi z sekcji `Uwagi` recenzji jako teksty bez znaku listy; `Brak uwag.` albo `Brak.` daje pustą listę."""
        # Treść sekcji z uwagami i rozpoznanie braku uwag po treści
        section_text = self.review_template.cut_section(review_text, self.REMARKS_SECTION)
        remarks_lst = []
        if section_text.strip() not in self.NO_REMARKS_TEXTS:
            remarks_lst = [item_line.lstrip("-* ").strip() for item_line in section_text.split("\n") if item_line.strip() != ""]

        return remarks_lst

    def _apply_remarks(
        self,
    ) -> None:
        """Poprawia notatkę według uwag recenzenta: analityk z kodem (plik bez kawałków) albo redaktor bez kodu (plik po kawałkach); bez drugiej recenzji.

        Poprawiona notatka przechodzi tę samą kontrolę formy i numerów linii. Awaria poprawki zostawia notatkę
        sprzed poprawki, a `remarks_applied` pozostaje fałszem.
        Zmienia: `generated_text`, `problems_lst`, `remarks_applied`. Czyta: `remarks_lst`, `chunk_ranges_lst`, `prompt_data_dic`, `source_file`.
        """
        # Bez uwag nie ma czego poprawiać
        if not self.remarks_lst:
            return

        # Poprzednia notatka i uwagi; plik po kawałkach dostaje poprawkę od redaktora (bez kodu), pozostałe od analityka (z kodem)
        relative_path = self.source_file.relative_path
        fix_dic = {"notatka": self.generated_text.strip(), "uwagi": self.remarks_lst}
        if len(self.chunk_ranges_lst) > 1:
            fix_agent_name = self.EDITOR_AGENT_NAME
            fix_data_dic = self._build_editor_data()
        else:
            fix_agent_name = self.agent_name
            fix_data_dic = dict(self.prompt_data_dic)
        fix_data_dic["poprawka"] = fix_dic

        # Poprawka; wynik zastępuje notatkę dopiero po udanym wywołaniu
        try:
            self.generated_text, self.problems_lst = self._generate(fix_agent_name, fix_data_dic, f"{relative_path} (poprawka po recenzji)")
            self.remarks_applied = True
            self.context.run_log.write(fix_agent_name, f"{relative_path}: poprawka po recenzji zapisana, usterki: {len(self.problems_lst)}")
        except Exception as fix_error:
            self.context.run_log.write_error(fix_agent_name, fix_error)
            self.context.run_log.write(fix_agent_name, f"{relative_path}: poprawka po recenzji nieudana - zostaje notatka sprzed poprawki")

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

        Czyta: `source_file`, `note_text`, `remarks_lst`, `remarks_applied`, `problems_lst`, `skip_reason`.
        """
        # Wynik dla pliku; pominięty plik ma pustą notatkę i powód w `error_text`
        note_result = _model.NoteResult(
            relative_path=self.source_file.relative_path,
            note_text=self.note_text,
            remarks_text="\n".join(f"- {remark_text}" for remark_text in self.remarks_lst),
            remarks_applied=self.remarks_applied,
            problems_lst=self.problems_lst,
            error_text=self.skip_reason,
        )

        return note_result
