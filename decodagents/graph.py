"""Graf przebiegu (LangGraph): węzły etapów programu spięte w kolejności, w jakiej pracują.

Istnieje, żeby cała kolejność etapów (skan, planista, notatki, przebiegi, przekroje, pytania, indeks) była
widoczna w jednym miejscu, a każdy etap był osobnym węzłem, który czyta wspólny stan i dopisuje do niego
swój wynik. Na razie graf ma jeden węzeł, `scan`; kolejne dochodzą z kolejnymi etapami programu.
Warstwa: program; wołany przez `DecodagentsRun`.
"""

from langgraph.graph import END, START, StateGraph

import decodagents.context as _context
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

        Stan końcowy ma `project_root` i `project_map` (po węźle `scan`); kolejne etapy dopiszą swoje pola.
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
        """Składa graf: węzeł `scan` między startem a końcem i kompiluje go do uruchomienia.

        Wypełnia: `compiled_graph`.
        """
        # Graf ze wspólnym stanem przebiegu i jedynym węzłem `scan` (start -> scan -> koniec).
        state_graph = StateGraph(_state.RunState)
        state_graph.add_node("scan", self._scan_node)
        state_graph.add_edge(START, "scan")
        state_graph.add_edge("scan", END)

        # Kompilacja daje obiekt, który można uruchomić.
        self.compiled_graph = state_graph.compile()

    def _invoke_graph(
        self,
        project_root: str,
    ) -> None:
        """Uruchamia graf ze stanem początkowym zawierającym katalog robota i zapisuje stan końcowy.

        Wypełnia: `final_state`. Czyta: `compiled_graph`.
        """
        # Stan początkowy to katalog robota; reszta pól powstaje w węzłach.
        initial_state = {"project_root": project_root}
        self.final_state = self.compiled_graph.invoke(initial_state)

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
