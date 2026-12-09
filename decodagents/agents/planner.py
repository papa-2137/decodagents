"""Planista: jedno wywołanie modelu po skanie daje podsumowanie robota, framework i pliki wiedzy przydatne w całym robocie.

Istnieje, bo autor notatki widzi jeden plik, a planista całą mapę projektu: podsumowanie trafi do indeksu
i promptów autorów notatek, framework do ich promptów, a wskazane pliki wiedzy autor notatki dostanie
poza wiedzą ogólną. Plan jest jeden na robota, a nie na plik: model nie układa wskazówek ani kolejności
czytania (tę liczy skaner). Planista nie czyta kodu robota - dostaje mapę (ścieżki, role, jednostki, punkty
wejścia), treść plików zależności (po zamaskowaniu sekretów, z limitem rozmiaru) i spis plików wiedzy.
Warstwa: agenci, węzeł `planner` grafu; plik wyników `notatki/_robocze/plan.md` służy też jako diagnostyka.
"""

import datetime
import os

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
    """Czyta plan robota z odpowiedzi modelu i sprawdza jego linie względem spisu plików wiedzy.

    Po co: jedno miejsce zna składnię planu (linię `Framework` i listę z sekcji `Wiedza`). `Generation` używa go
    jako kontroli dodatkowej (`check`), a `Planner` do odczytu planu (`read`), więc plan sprawdzony i plan
    odczytany nigdy się nie rozjadą.

    Uwaga: to klasa usługowa z dwiema metodami publicznymi, więc nie ma `run()`. Odczyt jest tolerancyjny:
    zła linia frameworka znaczy „bez frameworka”, a ścieżkę wiedzy spoza spisu pomija - każdą z tych usterek
    zgłasza `check`. Nagłówki sekcji sprawdza `Template.check_headings`. Nazwy sekcji i znaczniki linii są
    stałymi klasy; zmiana składni planu w `formaty/plan.md` wymaga zmiany tych stałych.
    """

    # Nazwy sekcji planu czytane po nazwie (muszą być takie same jak w `formaty/plan.md`)
    SUMMARY_SECTION = "Podsumowanie"
    FRAMEWORK_SECTION = "Framework"
    KNOWLEDGE_SECTION = "Wiedza"

    # Część linii frameworka po nazwie i słowo oznaczające brak wartości
    FRAMEWORK_KNOWLEDGE_MARKER = " - wiedza: "
    NO_VALUE = "brak"

    def __init__(
        self,
        template: _formats.Template,
        knowledge_paths_lst: list[str],
    ) -> None:
        # Wczytany szablon planu (do wycinania sekcji po nazwie) i ścieżki plików wiedzy ze spisu
        self.template = template
        self.knowledge_paths_lst = knowledge_paths_lst

    # --- Kontrola i odczyt ---

    def check(
        self,
        plan_text: str,
    ) -> list[str]:
        """Zwraca problemy treści planu: zła linia frameworka i ścieżki wiedzy spoza spisu.

        Po co: kontrola dodatkowa dla `Generation.generate`; problemy trafiają do prośby o poprawę.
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
        """
        # Ten sam odczyt co przy kontroli; ważny jest tu tylko plan
        parsed_plan, problems_lst = self._parse(plan_text)

        return parsed_plan

    def _parse(
        self,
        plan_text: str,
    ) -> tuple[_model.Plan, list[str]]:
        """Czyta podsumowanie, framework i listę wiedzy i zwraca parę: plan oraz problemy znalezione przy odczycie.

        Linia frameworka ma postać `<nazwa> - wiedza: <ścieżka ze spisu>` albo `brak`; przy usterce robot jest
        traktowany jak bez frameworka. Lista wiedzy ma w każdej linii jedną ścieżkę ze spisu (z punktorem i apostrofami
        albo bez) albo słowo `brak`; plik frameworka jest dopisywany na jej początku.
        """
        # Podsumowanie i linia frameworka rozbita na nazwę i ścieżkę pliku wiedzy
        summary_text = self.template.cut_section(plan_text, self.SUMMARY_SECTION)
        framework_text = self.template.cut_section(plan_text, self.FRAMEWORK_SECTION)
        framework_name, marker_text, framework_path = framework_text.partition(self.FRAMEWORK_KNOWLEDGE_MARKER)
        problems_lst = []

        # Słowo `brak` oznacza robota bez frameworka, a każda inna linia musi wskazywać plik wiedzy ze spisu
        if framework_text.lower() == self.NO_VALUE:
            framework_name, framework_path = "", ""
        elif framework_path.strip() not in self.knowledge_paths_lst:
            problems_lst.append(f"Framework: linia `{framework_text}` ma mieć postać `<nazwa> - wiedza: <ścieżka ze spisu>` albo słowo `brak`.")
            framework_name, framework_path = "", ""

        # Plik frameworka jest pierwszy na liście wiedzy robota
        knowledge_paths_lst = [framework_path.strip()] if framework_path else []

        # Każda linia sekcji Wiedza to jedna ścieżka ze spisu (bez punktora i apostrofów) albo słowo `brak`
        knowledge_text = self.template.cut_section(plan_text, self.KNOWLEDGE_SECTION)
        for knowledge_line in knowledge_text.split("\n"):
            knowledge_path = knowledge_line.strip().lstrip("-* ").strip("` ")

            # Ścieżka spoza spisu jest zgłoszona i pominięta, powtórzenie pominięte po cichu
            if knowledge_path and knowledge_path.lower() != self.NO_VALUE and knowledge_path not in self.knowledge_paths_lst:
                problems_lst.append(f"Wiedza: plik `{knowledge_path}` nie istnieje w spisie plików wiedzy.")
            elif knowledge_path in self.knowledge_paths_lst and knowledge_path not in knowledge_paths_lst:
                knowledge_paths_lst.append(knowledge_path)

        # Plan i wszystkie problemy
        parsed_plan = _model.Plan(
            summary_text=summary_text,
            framework_name=framework_name.strip(),
            framework_knowledge_path=framework_path.strip(),
            knowledge_paths_lst=knowledge_paths_lst,
            plan_text=plan_text,
        )
        parsed_result = (parsed_plan, problems_lst)

        return parsed_result


