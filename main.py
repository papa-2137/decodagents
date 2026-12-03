"""Punkt wejścia decodagents uruchamiany z PowerShella.

Istnieje jako spis treści programu: argumenty → config → baza wiedzy → katalog wyników → log →
graf przebiegu (skan i mapa, dalej agenci) → zużycie modeli i podsumowanie. Błędy użytkownika (zły katalog projektu, zły config,
zły plik wiedzy albo szablon, obcy katalog wyników) pokazuje czytelnym komunikatem, bez tracebacku; traceback
nieoczekiwanego błędu trafia do `_robocze/run_log.txt`.
Warstwa: program - jedyne miejsce, które składa moduły rdzenia w całość.

Uruchomienie (z dowolnego katalogu):
    python main.py --project <katalog robota> [--wyniki <katalog>] [--config <plik>] [--tylko-skan]
"""

import argparse
import os
import sys

import decodagents.config as _config
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.graph as _graph
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.notes_reader as _notes_reader
import decodagents.output as _output
import decodagents.progress as _progress


# --- Błędy ---

class _StartError(Exception):
    """Błąd argumentów wykryty przed startem przebiegu."""


# --- Argumenty ---

def _parse_args(
    argv: list[str] | None,
) -> argparse.Namespace:
    """Odczytuje argumenty wiersza poleceń."""
    repo_dir = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="decodagents - notatki Markdown o robocie RPA na podstawie jego kodu.",
    )
    parser.add_argument("--project", required=True, help="katalog główny analizowanego robota")
    parser.add_argument(
        "--config",
        default=os.path.join(repo_dir, "config.yaml"),
        help="plik konfiguracyjny (domyślnie config.yaml obok main.py)",
    )
    parser.add_argument("--wyniki", help="katalog wyników (domyślnie <project>/decodagents_notes)")
    parser.add_argument("--tylko-skan", action="store_true", help="zakończ po skanie: tylko _robocze/mapa.md, bez wywołań modelu")
    parser.add_argument("--od-notatek", action="store_true", help="zacznij od notatek i planu z poprzedniego przebiegu (bez plannera, analizy i recenzji)")
    args = parser.parse_args(argv)
    return args


def _resolve_project(
    path: str,
) -> str:
    """Zwraca ścieżkę bezwzględną katalogu projektu; brak katalogu daje `_StartError`."""
    project = os.path.abspath(path)
    if not os.path.isdir(project):
        raise _StartError(f"Nie znaleziono katalogu projektu: {project}")
    return project


def _check_modes(
    args: argparse.Namespace,
    output_path: str,
) -> list[str]:
    """Sprawdza tryby i zwraca ścieżki katalogu wyników, które czyszczenie ma zostawić.

    Rzuca `_StartError` przy dwóch trybach naraz albo przy `--od-notatek` bez notatek
    z poprzedniego przebiegu (wtedy niczego nie kasujemy).
    """
    if args.tylko_skan and args.od_notatek:
        raise _StartError("Wybierz jeden tryb: --tylko-skan albo --od-notatek.")
    if not args.od_notatek:
        return []
    notes_dir = os.path.join(output_path, _notes_reader.NOTES_DIR)
    if not os.path.isdir(notes_dir):
        raise _StartError(f"Tryb --od-notatek: brak notatek z poprzedniego przebiegu ({notes_dir}). Uruchom najpierw pełny przebieg.")
    keep = [_notes_reader.NOTES_DIR, _notes_reader.PLAN_FILE]
    return keep


def _output_path(
    project: str,
    wyniki: str | None,
) -> str:
    """Zwraca ścieżkę katalogu wyników: z `--wyniki` albo `decodagents_notes` w projekcie."""
    if wyniki:
        path = os.path.abspath(wyniki)
    else:
        path = os.path.join(project, "decodagents_notes")
    return path


# --- Przebieg ---

