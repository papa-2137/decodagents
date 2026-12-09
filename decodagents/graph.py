"""Graf przebiegu (LangGraph): węzły etapów programu spięte w kolejności, w jakiej pracują.

Istnieje, żeby cała kolejność etapów (skan, planista, notatki, przebiegi, pytania, indeks) była
widoczna w jednym miejscu, a każdy etap był osobnym węzłem, który czyta wspólny stan i dopisuje do niego
swój wynik. Węzły: `scan`, `planner`, `file_note` (jedna kopia na plik), `flows`, `examiner` (jedna kopia na plik z notatką)
i `index` (indeks, pytania kontrolne i raporty zbiorcze).
Warstwa: program; wołany przez `DecodagentsRun`.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

import decodagents.agents.examiner as _examiner
import decodagents.agents.file_note as _file_note
import decodagents.agents.flow_writer as _flow_writer
import decodagents.agents.index_writer as _index_writer
import decodagents.agents.planner as _planner
import decodagents.context as _context
import decodagents.model as _model
import decodagents.scanner as _scanner
import decodagents.state as _state


# --- RunGraph ---

class RunGraph:
    """Buduje graf przebiegu i uruchamia go na robocie.

    Po co: jedno miejsce zna węzły grafu i połączenia między nimi; `DecodagentsRun` tylko podaje katalog robota
    i dostaje stan końcowy.

    Uwaga: to feature z `run()`. Graf jest budowany przy każdym `run()` od nowa. Wyjątek zgłoszony w węźle
    (także `KeyboardInterrupt`) wychodzi z `run()` bez zmian - obsługuje go `DecodagentsRun`. Węzły dostają
    obiekty wspólne przez `RunContext`, a nie przez stan, bo stan przenosi tylko dane robota.
    """

    def __init__(
        self,
        context: _context.RunContext,
    ) -> None:
        # Wspólne obiekty przebiegu dla węzłów grafu
        self.context = context

        # Graf gotowy do uruchomienia i stan zwrócony po jego przejściu
        self.compiled_graph = None
        self.final_state = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
        project_root: str,
    ) -> _state.RunState:
        """Buduje graf, uruchamia go na robocie z katalogu `project_root` i zwraca stan końcowy (zapisane w nim pola węzłów).

        Stan końcowy ma `project_root`, `project_map` (po węźle `scan`), `plan` (po węźle `planner`), `notes_lst`
        z jednym `NoteResult` na plik do notatek (po węzłach `file_note`) i problemy w `problems_lst`.
        """
        self._build_graph()
        self._invoke_graph(project_root)

        graph_state = self.final_state
        return graph_state

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _build_graph(
        self,
    ) -> None:
        """Składa graf: `scan` i `planner` jeden po drugim, potem węzły `file_note` (po jednym na plik), potem `flows`, potem węzły `examiner` (po jednym na plik z notatką), potem `index`, i kompiluje go do uruchomienia.

        Wypełnia: `compiled_graph`. Po `planner` krawędź warunkowa zwraca jedno `Send` na plik, więc LangGraph uruchamia
        `file_note` tyle razy, ile jest plików do notatek (równolegle, do `llm.max_concurrency` naraz); gdy plików nie ma,
        graf kończy się na `planner` (bez indeksu). `flows` rusza po zakończeniu wszystkich `file_note`; po `flows` krawędź warunkowa zwraca jedno `Send` na plik z notatką, a `index` rusza po wszystkich `examiner`; gdy żaden plik nie ma notatki z tekstem, krawędź prowadzi prosto do `index`.
        """
        # Graf ze wspólnym stanem przebiegu (start -> scan -> planner -> file_note x N -> flows -> examiner x N -> index -> koniec).
        state_graph = StateGraph(_state.RunState)
        state_graph.add_node("scan", self._scan_node)
        state_graph.add_node("planner", self._planner_node)
        state_graph.add_node("file_note", self._file_note_node)
        state_graph.add_node("flows", self._flows_node)
        state_graph.add_node("examiner", self._examiner_node)
        state_graph.add_node("index", self._index_node)
        state_graph.add_edge(START, "scan")
        state_graph.add_edge("scan", "planner")
        state_graph.add_conditional_edges("planner", self._send_file_notes, ["file_note"])
        state_graph.add_edge("file_note", "flows")
        state_graph.add_conditional_edges("flows", self._send_examiners, ["examiner", "index"])
        state_graph.add_edge("examiner", "index")
        state_graph.add_edge("index", END)

        # Kompilacja daje obiekt, który można uruchomić.
        self.compiled_graph = state_graph.compile()

    def _invoke_graph(
        self,
        project_root: str,
    ) -> None:
        """Uruchamia graf ze stanem początkowym zawierającym katalog robota i zapisuje stan końcowy.

        Wypełnia: `final_state`. Czyta: `compiled_graph`.
        """
        # Stan początkowy to katalog robota; reszta pól powstaje w węzłach. Limit równoległości z configu obejmuje węzły `file_note`.
        initial_state = {"project_root": project_root}
        invoke_config_dic = {"max_concurrency": self.context.config.max_concurrency}
        self.final_state = self.compiled_graph.invoke(initial_state, config=invoke_config_dic)

    def _scan_node(
        self,
        graph_state: _state.RunState,
    ) -> dict:
        """Węzeł `scan`: skanuje robota bez modelu i zwraca mapę projektu do zapisania w stanie.

        Czas skanu jest mierzony w logu jako etap `scan`. Katalog wyników robota skaner pomija.
        """
        # Katalog robota ze stanu i skaner z katalogiem wyników do pominięcia.
        project_root = graph_state["project_root"]
        project_scanner = _scanner.ProjectScanner(self.context.config, project_root, self.context.output.output_dir)

        # Skanowanie w etapie `scan` (linie początku i końca z czasem w logu).
        with self.context.run_log.measure_stage("scan"):
            project_map = project_scanner.run()

        # Węzeł zwraca tylko pola stanu, które zmienia.
        scan_update_dic = {"project_map": project_map}
        return scan_update_dic

    def _planner_node(
        self,
        graph_state: _state.RunState,
    ) -> dict:
        """Węzeł `planner`: pisze plan robota z mapy projektu i zwraca plan oraz usterki planu do zapisania w stanie.

        Czas jest mierzony w logu jako etap `planner`. Usterki, które zostały po poprawkach formy, trafiają do
        `problems_lst` z prefiksem `[planner]`; brak planu (błąd modelu) kończy węzeł `PlannerError`.
        """
        # Mapa projektu ze stanu i planista z wspólnym kontekstem przebiegu.
        project_map = graph_state["project_map"]
        project_planner = _planner.Planner(self.context, project_map)

        # Pisanie planu w etapie `planner` (linie początku i końca z czasem w logu).
        with self.context.run_log.measure_stage("planner"):
            project_plan = project_planner.run()

        # Usterki planu z prefiksem węzła, żeby było widać, skąd pochodzą.
        planner_problems_lst = [f"[planner] {problem_text}" for problem_text in project_planner.problems_lst]

        # Węzeł zwraca tylko pola stanu, które zmienia.
        planner_update_dic = {"plan": project_plan, "problems_lst": planner_problems_lst}
        return planner_update_dic

    def _send_file_notes(
        self,
        graph_state: _state.RunState,
    ) -> list[Send]:
        """Krawędź po `planner`: zwraca jedno `Send` na plik do notatek, w kolejności czytania, z danymi dla jednego węzła `file_note`.

        `Send` to polecenie „uruchom ten węzeł z tymi danymi”: każde z nich daje osobne uruchomienie `file_note`, które dostaje
        tylko swoje dane (plik, mapę i plan), a nie cały stan.
        """
        # Pliki do notatek po ścieżce, mapa i plan robota ze stanu
        project_map = graph_state["project_map"]
        project_plan = graph_state["plan"]
        source_files_dic = {source_file.relative_path: source_file for source_file in project_map.note_files_lst}

        # Jedno polecenie na plik w kolejności czytania
        sends_lst = []
        for note_path in project_map.reading_order_lst:
            file_input_dic = {"source_file": source_files_dic[note_path], "project_map": project_map, "plan": project_plan}
            sends_lst.append(Send("file_note", file_input_dic))

        return sends_lst

    def _file_note_node(
        self,
        file_input_dic: dict,
    ) -> dict:
        """Węzeł `file_note`: pisze notatkę jednego pliku i zwraca ją do dopisania do `notes_lst`; awaria pliku nie przerywa przebiegu.

        Wyjątek z `FileNote` (model, wiedza, zapis) daje `NoteResult` z `error_text`, linię błędu w logu (traceback tylko w pliku)
        i wpis w `problems_lst`; `KeyboardInterrupt` nie jest łapany.
        """
        # Agent dla jednego pliku z wspólnym kontekstem przebiegu
        source_file = file_input_dic["source_file"]
        file_note = _file_note.FileNote(self.context, file_input_dic["project_map"], file_input_dic["plan"], source_file)

        # Notatka pliku; awaria zamienia się w wynik z błędem, żeby reszta plików szła dalej
        file_problems_lst = []
        try:
            note_result = file_note.run()
        except Exception as raised_error:
            self.context.run_log.write_error(file_note.agent_name, raised_error)
            error_text = f"{type(raised_error).__name__}: {raised_error}"
            note_result = _model.NoteResult(source_file.relative_path, error_text=error_text)
            file_problems_lst.append(f"[{file_note.agent_name}] {source_file.relative_path}: {error_text}")

        # Węzeł zwraca tylko pola stanu, które zmienia.
        note_update_dic = {"notes_lst": [note_result], "problems_lst": file_problems_lst}
        return note_update_dic

    def _flows_node(
        self,
        graph_state: _state.RunState,
    ) -> dict:
        """Węzeł `flows`: pisze przebiegi robota z notatek zebranych w `notes_lst` i zwraca ich usterki do dopisania do `problems_lst`.

        Czas jest mierzony w logu jako etap `flows`. Bez notatek z tekstem `FlowWriter` kończy pracę wpisem w logu (graf zostaje liniowy).
        """
        # Przebiegi z notatek; błąd jednego przebiegu `FlowWriter` łapie sam
        flow_writer = _flow_writer.FlowWriter(self.context, graph_state["project_map"], graph_state["plan"], graph_state["notes_lst"])
        with self.context.run_log.measure_stage("flows"):
            flow_writer.run()

        flows_update_dic = {"problems_lst": flow_writer.problems_lst}
        return flows_update_dic

    def _send_examiners(
        self,
        graph_state: _state.RunState,
    ) -> list[Send] | list[str]:
        """Krawędź po `flows`: zwraca jedno `Send` na plik, który ma notatkę z tekstem, z danymi dla jednego węzła `examiner`.

        Gdy żaden plik nie ma notatki z tekstem (np. wszystkie zawiodły), zwraca `["index"]`: indeks z sekcją `Pokrycie` powstaje
        mimo to, a wyniki bez notatek mają wyjaśnienie, dlaczego ich nie ma.
        """
        # Pliki z notatką z tekstem (plik pominięty albo z błędem pytań nie dostaje)
        project_map = graph_state["project_map"]
        note_paths_lst = [note_result.relative_path for note_result in graph_state["notes_lst"] if note_result.note_text]
        sends_lst = [Send("examiner", {"source_file": source_file, "project_map": project_map}) for source_file in project_map.note_files_lst if source_file.relative_path in note_paths_lst]

        return sends_lst or ["index"]

    def _examiner_node(
        self,
        file_input_dic: dict,
    ) -> dict:
        """Węzeł `examiner`: układa pytania kontrolne jednego pliku i zwraca parę (ścieżka, pytania) do `questions_lst`; awaria pliku nie przerywa przebiegu.

        Błędy łapie sam `Examiner` (linia w logu, wpis w `problems_lst`); plik bez pytań nie trafia do `questions_lst`.
        """
        # Pytania jednego pliku
        source_file = file_input_dic["source_file"]
        examiner = _examiner.Examiner(self.context, file_input_dic["project_map"], source_file)
        questions_text = examiner.run()

        # Para ścieżka-pytania tylko dla pliku, który dostał pytania
        questions_lst = [(source_file.relative_path, questions_text)] if questions_text else []
        examiner_update_dic = {"questions_lst": questions_lst, "problems_lst": examiner.problems_lst}

        return examiner_update_dic

    def _index_node(
        self,
        graph_state: _state.RunState,
    ) -> dict:
        """Węzeł `index`: zapisuje `pytania_kontrolne.md`, raporty zbiorcze i `index.md` z wyników zebranych w stanie.

        Węzeł nic nie dopisuje do stanu (pliki idą na dysk), więc zwraca pusty słownik. Czas jest mierzony w logu jako etap `index`.
        """
        # Indeks i pliki zbiorcze ze wszystkich wyników; bez pytań (żaden egzaminator nie zwrócił części) lista jest pusta
        index_writer = _index_writer.IndexWriter(self.context, graph_state["project_map"], graph_state["plan"], graph_state["notes_lst"], graph_state.get("questions_lst", []))
        with self.context.run_log.measure_stage("index"):
            index_writer.run()

        return {}
