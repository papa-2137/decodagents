"""Przebieg programu od startu do końca: sprawdzenie robota, config, katalog wyników, log, graf przebiegu i podsumowanie.

Istnieje jako spis treści programu: `main.py` tylko przekazuje ścieżkę robota, a cała kolejność kroków jest tutaj.
Błędy użytkownika (zły katalog robota, błąd w configu, obcy katalog wyników) są pokazywane jedną czytelną linią
bez tracebacku; traceback nieoczekiwanego błędu trafia do `notatki/_robocze/run_log.txt`.
Warstwa: program - jedyne miejsce, które składa moduły rdzenia w całość.
"""

import collections
import os
import sys

import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.output as _output
import decodagents.progress as _progress


# --- Błąd ---

class RunError(Exception):
    """Błąd użytkownika wykryty przed startem przebiegu (np. zły katalog robota), z komunikatem dla niego.

    Po co: pozwala zatrzymać program czytelną linią na ekranie, bez tracebacku.
    """


# --- DecodagentsRun ---

class DecodagentsRun:
    """Przebieg programu na jednym robocie: od sprawdzenia katalogu robota do podsumowania skanu i zużycia modeli.

    Po co: jedno miejsce, które zna kolejność kroków programu i decyduje, co zrobić z błędem: błąd użytkownika
    kończy program jedną linią na ekranie, a nieoczekiwany błąd zostawia traceback w logu.

    Uwaga: parametr `config_path` jest opcjonalny. Domyślnie program czyta `config.yaml` leżący obok `main.py`;
    inna ścieżka jest potrzebna tylko w testach. Atrybutów (poza wynikiem `run()`) nie czytamy z zewnątrz.
    """

    def __init__(
        self,
        project_path: str,
        config_path: str | None = None,
    ) -> None:
        # Katalog analizowanego robota (ścieżka bezwzględna)
        self.project_path = os.path.abspath(project_path)

        # Plik configu: podany albo domyślny `config.yaml` w katalogu głównym repozytorium (obok `main.py`)
        repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.config_path = config_path or os.path.join(repo_dir, "config.yaml")

        # Obiekty tworzone w trakcie przebiegu: ustawienia, katalog wyników, log i wspólne obiekty agentów
        self.config = None
        self.output = None
        self.run_log = None
        self.context = None

        # Stan końcowy grafu przebiegu (pola zapisane przez węzły); bez niego, gdy przebieg się nie udał
        self.graph_state = None

        # Kod wyjścia programu: 0 - sukces, 1 - błąd, 130 - przerwanie z klawiatury (Ctrl+C)
        self.exit_code = 0

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> int:
        """Uruchamia program na robocie i zwraca kod wyjścia: 0 - sukces, 1 - błąd, 130 - przerwanie (Ctrl+C).

        Po kolei sprawdza katalog robota, wczytuje config i przygotowuje katalog wyników (razem z kopią
        `starting_prompt.md` dla przyszłego modelu). Błąd użytkownika na tym etapie (zły katalog robota,
        błąd w configu, obcy katalog wyników, brak szablonu `starting_prompt.md`) kończy program jedną linią
        komunikatu na ekranie błędów i kodem 1, zanim powstanie log. Potem otwiera log, wykonuje przebieg
        (parametry, wspólne obiekty agentów, graf) i zapisuje podsumowanie skanu oraz zużycia modeli; błąd
        w trakcie przebiegu (także brak rozpoznanej technologii robota) trafia do logu z tracebackiem.
        """
        # Sprawdzenia i przygotowania, po których błąd użytkownika kończy program, zanim powstanie log.
        try:
            self._check_project()
            self._load_config()
            self._prepare_output()
        except (RunError, _config.ConfigError, _output.OutputError) as start_error:
            # Komunikat na ekranie błędów i zakończenie programu z kodem błędu.
            self._show_start_error(start_error)
            start_error_exit_code = self.exit_code
            return start_error_exit_code

        # Log, przebieg programu i podsumowania.
        self._open_log()
        self._execute()
        self._write_scan_summary()
        self._write_plan_summary()
        self._write_summary()

        exit_code = self.exit_code
        return exit_code

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _check_project(
        self,
    ) -> None:
        """Sprawdza, czy ścieżka podana jako katalog robota istnieje i jest katalogiem; gdy nie, zgłasza `RunError`.

        Czyta: `project_path`.
        """
        # Katalog robota musi istnieć i być katalogiem.
        if not os.path.isdir(self.project_path):
            raise RunError(f"Nie znaleziono katalogu robota: {self.project_path}")

    def _load_config(
        self,
    ) -> None:
        """Wczytuje i sprawdza plik `config.yaml`; błąd w configu kończy się `ConfigError` z opisem miejsca błędu.

        Wypełnia: `config`. Czyta: `config_path`.
        """
        # Wczytanie pliku configu i sprawdzenie wszystkich jego wartości.
        self.config = _config.Config(self.config_path)
        self.config.run()

    def _prepare_output(
        self,
    ) -> None:
        """Przygotowuje katalog wyników w katalogu robota i kopiuje do niego `starting_prompt.md`.

        Obcy katalog wyników kończy się `OutputError`, niczego nie kasując; brak szablonu `starting_prompt.md`
        też jest `OutputError`, ale zgłaszany już po przygotowaniu katalogu (notatki z poprzedniego przebiegu
        są wtedy usunięte - brak szablonu to usterka repozytorium, nie robota).
        Wypełnia: `output`. Czyta: `project_path`, `config`.
        """
        # Utworzenie lub wyczyszczenie katalogu wyników, ze znacznikiem i sprawdzeniem prawa zapisu.
        self.output = _output.OutputDir(self.project_path)
        self.output.prepare()

        # Kopia instrukcji dla przyszłego modelu z szablonu w repozytorium na górę katalogu wyników.
        starting_prompt_template_path = os.path.join(self.config.formats_dir, "starting_prompt.md")
        self.output.copy_starting_prompt(starting_prompt_template_path)

    def _show_start_error(
        self,
        start_error: Exception,
    ) -> None:
        """Pokazuje błąd startu jedną linią na ekranie błędów (bez tracebacku) i ustawia kod wyjścia 1.

        Zmienia: `exit_code`.
        """
        # Jedna linia z komunikatem błędu na ekranie błędów.
        print(f"BŁĄD: {start_error}", file=sys.stderr, flush=True)

        # Kod wyjścia oznaczający błąd.
        self.exit_code = 1

    def _open_log(
        self,
    ) -> None:
        """Otwiera log przebiegu w katalogu wyników (linie na ekranie i w `notatki/_robocze/run_log.txt`).

        Wypełnia: `run_log`. Czyta: `output`.
        """
        # Log zapisuje w katalogu wyników, który właśnie został przygotowany.
        self.run_log = _progress.RunLog(self.output.output_dir)

    def _execute(
        self,
    ) -> None:
        """Wykonuje przebieg w etapie `main` (parametry, wspólne obiekty, graf) i zamienia przerwanie albo błąd na wpis w logu i kod wyjścia.

        Ctrl+C kończy przebieg kodem 130 i jedną linią w logu. Błąd (nieoczekiwany albo opisowy, np. brak rozpoznanej
        technologii robota) trafia do logu z tracebackiem, na ekranie jest jedna linia z komunikatem i wskazaniem
        pliku logu, a kod wyjścia to 1.
        Zmienia: `exit_code`. Czyta: `run_log`.
        """
        # Przebieg w etapie `main` (zapisuje start i koniec z czasem); wyjątek wychodzący z etapu jest obsługiwany niżej.
        try:
            with self.run_log.measure_stage("main"):
                self._write_parameters()
                self._create_context()
                self._run_graph()
        except KeyboardInterrupt:
            # Przerwanie z klawiatury: jedna linia w logu i kod wyjścia 130.
            self.run_log.write("main", "przerwano (Ctrl+C)")
            self.exit_code = 130
        except Exception as unexpected_error:
            # Nieoczekiwany błąd: linia z komunikatem i traceback w logu, na ekranie wskazanie pliku logu.
            self.run_log.write_error("main", unexpected_error)
            self.run_log.write("main", f"szczegóły w logu: {self.run_log.log_file_path}")
            self.exit_code = 1

    def _write_parameters(
        self,
    ) -> None:
        """Zapisuje w logu parametry przebiegu: robota, config, katalog wyników, przypisanie agentów i technologie.

        Czyta: `project_path`, `config`, `output`, `run_log`.
        """
        # Katalog robota, plik configu i katalog wyników.
        self.run_log.write("main", f"robot: {self.project_path}")
        self.run_log.write("main", f"config: {self.config.config_path}")
        self.run_log.write("main", f"wyniki: {self.output.output_dir}")

        # Przypisanie agentów do profili modeli i włączone technologie.
        agents_text = ", ".join(f"{agent_name}={profile_name}" for agent_name, profile_name in self.config.llm_agents_dic.items())
        technologies_text = ", ".join(self.config.technologies_lst)
        self.run_log.write("main", f"agenci: {agents_text}")
        self.run_log.write("main", f"technologie: {technologies_text}")

    def _create_context(
        self,
    ) -> None:
        """Tworzy wspólne obiekty agentów (wiedza, klient modeli, prompty, `Generation`); brak `wiedza/index.md` kończy się `KnowledgeError`.

        Wypełnia: `context`. Czyta: `config`, `run_log`, `output`.
        """
        # Kontekst przebiegu z gotowymi obiektami wspólnymi.
        self.context = _context.RunContext(self.config, self.run_log, self.output)
        self.context.run()

    def _run_graph(
        self,
    ) -> None:
        """Buduje graf przebiegu i uruchamia go na robocie; stan końcowy zapisuje w `graph_state`.

        Wypełnia: `graph_state`. Czyta: `context`, `project_path`.
        """
        # Graf przebiegu uruchomiony na katalogu robota.
        run_graph = _graph.RunGraph(self.context)
        self.graph_state = run_graph.run(self.project_path)

    def _write_scan_summary(
        self,
    ) -> None:
        """Zapisuje w logu podsumowanie skanu: technologię, liczbę plików według ról, punkty wejścia, sekrety i puste pliki.

        Bez wyniku skanu (przebieg przerwany albo zakończony błędem przed końcem skanu) nic nie zapisuje.
        Czyta: `graph_state`, `run_log`.
        """
        # Bez stanu końcowego grafu albo bez mapy projektu nie ma czego podsumować.
        if self.graph_state is None or "project_map" not in self.graph_state:
            return

        # Mapa projektu ze stanu i liczba plików każdej roli (role w kolejności alfabetycznej).
        project_map = self.graph_state["project_map"]
        role_counts = collections.Counter(source_file.role for source_file in project_map.files_lst)
        role_counts_text = ", ".join(f"{role_name} {role_count}" for role_name, role_count in sorted(role_counts.items()))

        # Punkty wejścia, pominięte sekrety i puste pliki zapisane słowami; brak oznaczamy słowem „brak”.
        entrypoint_texts_lst = [f"{entrypoint.relative_path} ({entrypoint.reason})" for entrypoint in project_map.entrypoints_lst]
        entrypoints_text = "; ".join(entrypoint_texts_lst) or "brak"
        secrets_text = ", ".join(project_map.secret_paths_lst) or "brak"
        empty_files_text = ", ".join(project_map.empty_paths_lst) or "brak"

        # Linie podsumowania skanu.
        files_count = len(project_map.files_lst)
        note_files_count = len(project_map.note_files_lst)
        self.run_log.write("main", f"technologia robota: {project_map.technology_name}")
        self.run_log.write("main", f"pliki: {files_count} ({role_counts_text})")
        self.run_log.write("main", f"pliki do notatek: {note_files_count}")
        self.run_log.write("main", f"punkty wejścia: {entrypoints_text}")
        self.run_log.write("main", f"pominięte sekrety: {secrets_text}")
        self.run_log.write("main", f"puste pliki: {empty_files_text}")

    def _write_plan_summary(
        self,
    ) -> None:
        """Zapisuje w logu podsumowanie planu: framework robota, liczbę plików z wskazówką i z przypisaną wiedzą oraz liczbę usterek.

        Bez planu w stanie końcowym (przebieg przerwany albo zakończony błędem przed końcem planisty) nic nie zapisuje.
        Czyta: `graph_state`, `run_log`.
        """
        # Bez stanu końcowego grafu albo bez planu nie ma czego podsumować.
        if self.graph_state is None or "plan" not in self.graph_state:
            return

        # Plan ze stanu i usterki zgłoszone do tej pory (na tym etapie pochodzą tylko od planisty).
        project_plan = self.graph_state["plan"]
        problems_lst = self.graph_state.get("problems_lst", [])

        # Framework słowami: nazwa z plikiem wiedzy albo „brak”.
        if project_plan.framework_name:
            framework_text = f"{project_plan.framework_name} (wiedza: {project_plan.framework_knowledge_path})"
        else:
            framework_text = "brak"

        # Liczba plików z niepustą wskazówką i z co najmniej jednym plikiem wiedzy, na tle wszystkich plików planu.
        planned_files_count = len(project_plan.hints_dic)
        hinted_files_count = sum(1 for hint_text in project_plan.hints_dic.values() if hint_text)
        knowledge_files_count = sum(1 for knowledge_paths_lst in project_plan.knowledge_paths_dic.values() if knowledge_paths_lst)

        # Linie podsumowania planu.
        self.run_log.write("main", f"framework: {framework_text}")
        self.run_log.write(
            "main",
            f"plan: wskazówki {hinted_files_count}/{planned_files_count}, "
            f"pliki z wiedzą {knowledge_files_count}/{planned_files_count}, usterki {len(problems_lst)}",
        )

    def _write_summary(
        self,
    ) -> None:
        """Zapisuje podsumowanie przebiegu: tabelę zużycia modeli, linię z sumą i (po sukcesie) miejsce wyników.

        Czyta: `run_log`, `output`, `exit_code`.
        """
        # Tabela zużycia modeli w `zuzycie.md` i linia z sumą w logu.
        self.run_log.write_usage()

        # Po sukcesie ostatnia linia wskazuje, gdzie są wyniki.
        if self.exit_code == 0:
            self.run_log.write("main", f"gotowe - wyniki: {self.output.output_dir}")
