"""Wspólne obiekty jednego przebiegu: config, log, katalog wyników, wiedza, klient modeli, budowniczy promptów i `Generation`.

Istnieje, żeby agenci nie składali sobie nawzajem swoich zależności: każdy węzeł grafu dostaje jeden obiekt
`RunContext` i bierze z niego to, czego potrzebuje. Obiekty powstają raz na start przebiegu, więc błąd
(np. brak `wiedza/index.md`) zatrzymuje program, zanim padnie pierwsze wywołanie modelu.
Warstwa: program; składa moduły rdzenia (`knowledge`, `llm`, `prompts`, `generate`) dla agentów.
"""

import decodagents.config as _config
import decodagents.generate as _generate
import decodagents.knowledge as _knowledge
import decodagents.llm as _llm
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.prompts as _prompts


# --- RunContext ---

class RunContext:
    """Zbiera obiekty wspólne dla wszystkich węzłów grafu jednego przebiegu.

    Po co: jedno miejsce decyduje, jak powstają klient modeli, budowniczy promptów i `Generation` z ustawień
    z configu, więc agenci tylko z nich korzystają.

    Uwaga: to feature z `run()`, ale (jak `Config`) jego wynikiem są atrybuty obiektu: po `run()` mają wartości
    `knowledge`, `knowledge_index_text`, `model_client`, `prompt_builder` i `generation`. Konstruktor niczego
    nie czyta z dysku. Po `run()` obiekty tylko się czyta, a każdy z nich jest bezpieczny dla wątków, więc
    jeden kontekst mogą współdzielić węzły pracujące równolegle. Brak katalogu wiedzy albo `index.md` kończy
    się `KnowledgeError`.
    """

    def __init__(
        self,
        config: _config.Config,
        run_log: _progress.RunLog,
        output: _output.OutputDir,
    ) -> None:
        # Obiekty gotowe przed utworzeniem kontekstu: ustawienia, log przebiegu i katalog wyników robota
        self.config = config
        self.run_log = run_log
        self.output = output

        # Baza wiedzy zespołu i treść jej `index.md` (wiedza ogólna dla każdego agenta)
        self.knowledge = None
        self.knowledge_index_text = None

        # Klient modeli, budowniczy promptów i wywołanie modelu z kontrolą formy
        self.model_client = None
        self.prompt_builder = None
        self.generation = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Tworzy obiekty wspólne dla agentów i zapisuje je w atrybutach kontekstu.

        Kolejność wynika z zależności: baza wiedzy (jej `index.md` trafia do promptów), klient modeli,
        budowniczy promptów, `Generation`.
        """
        self._create_knowledge()
        self._create_model_client()
        self._create_prompt_builder()
        self._create_generation()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _create_knowledge(
        self,
    ) -> None:
        """Tworzy bazę wiedzy z katalogu z configu i wczytuje jej `index.md`; brak katalogu lub pliku to `KnowledgeError`.

        Wypełnia: `knowledge`, `knowledge_index_text`. Czyta: `config`.
        """
        # Baza wiedzy i treść jej pliku `index.md`.
        self.knowledge = _knowledge.KnowledgeBase(self.config.knowledge_dir)
        self.knowledge_index_text = self.knowledge.read_index()

    def _create_model_client(
        self,
    ) -> None:
        """Tworzy klienta modeli; klienci poszczególnych profili powstają przy pierwszym użyciu.

        Wypełnia: `model_client`. Czyta: `config`, `run_log`.
        """
        # Klient modeli zapisujący zużycie tokenów w logu przebiegu.
        self.model_client = _llm.ModelClient(self.config, self.run_log)

    def _create_prompt_builder(
        self,
    ) -> None:
        """Tworzy budowniczego promptów z katalogu `prompts/` i wiedzy ogólnej z `wiedza/index.md`.

        Wypełnia: `prompt_builder`. Czyta: `config`, `knowledge_index_text`.
        """
        # Budowniczy promptów z wiedzą ogólną wstawianą do każdego promptu.
        self.prompt_builder = _prompts.PromptBuilder(self.config.prompts_dir, self.knowledge_index_text)

    def _create_generation(
        self,
    ) -> None:
        """Tworzy `Generation`: wywołanie modelu z kontrolą formy i limitem poprawek z configu.

        Wypełnia: `generation`. Czyta: `config`, `model_client`, `prompt_builder`, `run_log`.
        """
        # Wywołanie modelu z kontrolą formy; limit poprawek to `llm.form_fix_attempts` z configu.
        self.generation = _generate.Generation(
            self.model_client,
            self.prompt_builder,
            self.run_log,
            self.config.form_fix_attempts,
        )