# --- Planner ---

class Planner:
    """Pisze plan robota jednym wywołaniem modelu: podsumowanie, framework i pliki wiedzy przydatne w całym robocie.

    Po co: autorzy notatek i indeks dostają z planu to, czego sam kod nie wie - jaki framework ma robot i które
    pliki wiedzy pasują do jego plików. Plan trafia też do `notatki/_robocze/plan.md`, żeby człowiek mógł
    ocenić go przed kosztowną analizą plików.

    Uwaga: to feature z `run()`. Model dostaje mapę bez kodu, treść plików zależności (zamaskowaną, z limitem
    `analysis.max_file_size_kb`) i spis plików wiedzy; `Generation` sprawdza nagłówki i treść planu (`PlanCheck`)
    i prosi o poprawki. Usterki planu, które zostały po poprawkach, nie zatrzymują przebiegu: plan jest czytany
    tolerancyjnie, a usterki są w `problems_lst`. Gdy planu nie ma wcale (błąd modelu po wyczerpaniu ponowień),
    run kończy się `PlannerError`. Bez plików do notatek model nie jest wołany. Plik zależności, którego
    nie da się odczytać, kończy `run()` błędem odczytu (nie jest pomijany). Atrybutów (poza wynikiem `run()`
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

        # Szablon planu i kontrola planu (powstają po wczytaniu szablonu)
        self.template = None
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

        Kolejność: szablon planu i kontrola planu, dane do promptu, wywołanie modelu, odczyt i zapis
        `notatki/_robocze/plan.md`, linia w logu.
        """
        self._load_template()
        self._build_prompt_data()
        self._generate_plan()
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
        """Wczytuje szablon planu `formaty/plan.md` i tworzy kontrolę planu ze spisem plików wiedzy; zły szablon kończy się `FormatError`.

        Wypełnia: `template`, `plan_check`. Czyta: `context`.
        """
        # Szablon planu z katalogu formatów z configu
        template_path = os.path.join(self.context.config.formats_dir, "plan.md")
        self.template = _formats.Template(template_path)
        self.template.load()

        # Kontrola planu względem plików wiedzy ze spisu (bez `index.md`)
        knowledge_paths_lst = self.context.knowledge.list_file_paths()
        self.plan_check = PlanCheck(self.template, knowledge_paths_lst)

    def _build_prompt_data(
        self,
    ) -> None:
        """Składa dane dla `prompts/planner/user.md`: mapę bez kodu, treść plików zależności, spis plików wiedzy i szablon planu.

        Pliki i punkty wejścia trafiają do promptu jako obiekty mapy (szablon czyta ich pola), bez treści plików.
        Wypełnia: `prompt_data_dic`. Czyta: `project_map`, `plan_check`, `template`.
        """
        # Dane promptu; nazwy kluczy to zmienne szablonu `user.md`
        dependencies_lst = self._describe_dependencies()
        self.prompt_data_dic = {
            "robot": self.project_map.project_name,
            "technologia": self.project_map.technology_name,
            "punkty_wejscia": self.project_map.entrypoints_lst,
            "pliki": self.project_map.files_lst,
            "zaleznosci": dependencies_lst,
            "pliki_wiedzy": self.plan_check.knowledge_paths_lst,
            "szablon": self.template.for_prompt(),
        }

    def _describe_dependencies(
        self,
    ) -> list[dict]:
        """Zwraca pliki zależności jako słowniki ze ścieżką i treścią (zamaskowaną albo z adnotacją, że plik przekracza limit rozmiaru).

        Limit to `analysis.max_file_size_kb` z configu, liczony od rozmiaru pliku w systemie plików.
        Plik, którego nie da się odczytać, zgłasza `OSError` (nie jest pomijany).
        """
        # Limit rozmiaru pliku zależności i wynik
        limit_kb = self.context.config.max_file_size_kb
        dependencies_lst = []

        # Pliki o roli `zależności` z treścią do rozpoznania frameworka po nazwach pakietów
        for source_file in self.project_map.files_lst:
            # Pliki o innej roli nie są zależnościami
            if source_file.role != "zależności":
                continue

            # Plik większy niż limit nie trafia do modelu, pozostałe są czytane i maskowane
            if source_file.size_bytes > limit_kb * 1024:
                dependency_text = f"(treść pominięta: plik ma {source_file.size_bytes // 1024} KB, a limit to {limit_kb} KB)"
            else:
                dependency_path = _tools.safe_join(self.project_map.project_root, source_file.relative_path)
                file_text = _tools.read_text_safe(dependency_path)
                dependency_text = _tools.mask_secrets(file_text, self.context.config.secret_values_lst)

            dependency_dic = {"sciezka": source_file.relative_path, "tresc": dependency_text}
            dependencies_lst.append(dependency_dic)

        return dependencies_lst

    def _generate_plan(
        self,
    ) -> None:
        """Woła model plannera przez `Generation` z kontrolą planu; bez plików do notatek model nie jest wołany.

        Błąd modelu po wyczerpaniu ponowień kończy się `PlannerError` (bez planu dalsze etapy nie mają sensu).
        Wypełnia: `generated_text`, `problems_lst`. Czyta: `context`, `prompt_data_dic`, `template`, `plan_check`.
        """
        # Bez plików do notatek nie ma czego planować
        if not self.project_map.note_files_lst:
            self.context.run_log.write(self.agent_name, "brak plików do notatek - plan nie jest pisany")
            self.generated_text = ""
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

    def _save_plan(
        self,
    ) -> None:
        """Czyta plan z odpowiedzi modelu i zapisuje go w `notatki/_robocze/plan.md` z nagłówkiem pisanym przez kod.

        Odczyt jest tolerancyjny (usterki są w `problems_lst`). Pełny tekst z nagłówkiem trafia do `plan.plan_text`.
        Wypełnia: `plan`, `plan_path`. Czyta: `project_map`, `generated_text`, `plan_check`, `context`.
        """
        # Plan odczytany z odpowiedzi do klasy wymiany
        self.plan = self.plan_check.read(self.generated_text)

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
