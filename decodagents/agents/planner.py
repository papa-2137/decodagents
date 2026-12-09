"""Planista: jedno wywołanie modelu po skanie daje podsumowanie robota, framework, kolejność czytania i wiedzę dla każdego pliku.

Istnieje, bo autor notatki widzi jeden plik, a planista całą mapę projektu: podsumowanie trafi do indeksu,
framework i wskazówki do promptów autorów notatek, a przypisane pliki wiedzy decydują, co autor notatki
dostanie poza wiedzą ogólną. Planista nie czyta kodu robota - dostaje mapę (ścieżki, role, jednostki, punkty
wejścia), treść plików zależności (po zamaskowaniu sekretów, z limitem rozmiaru) i spis plików wiedzy.
Warstwa: agenci, węzeł `planner` grafu; plik wyników `notatki/_robocze/plan.md` służy też jako diagnostyka.
"""

import datetime
import os
import re

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.tools as _tools


# --- Błąd ---

class PlannerError(Exception):
    """Błąd planisty: plan robota nie powstał, więc dalsze etapy przebiegu nie mają sensu.

    Po co: bez planu każdy plik robota dostałby fałszywe braki wiedzy, a to najdroższa część przebiegu -
    program zatrzymuje się z czytelnym komunikatem, zanim zacznie ją wykonywać.
    """


# --- PlanCheck ---

