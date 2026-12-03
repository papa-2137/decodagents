"""Punkt wejścia decodagents uruchamiany z PowerShella.

Istnieje jako spis treści programu: argumenty → config → baza wiedzy → katalog wyników → log →
skan projektu i mapa → etapy przebiegu → zużycie modeli i podsumowanie. Błędy użytkownika (zły katalog projektu, zły config,
zły plik wiedzy albo szablon, obcy katalog wyników) pokazuje czytelnym komunikatem, bez tracebacku; traceback
nieoczekiwanego błędu trafia do `_robocze/run_log.txt`.
Warstwa: program - jedyne miejsce, które składa moduły rdzenia w całość.

Uruchomienie (z dowolnego katalogu):
    python main.py --project <katalog robota> [--wyniki <katalog>] [--config <plik>] [--tylko-skan]
"""

import argparse
import datetime
import os
import sys

import decodagents.config as _config
import decodagents.formats as _formats
import decodagents.knowledge as _knowledge
import decodagents.map_report as _map_report
import decodagents.model as _model
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.scanner as _scanner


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
    parser.add_argument("--od-notatek", action="store_true", help="zacznij od istniejących notatek (krok 39)")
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
) -> None:
    """Rzuca `_StartError`, gdy wybrano tryb, który jeszcze nie istnieje."""
    if args.od_notatek:
        raise _StartError("Tryb --od-notatek jest jeszcze niedostępny (powstaje w kroku 39).")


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

def _scan(
    run_log: _progress.RunLog,
    project: str,
    output_dir: str,
    config: _model.Config,
    knowledge: list[_model.KnowledgeFile],
) -> _model.ProjectMap:
    """Buduje mapę projektu, zapisuje `_robocze/mapa.md` i linię podsumowania skanu w logu."""
    with run_log.stage("scan"):
        project_map = _scanner.build_project_map(config, project, knowledge, output_dir)
        template = _formats.load_template(config.paths.formats, "mapa")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        path = _output.write_text(output_dir, "_robocze/mapa.md", _map_report.map_markdown(project_map, knowledge, template, generated))
        run_log.write(
            "scan",
            f"{len(project_map.files)} plików, technologia: {project_map.technology or 'brak'}, "
            f"framework: {project_map.framework or 'brak'}, punkty wejścia: {len(project_map.entrypoints)}, "
            f"punkty frameworka: {len(project_map.hooks)} - mapa: {path}",
        )
    return project_map


def _run(
    run_log: _progress.RunLog,
    project: str,
    output_dir: str,
    config_path: str,
    config: _model.Config,
    knowledge: list[_model.KnowledgeFile],
    usage: dict[str, _model.UsageStats],
    only_scan: bool,
) -> None:
    """Wykonuje etapy przebiegu; na razie zapisuje jego parametry i spis bazy wiedzy, skanuje projekt i zapisuje mapę.

    Uwaga: `usage` (agent → zużycie modelu) wypełniają agenci od kroku 30; tu jest tylko przekazywane.
    Przy `only_scan` przebieg kończy się po mapie, bez wywołań modelu.
    """
    with run_log.stage("main"):
        run_log.write("main", f"projekt: {project}")
        run_log.write("main", f"config: {config_path}")
        run_log.write("main", f"wyniki: {output_dir}")
        agents = ", ".join(f"{agent}={profile}" for agent, profile in config.llm.agents.items())
        run_log.write("main", f"agenci: {agents}")
        files = ", ".join(f"{item.name} ({item.kind}, {item.source})" for item in knowledge)
        run_log.write("main", f"wiedza: {len(knowledge)} plików: {files}")
        _scan(run_log, project, output_dir, config, knowledge)
        if only_scan:
            run_log.write("main", "tryb --tylko-skan: koniec po mapie projektu")


def _run_safely(
    run_log: _progress.RunLog,
    project: str,
    output_dir: str,
    config_path: str,
    config: _model.Config,
    knowledge: list[_model.KnowledgeFile],
    usage: dict[str, _model.UsageStats],
    only_scan: bool,
) -> int:
    """Wykonuje przebieg i zamienia jego wynik na kod wyjścia; błąd trafia do logu."""
    try:
        _run(run_log, project, output_dir, config_path, config, knowledge, usage, only_scan)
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
        _check_modes(args)
        config_path = os.path.abspath(args.config)
        config = _config.load_config(config_path)
        knowledge = _knowledge.load_knowledge(
            config.paths.knowledge, os.path.join(config.team.dir, "wiedza"), config.paths.formats,
        )
        output_dir = _output.prepare_output_dir(_output_path(project, args.wyniki))
    except (_StartError, _config.ConfigError, _formats.FormatError, _knowledge.KnowledgeError, _output.OutputError) as error:
        _show_error(str(error))
        return 1
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"))
    usage: dict[str, _model.UsageStats] = {}
    exit_code = _run_safely(run_log, project, output_dir, config_path, config, knowledge, usage, args.tylko_skan)
    _write_usage(run_log, output_dir, config, usage)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
