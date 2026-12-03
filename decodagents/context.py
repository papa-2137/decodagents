"""Kontekst przebiegu: zależności wspólne dla wszystkich węzłów grafu.

Istnieje, żeby stan grafu został chudy (reguła 13 w `AGENTS.md`): config, baza wiedzy,
katalog wyników, log i zużycie modeli nie płyną przez stan, tylko są wstrzykiwane do
każdego węzła przez `Runtime[RunContext]`.
Warstwa: graf.
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from langchain_core.language_models.chat_models import BaseChatModel

import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.progress as _progress


@dataclass
class RunContext:
    """Zależności przebiegu: config, baza wiedzy, katalog wyników, log, zużycie modeli, tryb.

    Po co: węzeł (i czysta funkcja agenta) dostaje wszystko, czego potrzebuje, jednym
    obiektem - bez zmiennych globalnych i bez przekazywania przez stan.

    Uwaga: katalogi promptów i formatów są w `config.paths`. Klienta modelu tworzy
    `make_model(config, agent)` w chwili wywołania (domyślnie `llm.model_for_agent`; testy
    podstawiają udawany model), więc kontekst nie trzyma modeli. `usage` (agent → zużycie)
    wypełniają wywołania modeli; analitycy działają równolegle, więc zmiany wspólnych
    danych (zużycie) idą pod `lock`. Tryby: `only_scan` (`--tylko-skan`) i `from_notes`
    (`--od-notatek`).
    """

    config: _model.Config
    knowledge: list[_model.KnowledgeFile]
    output_dir: str
    run_log: _progress.RunLog
    usage: dict[str, _model.UsageStats] = field(default_factory=dict)
    only_scan: bool = False
    from_notes: bool = False
    make_model: Callable[[_model.Config, str], BaseChatModel] = _llm.model_for_agent
    lock: threading.Lock = field(default_factory=threading.Lock)