class PlanCheck:
    """Czyta plan robota z odpowiedzi modelu i sprawdza go względem mapy projektu i bazy wiedzy.

    Po co: jedno miejsce zna składnię planu (linię `Framework`, listę kolejności, podsekcje plików z liniami
    `Wskazówka:` i `Wiedza:`). `Generation` używa go jako kontroli dodatkowej (`check`), a `Planner` do odczytu
    planu (`read`), więc plan sprawdzony i plan odczytany nigdy się nie rozjadą.

    Uwaga: to klasa usługowa z dwiema metodami publicznymi, więc nie ma `run()`. Odczyt jest tolerancyjny:
    brakującą wskazówkę zastępuje pusty tekst, nieznaną ścieżkę wiedzy pomija, pliki nieobecne w kolejności
    czytania dopisuje na końcu w kolejności mapy - a każdą z tych usterek zgłasza `check`. Sprawdza treść
    (ścieżki i linie); nagłówki sekcji sprawdza `Template.check_headings`. Nazwy sekcji i znaczniki linii
    są stałymi klasy; zmiana składni planu w `formaty/plan.md` wymaga zmiany tych stałych.
    """

    # Nazwy sekcji planu czytane po nazwie (muszą być takie same jak w `formaty/plan.md`)
    SUMMARY_SECTION = "Podsumowanie"
    FRAMEWORK_SECTION = "Framework"
    READING_ORDER_SECTION = "Kolejność czytania"
    FILES_SECTION = "Pliki"

    # Znaczniki linii planu: linie plików, część linii frameworka po nazwie i słowo oznaczające brak wartości
    HINT_MARKER = "Wskazówka:"
    KNOWLEDGE_MARKER = "Wiedza:"
    FRAMEWORK_KNOWLEDGE_MARKER = " - wiedza: "
    NO_VALUE = "brak"

    def __init__(
        self,
        template: _formats.Template,
        note_paths_lst: list[str],
        knowledge_paths_lst: list[str],
    ) -> None:
        # Wczytany szablon planu (do wycinania sekcji po nazwie)
        self.template = template

        # Ścieżki plików robota, które dostają notatkę, i ścieżki plików wiedzy ze spisu
        self.note_paths_lst = note_paths_lst
        self.knowledge_paths_lst = knowledge_paths_lst

    # --- Kontrola i odczyt ---

    def check(
        self,
        plan_text: str,
    ) -> list[str]:
        """Zwraca problemy treści planu: zła linia frameworka, ścieżki spoza mapy i spisu wiedzy, brakujące podsekcje i linie.

        Po co: kontrola dodatkowa dla `Generation.generate`; problemy trafiają do prośby o poprawę.
        Czyta: `note_paths_lst`, `knowledge_paths_lst`, `template`.
        """
        # Ten sam odczyt co przy tworzeniu planu; ważne są tu tylko zgłoszone problemy
        parsed_plan, problems_lst = self._parse(plan_text)

        return problems_lst

    def read(
        self,
        plan_text: str,
    ) -> _model.Plan:
        """Czyta plan z tekstu i zwraca go jako `Plan`; usterki są pomijane albo zastępowane pustymi wartościami (zgłasza je `check`).

        Po co: `Planner` dostaje plan jako dane, a kolejni agenci nie muszą znać składni planu.
        Czyta: `note_paths_lst`, `knowledge_paths_lst`, `template`.
        """
        # Ten sam odczyt co przy kontroli; ważny jest tu tylko plan
        parsed_plan, problems_lst = self._parse(plan_text)

        return parsed_plan

    # --- Odczyt planu ---

    def _parse(
        self,
        plan_text: str,
    ) -> tuple[_model.Plan, list[str]]:
        """Czyta wszystkie sekcje planu i zwraca parę: plan oraz problemy znalezione przy odczycie.

        Klucze `hints_dic` i `knowledge_paths_dic` ma każdy plik z notatką (brakujące dane to pusty tekst i pusta lista).
        """
        # Podsumowanie robota
        summary_text = self.template.cut_section(plan_text, self.SUMMARY_SECTION)

        # Framework, kolejność czytania i dane plików razem z problemami każdej sekcji
        framework_name, framework_path, framework_problems_lst = self._read_framework(plan_text)
        reading_order_lst, order_problems_lst = self._read_reading_order(plan_text)
        hints_dic, knowledge_paths_dic, files_problems_lst = self._read_files(plan_text)

        # Plan i wszystkie problemy w kolejności sekcji
        parsed_plan = _model.Plan(
            summary_text=summary_text,
            framework_name=framework_name,
            framework_knowledge_path=framework_path,
            reading_order_lst=reading_order_lst,
            hints_dic=hints_dic,
            knowledge_paths_dic=knowledge_paths_dic,
            plan_text=plan_text,
        )
        problems_lst = framework_problems_lst + order_problems_lst + files_problems_lst
        parsed_result = (parsed_plan, problems_lst)

        return parsed_result

    def _read_framework(
        self,
        plan_text: str,
    ) -> tuple[str, str, list[str]]:
        """Czyta sekcję `Framework` i zwraca nazwę frameworka, ścieżkę jego pliku wiedzy i problemy.

        Poprawna jest jedna linia `<nazwa> - wiedza: <ścieżka>` ze ścieżką ze spisu wiedzy albo samo słowo `brak`.
        Przy każdej usterce nazwa i ścieżka są puste, czyli robot jest traktowany jak bez frameworka.
        """
        # Niepuste linie sekcji
        section_text = self.template.cut_section(plan_text, self.FRAMEWORK_SECTION)
        section_lines_lst = self._find_text_lines(section_text)
        problems_lst = []
        framework_name = ""
        framework_path = ""

        # Sekcja bez linii nie mówi nic o frameworku
        if not section_lines_lst:
            problems_lst.append("Framework: brak linii - wpisz `<nazwa> - wiedza: <ścieżka>` albo słowo `brak`.")
            framework_result = (framework_name, framework_path, problems_lst)
            return framework_result

        # Ma być dokładnie jedna linia; do odczytu liczy się pierwsza
        framework_line = section_lines_lst[0]
        if len(section_lines_lst) > 1:
            problems_lst.append(f"Framework: ma być dokładnie jedna linia, jest {len(section_lines_lst)}.")

        # Słowo `brak` oznacza robota bez frameworka, a pozostałe linie muszą mieć nazwę i ścieżkę ze spisu wiedzy
        if framework_line.lower() == self.NO_VALUE:
            framework_result = (framework_name, framework_path, problems_lst)
            return framework_result

        # Podział linii na nazwę i ścieżkę pliku wiedzy
        if self.FRAMEWORK_KNOWLEDGE_MARKER not in framework_line:
            problems_lst.append(
                f"Framework: linia `{framework_line}` ma mieć postać `<nazwa> - wiedza: <ścieżka>` albo słowo `brak`."
            )
        else:
            name_text, path_text = framework_line.split(self.FRAMEWORK_KNOWLEDGE_MARKER, 1)
            name_text = name_text.strip()
            path_text = path_text.strip()

            # Ścieżka musi być na liście plików wiedzy; inaczej framework jest odrzucony razem z ścieżką
            if path_text in self.knowledge_paths_lst:
                framework_name = name_text
                framework_path = path_text
            else:
                problems_lst.append(f"Framework: plik wiedzy `{path_text}` nie istnieje w spisie plików wiedzy.")

        framework_result = (framework_name, framework_path, problems_lst)
        return framework_result

    def _read_reading_order(
        self,
        plan_text: str,
    ) -> tuple[list[str], list[str]]:
        """Czyta listę numerowaną z sekcji `Kolejność czytania` i zwraca ścieżki w tej kolejności oraz problemy.

        Na liście zostają tylko pliki z notatką, każdy raz; pliki, których model nie wymienił, są dopisane na końcu
        w kolejności mapy.
        """
        # Niepuste linie sekcji
        section_text = self.template.cut_section(plan_text, self.READING_ORDER_SECTION)
        section_lines_lst = self._find_text_lines(section_text)
        reading_order_lst = []
        problems_lst = []

        # Każda linia ma postać `N. `ścieżka``; ścieżka musi być plikiem z notatką i nie może się powtarzać
        order_pattern = r"\d+\.\s+`([^`]+)`"
        for section_line in section_lines_lst:
            # Ścieżka z linii albo pusty tekst, gdy linia ma inną postać
            line_match = re.fullmatch(order_pattern, section_line)
            listed_path = line_match.group(1) if line_match else ""

            # Zła linia, plik spoza listy, powtórzenie albo poprawna pozycja listy
            if line_match is None:
                problems_lst.append(f"Kolejność czytania: linia `{section_line}` ma mieć postać `N. `ścieżka``.")
            elif listed_path not in self.note_paths_lst:
                problems_lst.append(f"Kolejność czytania: plik `{listed_path}` nie jest na liście plików do notatek.")
            elif listed_path in reading_order_lst:
                problems_lst.append(f"Kolejność czytania: plik `{listed_path}` występuje dwa razy.")
            else:
                reading_order_lst.append(listed_path)

        # Pliki z notatką, których lista nie wymienia: zgłoszone i dopisane na końcu
        for note_path in self.note_paths_lst:
            if note_path not in reading_order_lst:
                problems_lst.append(f"Kolejność czytania: brak pliku `{note_path}`.")
                reading_order_lst.append(note_path)

        order_result = (reading_order_lst, problems_lst)
        return order_result

    def _read_files(
        self,
        plan_text: str,
    ) -> tuple[dict[str, str], dict[str, list[str]], list[str]]:
        """Czyta sekcję `Pliki` i zwraca słownik wskazówek, słownik ścieżek wiedzy (oba z kluczem dla każdego pliku z notatką) i problemy."""
        # Podsekcje plików z surowym tekstem wskazówki i linii wiedzy
        entries_dic, problems_lst = self._collect_file_entries(plan_text)
        hints_dic = {}
        knowledge_paths_dic = {}

        # Każdy plik z notatką dostaje wpis; brak podsekcji to pusta wskazówka i brak wiedzy
        for note_path in self.note_paths_lst:
            entry_dic = entries_dic.get(note_path)
            if entry_dic is None:
                problems_lst.append(f"Pliki: brak podsekcji `### {note_path}`.")
                hint_text = ""
                file_knowledge_lst = []
            else:
                hint_text, file_knowledge_lst, entry_problems_lst = self._read_file_entry(note_path, entry_dic)
                problems_lst += entry_problems_lst

            hints_dic[note_path] = hint_text
            knowledge_paths_dic[note_path] = file_knowledge_lst

        # Podsekcje, które nie dotyczą plików z notatką
        for entry_path in entries_dic:
            if entry_path not in self.note_paths_lst:
                problems_lst.append(f"Pliki: podsekcja `### {entry_path}` nie dotyczy pliku z listy do notatek.")

        files_result = (hints_dic, knowledge_paths_dic, problems_lst)
        return files_result

    def _collect_file_entries(
        self,
        plan_text: str,
    ) -> tuple[dict[str, dict], list[str]]:
        """Dzieli sekcję `Pliki` na podsekcje `### <ścieżka>` i zwraca słownik: ścieżka -> `hint_text` (wskazówka) i `knowledge_text` (tekst linii `Wiedza:` albo `None`).

        Wskazówka rozbita na kilka linii jest łączona spacjami. Druga podsekcja o tej samej ścieżce jest zgłoszona
        i pominięta razem ze swoimi liniami, tak samo tekst przed pierwszą podsekcją.
        """
        # Niepuste linie sekcji i stan odczytu: bieżąca podsekcja oraz linia, którą uzupełnia kolejny tekst
        section_text = self.template.cut_section(plan_text, self.FILES_SECTION)
        section_lines_lst = self._find_text_lines(section_text)
        entries_dic = {}
        problems_lst = []
        current_entry_dic = None
        current_field = None

        # Każda linia otwiera podsekcję albo należy do bieżącej (tekst bez bieżącej podsekcji jest pomijany)
        for section_line in section_lines_lst:
            # Nagłówek podsekcji: nowy wpis albo zgłoszenie powtórzenia
            if section_line.startswith("### "):
                entry_path = section_line[4:].strip()
                current_field = None

                # Powtórzona ścieżka zgłoszona i pominięta razem z liniami pod nią
                if entry_path in entries_dic:
                    problems_lst.append(f"Pliki: podsekcja `### {entry_path}` występuje dwa razy.")
                    current_entry_dic = None
                else:
                    current_entry_dic = {"hint_text": "", "knowledge_text": None}
                    entries_dic[entry_path] = current_entry_dic

            # Inna linia należy do bieżącej podsekcji
            elif current_entry_dic is not None:
                current_field = self._apply_entry_line(current_entry_dic, current_field, section_line)

        entries_result = (entries_dic, problems_lst)
        return entries_result

    def _apply_entry_line(
        self,
        entry_dic: dict,
        current_field: str | None,
        section_line: str,
    ) -> str | None:
        """Wpisuje linię do wpisu pliku (wskazówka, wiedza albo ciąg dalszy wskazówki) i zwraca nazwę pola, które uzupełnia kolejna linia."""
        # Linia wskazówki, linia wiedzy albo ciąg dalszy wskazówki
        if section_line.startswith(self.HINT_MARKER):
            entry_dic["hint_text"] = section_line[len(self.HINT_MARKER):].strip()
            next_field = "hint"
        elif section_line.startswith(self.KNOWLEDGE_MARKER):
            entry_dic["knowledge_text"] = section_line[len(self.KNOWLEDGE_MARKER):].strip()
            next_field = "knowledge"
        elif current_field == "hint":
            entry_dic["hint_text"] = (entry_dic["hint_text"] + " " + section_line).strip()
            next_field = "hint"
        else:
            next_field = current_field

        return next_field

    def _read_file_entry(
        self,
        note_path: str,
        entry_dic: dict,
    ) -> tuple[str, list[str], list[str]]:
        """Zwraca wskazówkę, listę plików wiedzy i problemy jednej podsekcji pliku; nieznane ścieżki wiedzy są pomijane."""
        # Wskazówka musi mieć treść
        hint_text = entry_dic["hint_text"]
        problems_lst = []
        if not hint_text:
            problems_lst.append(f"Pliki: `### {note_path}` nie ma linii `{self.HINT_MARKER}` z treścią.")

        # Linia wiedzy: słowo `brak` albo ścieżki oddzielone przecinkami, każda ze spisu wiedzy
        knowledge_text = entry_dic["knowledge_text"]
        file_knowledge_lst = []
        if not knowledge_text:
            problems_lst.append(
                f"Pliki: `### {note_path}` nie ma linii `{self.KNOWLEDGE_MARKER}` ze ścieżkami albo słowem `{self.NO_VALUE}`."
            )
        elif knowledge_text.lower() != self.NO_VALUE:
            # Każda ścieżka wiedzy musi być w spisie; powtórzenia są pomijane
            for knowledge_part in knowledge_text.split(","):
                knowledge_path = knowledge_part.strip()
                if knowledge_path not in self.knowledge_paths_lst:
                    problems_lst.append(
                        f"Pliki: `### {note_path}` - plik wiedzy `{knowledge_path}` nie istnieje w spisie plików wiedzy."
                    )
                elif knowledge_path not in file_knowledge_lst:
                    file_knowledge_lst.append(knowledge_path)

        entry_result = (hint_text, file_knowledge_lst, problems_lst)
        return entry_result

    # --- Wspólne ---

    def _find_text_lines(
        self,
        section_text: str,
    ) -> list[str]:
        """Zwraca niepuste linie tekstu sekcji, każdą bez spacji na brzegach."""
        # Linie bez spacji na brzegach, bez pustych
        stripped_lines_lst = [section_line.strip() for section_line in section_text.split("\n")]
        text_lines_lst = [stripped_line for stripped_line in stripped_lines_lst if stripped_line]

        return text_lines_lst


