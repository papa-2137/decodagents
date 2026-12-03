"""Kontekst przebiegu: zależności wspólne dla wszystkich węzłów grafu.

Istnieje, żeby stan grafu został chudy (reguła 13 w `AGENTS.md`): config, baza wiedzy,
katalog wyników, log i zużycie modeli nie płyną przez stan, tylko są wstrzykiwane do
każdego węzła przez `Runtime[RunContext]`.
Warstwa: graf.
"""

from dataclasses import dataclass, field

import decodagents.model as _model
import decodagents.progress as _progress


@dataclass
class RunContext:
    """Zależności przebiegu: config, baza wiedzy, katalog wyników, log, zużycie modeli, tryb.

    Po co: węzeł (i czysta funkcja agenta) dostaje wszystko, czego potrzebuje, jednym
    obiektem - bez zmiennych globalnych i bez przekazywania przez stan.

    Uwaga: katalogi promptów i formatów są w `config.paths`; klienta modelu agent tworzy
    przez `llm.model_for_agent(config, agent)` w chwili wywołania (krok 31), więc kontekst
    nie trzyma modeli. `usage` (agent → zużycie) wypełniają wywołania modeli.
    """

    config: _model.Config
    knowledge: list[_model.KnowledgeFile]
    output_dir: str
    run_log: _progress.RunLog
    usage: dict[str, _model.UsageStats] = field(default_factory=dict)
    only_scan: bool = False
