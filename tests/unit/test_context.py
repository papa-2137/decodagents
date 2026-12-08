"""Testy `decodagents/context.py`: wspólne obiekty agentów tworzone na starcie przebiegu."""

import os

import pytest

import decodagents.config as _config
import decodagents.context as _context
import decodagents.generate as _generate
import decodagents.knowledge as _knowledge
import decodagents.llm as _llm
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.prompts as _prompts


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


# --- Pomocniki ---

def make_context(
    tmp_path,
) -> _context.RunContext:
    """Tworzy `RunContext` z configiem repozytorium, logiem bez ekranu i katalogiem wyników w `tmp_path` (bez wywołania `run()`)."""
    # Config repozytorium, katalog wyników robota w katalogu tymczasowym i log, który nie pisze na ekran.
    config = _config.Config(REPO_CONFIG)
    config.run()
    output = _output.OutputDir(str(tmp_path))
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)
    run_context = _context.RunContext(config, run_log, output)

    return run_context


# --- Tworzenie obiektów ---

def test_run_creates_shared_objects_from_config(
    tmp_path,
) -> None:
    """Po `run()` kontekst ma bazę wiedzy z treścią `index.md`, klienta modeli, budowniczego promptów i `Generation` z limitem z configu."""
    # Przed `run()` kontekst nie ma żadnego z obiektów.
    run_context = make_context(tmp_path)
    assert run_context.knowledge is None
    assert run_context.generation is None

    # Tworzenie obiektów.
    run_context.run()

    # Typy obiektów i ich powiązania: `Generation` używa tego samego klienta i budowniczego, a prompty dostają wiedzę ogólną.
    assert isinstance(run_context.knowledge, _knowledge.KnowledgeBase)
    assert isinstance(run_context.model_client, _llm.ModelClient)
    assert isinstance(run_context.prompt_builder, _prompts.PromptBuilder)
    assert isinstance(run_context.generation, _generate.Generation)
    assert run_context.knowledge_index_text.strip() != ""
    assert run_context.prompt_builder.knowledge_index_text == run_context.knowledge_index_text
    assert run_context.generation.model_client is run_context.model_client
    assert run_context.generation.prompt_builder is run_context.prompt_builder
    assert run_context.generation.form_fix_attempts == run_context.config.form_fix_attempts


def test_run_refuses_knowledge_dir_without_index(
    tmp_path,
) -> None:
    """Katalog wiedzy bez `index.md` kończy się `KnowledgeError`, zanim powstaną pozostałe obiekty."""
    # Kontekst ze wskazaniem pustego katalogu jako katalogu wiedzy.
    run_context = make_context(tmp_path)
    empty_knowledge_dir = os.path.join(str(tmp_path), "pusta_wiedza")
    os.makedirs(empty_knowledge_dir)
    run_context.config.knowledge_dir = empty_knowledge_dir

    # Tworzenie obiektów musi zgłosić błąd wiedzy, a klient modeli nie powstaje.
    with pytest.raises(_knowledge.KnowledgeError):
        run_context.run()

    assert run_context.model_client is None