def _run(
    run_log: _progress.RunLog,
    project: str,
    output_dir: str,
    config_path: str,
    config: _model.Config,
    knowledge: list[_model.KnowledgeFile],
    usage: dict[str, _model.UsageStats],
    only_scan: bool,
    from_notes: bool,
) -> None:
    """Zapisuje parametry przebiegu i spis bazy wiedzy, uruchamia graf (skan, plan, notatki) i linię podsumowania notatek.

    Uwaga: `usage` (agent → zużycie modelu) wypełniają agenci od kroku 30; tu jest tylko przekazywane.
    Przy `only_scan` przebieg kończy się po mapie, bez wywołań modelu; przy `from_notes`
    notatki i plan są wczytywane z poprzedniego przebiegu.
    """
    with run_log.stage("main"):
        run_log.write("main", f"projekt: {project}")
        run_log.write("main", f"config: {config_path}")
        run_log.write("main", f"wyniki: {output_dir}")
        agents = ", ".join(f"{agent}={profile}" for agent, profile in config.llm.agents.items())
        run_log.write("main", f"agenci: {agents}")
        files = ", ".join(f"{item.name} ({item.kind}, {item.source})" for item in knowledge)
        run_log.write("main", f"wiedza: {len(knowledge)} plików: {files}")
        ctx = _context.RunContext(
            config=config, knowledge=knowledge, output_dir=output_dir, run_log=run_log, usage=usage, only_scan=only_scan, from_notes=from_notes,
        )
        final_state = _graph.run_graph(project, ctx)
        notes = list(final_state.get("notes", {}).values())
        if notes:
            failed = [outcome.path for outcome in notes if outcome.error]
            with_problems = [outcome.path for outcome in notes if outcome.problems]
            run_log.write(
                "main",
                f"notatki: {len(notes) - len(failed)}/{len(notes)}, z problemami formy: {', '.join(with_problems) or 'brak'}, "
                f"bez notatki: {', '.join(failed) or 'brak'}",
            )
        if notes and not from_notes:
            reviewed = [outcome for outcome in notes if outcome.reviews]
            run_log.write(
                "main",
                f"recenzje: {sum(outcome.reviews for outcome in notes)} (plików: {len(reviewed)}), poprawki: {sum(outcome.fixes for outcome in notes)}, "
                f"z uwagami po ostatniej recenzji: {', '.join(outcome.path for outcome in notes if outcome.remarks) or 'brak'}, "
                f"bez recenzji (po kawałkach): {', '.join(outcome.path for outcome in notes if outcome.chunked) or 'brak'}",
            )
        if only_scan:
            run_log.write("main", "tryb --tylko-skan: koniec po mapie projektu")
        if from_notes:
            run_log.write("main", "tryb --od-notatek: notatki i plan z poprzedniego przebiegu, bez plannera, analizy i recenzji")


def _run_safely(
    run_log: _progress.RunLog,
    project: str,
    output_dir: str,
    config_path: str,
    config: _model.Config,
    knowledge: list[_model.KnowledgeFile],
    usage: dict[str, _model.UsageStats],
    only_scan: bool,
    from_notes: bool,
) -> int:
    """Wykonuje przebieg i zamienia jego wynik na kod wyjścia; błąd trafia do logu."""
    try:
        _run(run_log, project, output_dir, config_path, config, knowledge, usage, only_scan, from_notes)
    except KeyboardInterrupt:
        run_log.write("main", "przerwano (Ctrl+C)")
        exit_code = 130
    except Exception as error:
        run_log.error("main", error)
        run_log.write("main", f"szczegóły w logu: {run_log.path}")
        exit_code = 1
    else:
        run_log.write("main", f"gotowe - wyniki: {output_dir}")
        exit_code = 0
    return exit_code


def _write_usage(
    run_log: _progress.RunLog,
    output_dir: str,
    config: _model.Config,
    usage: dict[str, _model.UsageStats],
) -> None:
    """Zapisuje `_robocze/zuzycie.md` i linię podsumowania zużycia w logu."""
    _output.write_text(output_dir, "_robocze/zuzycie.md", _progress.usage_markdown(usage, config.pricing))
    run_log.write("main", _progress.usage_total_line(usage, config.pricing))


# --- Wyświetlanie ---

def _show_error(
    message: str,
) -> None:
    """Wypisuje błąd startu jedną linią na ekran błędów."""
    print(f"BŁĄD: {message}", file=sys.stderr, flush=True)


# --- Program ---

def main(
    argv: list[str] | None = None,
) -> int:
    """Uruchamia decodagents i zwraca kod wyjścia (0 - sukces, 1 - błąd, 130 - przerwane).

    Po co: spis treści programu - kolejne kroki po kolei, bez szczegółów.
    """
    args = _parse_args(argv)
    try:
        project = _resolve_project(args.project)
        output_path = _output_path(project, args.wyniki)
        keep = _check_modes(args, output_path)
        config_path = os.path.abspath(args.config)
        config = _config.load_config(config_path)
        knowledge = _knowledge.load_knowledge(
            config.paths.knowledge, os.path.join(config.team.dir, "wiedza"), config.paths.formats,
        )
        output_dir = _output.prepare_output_dir(output_path, keep)
    except (_StartError, _config.ConfigError, _formats.FormatError, _knowledge.KnowledgeError, _output.OutputError) as error:
        _show_error(str(error))
        return 1
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"))
    usage: dict[str, _model.UsageStats] = {}
    exit_code = _run_safely(run_log, project, output_dir, config_path, config, knowledge, usage, args.tylko_skan, args.od_notatek)
    _write_usage(run_log, output_dir, config, usage)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