# --- Planner ---

class Planner:
    """Pisze plan robota jednym wywołaniem modelu: podsumowanie, framework, kolejność czytania, wskazówki i wiedza dla plików.

    Po co: autorzy notatek i indeks dostają z planu to, czego sam kod nie wie - jaki framework ma robot, od czego
    zacząć czytanie i które pliki wiedzy pasują do którego pliku. Plan trafia też do `notatki/_robocze/plan.md`,
    żeby człowiek mógł ocenić go przed kosztowną analizą plików.

    Uwaga: to feature z `run()`. Model dostaje mapę bez kodu, treść plików zależności (zamaskowaną, z limitem
    `analysis.max_file_size_kb`) i spis plików wiedzy; `Generation` sprawdza nagłówki i treść planu (`PlanCheck`)
    i prosi o poprawki. Usterki planu, które zostały po poprawkach, nie zatrzymują przebiegu: plan jest czytany
    tolerancyjnie, a usterki są w `problems_lst`. Gdy planu nie ma wcale (błąd modelu po wyczerpaniu ponowień),
    run kończy się `PlannerError`. Bez plików do notatek model nie jest wołany. Atrybutów (poza wynikiem `run()`
    i `problems_lst` po jego zakończeniu) nie czytamy z zewnątrz.
    """

    # Linie nagłówka planu pisane przez kod (muszą być takie same jak w `formaty/plan.md`): tytuł i data
    TITLE_TEMPLATE = "# Plan: <robot>"
    GENERATED_TEMPLATE = "Wygenerowano: <data>"

    def __init__(
        self,
        context: _context.RunContext,
        project_map: _model.ProjectMap,
    ) -> None:
        # Wspólne obiekty przebiegu i mapa projektu ze skanu
        self.context = context
        self.project_map = project_map

        # Nazwa agenta w configu, w logu i w katalogu `prompts/`
        self.agent_name = "planner"

        # Szablon planu, ścieżki plików z notatką i plików wiedzy oraz kontrola planu
        self.template = None
        self.note_paths_lst = []
        self.knowledge_paths_lst = []
        self.plan_check = None

        # Dane do promptu, odpowiedź modelu i usterki, które w niej zostały po poprawkach
        self.prompt_data_dic = None
        self.generated_text = None
        self.problems_lst = []

        # Plan odczytany z odpowiedzi i ścieżka zapisanego pliku
        self.plan = None
        self.plan_path = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> _model.Plan:
        """Pisze i zapisuje plan robota i zwraca go jako `Plan`; po zakończeniu usterki planu są w `problems_lst`.

        Kolejność: szablon planu, ścieżki plików i wiedzy z kontrolą planu, dane do promptu, wywołanie modelu,
        odczyt planu, zapis `notatki/_robocze/plan.md`, linia w logu.
        """
        self._load_template()
        self._create_plan_check()
        self._build_prompt_data()
        self._generate_plan()
        self._read_plan()
        self._save_plan()
        self._write_plan_log()

        planned = self.plan
        return planned

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_template(
        self,
    ) -> None:
        """Wczytuje szablon planu `formaty/plan.md`; zły szablon kończy się `FormatError`.

        Wypełnia: `template`. Czyta: `context`.
        """
        # Szablon planu z katalogu formatów z configu
        template_path = os.path.join(self.context.config.formats_dir, "plan.md")
        self.template = _formats.Template(template_path)
        self.template.load()

    def _create_plan_check(
        self,
    ) -> None:
        """Zbiera ścieżki plików z notatką i plików wiedzy i tworzy kontrolę planu.

        Wypełnia: `note_paths_lst`, `knowledge_paths_lst`, `plan_check`. Czyta: `project_map`, `context`, `template`.
        """
        # Pliki robota z notatką i pliki wiedzy ze spisu (bez `index.md`)
        self.note_paths_lst = [source_file.relative_path for source_file in self.project_map.note_files_lst]
        self.knowledge_paths_lst = self.context.knowledge.list_file_paths()

        # Kontrola planu względem tych ścieżek
        self.plan_check = PlanCheck(self.template, self.note_paths_lst, self.knowledge_paths_lst)

    def _build_prompt_data(
        self,
    ) -> None:
        """Składa dane dla `prompts/planner/user.md`: mapę bez kodu, treść plików zależności, spis plików wiedzy i szablon planu.

        Wypełnia: `prompt_data_dic`. Czyta: `project_map`, `knowledge_paths_lst`, `template`.
        """
        # Części mapy projektu i zależności
        entrypoints_lst = self._describe_entrypoints()
        note_files_lst = self._describe_note_files()
        other_files_lst = self._describe_other_files()
        dependencies_lst = self._describe_dependencies()

        # Dane promptu; nazwy kluczy to zmienne szablonu `user.md`
        self.prompt_data_dic = {
            "robot": self.project_map.project_name,
            "technologia": self.project_map.technology_name,
            "punkty_wejscia": entrypoints_lst,
            "pliki": note_files_lst,
            "pozostale": other_files_lst,
            "zaleznosci": dependencies_lst,
            "pliki_wiedzy": self.knowledge_paths_lst,
            "szablon": self.template.for_prompt(),
        }

    def _describe_entrypoints(
        self,
    ) -> list[dict]:
        """Zwraca punkty wejścia robota jako słowniki ze ścieżką pliku i powodem."""
        # Punkt wejścia to plik i opis, dlaczego od niego zaczyna się robot
        entrypoints_lst = [
            {"plik": entrypoint.relative_path, "powod": entrypoint.reason}
            for entrypoint in self.project_map.entrypoints_lst
        ]

        return entrypoints_lst

    def _describe_note_files(
        self,
    ) -> list[dict]:
        """Zwraca pliki do notatek jako słowniki: ścieżka, rola, liczba linii i nazwy jednostek kodu (bez treści plików)."""
        # Każdy plik z notatką z nazwami jego jednostek
        note_files_lst = []
        for source_file in self.project_map.note_files_lst:
            unit_names_lst = [unit.unit_name for unit in source_file.units_lst]
            note_file_dic = {
                "sciezka": source_file.relative_path,
                "rola": source_file.role,
                "linie": source_file.line_count,
                "jednostki": unit_names_lst,
            }
            note_files_lst.append(note_file_dic)

        return note_files_lst

    def _describe_other_files(
        self,
    ) -> list[dict]:
        """Zwraca pozostałe pliki projektu (bez notatki, w tym sekrety jako same metadane) jako słowniki ze ścieżką i rolą."""
        # Pliki mapy, które nie dostaną notatki
        other_files_lst = []
        for source_file in self.project_map.files_lst:
            if source_file.relative_path not in self.note_paths_lst:
                other_file_dic = {"sciezka": source_file.relative_path, "rola": source_file.role}
                other_files_lst.append(other_file_dic)

        return other_files_lst

    def _describe_dependencies(
        self,
    ) -> list[dict]:
        """Zwraca pliki zależności jako słowniki ze ścieżką i treścią (zamaskowaną albo z adnotacją, dlaczego jej nie ma)."""
        # Pliki o roli `zależności` z treścią do rozpoznania frameworka po nazwach pakietów
        dependencies_lst = []
        for source_file in self.project_map.files_lst:
            if source_file.role == "zależności":
                dependency_text = self._read_dependency_text(source_file)
                dependency_dic = {"sciezka": source_file.relative_path, "tresc": dependency_text}
                dependencies_lst.append(dependency_dic)

        return dependencies_lst

    def _read_dependency_text(
        self,
        source_file: _model.SourceFile,
    ) -> str:
        """Zwraca treść pliku zależności po zamaskowaniu sekretów albo adnotację, gdy plik jest większy niż limit lub nieczytelny.

        Limit to `analysis.max_file_size_kb` z configu, liczony od rozmiaru pliku w systemie plików.
        """
        # Plik większy niż limit nie trafia do modelu
        size_limit_bytes = self.context.config.max_file_size_kb * 1024
        if source_file.size_bytes > size_limit_bytes:
            size_kb = source_file.size_bytes // 1024
            limit_kb = self.context.config.max_file_size_kb
            dependency_text = f"(treść pominięta: plik ma {size_kb} KB, a limit to {limit_kb} KB)"
            return dependency_text

        # Odczyt pliku i maskowanie sekretów; nieczytelny plik zastępuje adnotacja
        try:
            dependency_path = _tools.safe_join(self.project_map.project_root, source_file.relative_path)
            file_text = _tools.read_text_safe(dependency_path)
        except (OSError, ValueError):
            dependency_text = "(treść pominięta: nie udało się odczytać pliku)"
            return dependency_text

        dependency_text = _tools.mask_secrets(file_text, self.context.config.secret_values_lst)
        return dependency_text

    def _generate_plan(
        self,
    ) -> None:
        """Woła model plannera przez `Generation` z kontrolą planu; bez plików do notatek model nie jest wołany.

        Błąd modelu po wyczerpaniu ponowień kończy się `PlannerError` (bez planu dalsze etapy nie mają sensu).
        Wypełnia: `generated_text`, `problems_lst`. Czyta: `context`, `prompt_data_dic`, `template`, `plan_check`.
        """
        # Bez plików do notatek nie ma czego planować
        if not self.note_paths_lst:
            self.context.run_log.write(self.agent_name, "brak plików do notatek - plan nie jest pisany")
            self.generated_text = ""
            self.problems_lst = []
            return

        # Rola pliku nie ma znaczenia dla planu, a kontrola planu to jedyna kontrola dodatkowa
        file_role = ""
        extra_checks_lst = [self.plan_check]

        # Wywołanie modelu; błąd modelu zamieniamy na błąd planisty z wyjaśnieniem skutku
        try:
            self.generated_text, self.problems_lst = self.context.generation.generate(
                self.agent_name,
                self.prompt_data_dic,
                self.template,
                file_role,
                extra_checks_lst,
                "plan robota",
            )
        except _llm.LlmError as llm_error:
            raise PlannerError(
                f"Plan robota nie powstał ({llm_error}). Przebieg zatrzymany przed analizą plików, "
                f"bo bez planu notatki miałyby fałszywe braki wiedzy."
            ) from llm_error

    def _read_plan(
        self,
    ) -> None:
        """Czyta plan z odpowiedzi modelu (tolerancyjnie: usterki są w `problems_lst`, nie tutaj).

        Wypełnia: `plan`. Czyta: `generated_text`, `plan_check`.
        """
        # Odczyt sekcji planu do klasy wymiany
        self.plan = self.plan_check.read(self.generated_text)

    def _save_plan(
        self,
    ) -> None:
        """Zapisuje plan w `notatki/_robocze/plan.md` z nagłówkiem pisanym przez kod i ustawia ten pełny tekst w planie.

        Wypełnia: `plan_path`, `plan.plan_text`. Czyta: `project_map`, `generated_text`, `context`.
        """
        # Nagłówek: tytuł z nazwą robota i dzień wygenerowania, a pod nim sekcje od modelu
        title_line = self.TITLE_TEMPLATE.replace("<robot>", self.project_map.project_name)
        generated_line = self.GENERATED_TEMPLATE.replace("<data>", datetime.date.today().isoformat())
        full_text = title_line + "\n\n" + generated_line + "\n\n" + self.generated_text.strip() + "\n"

        # Zapis w katalogu wyników i pełny tekst jako treść planu
        plan_relative_path = "notatki/_robocze/plan.md"
        self.plan_path = self.context.output.write_text(plan_relative_path, full_text)
        self.plan.plan_text = full_text

    def _write_plan_log(
        self,
    ) -> None:
        """Zapisuje w logu pod nazwą agenta linię ze ścieżką zapisanego planu.

        Czyta: `plan_path`, `context`.
        """
        # Linia z miejscem pliku planu
        self.context.run_log.write(self.agent_name, f"plan zapisany: {self.plan_path}")
