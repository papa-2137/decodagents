"""Próbnik analityka: notatka jednego pliku robota na prawdziwym modelu, bez całego przebiegu.

Istnieje, żeby ocenić analityka na jednym pliku (np. `raport.py` robota 02 względem notatki
wzorcowej z kroku 11), zanim zapłacimy za notatki wszystkich plików. Skanuje projekt,
domyślnie woła plannera (podsumowanie i wskazówka), potem analityka dla wskazanego pliku.
Wyniki: `notatki/<plik>.md`, `_robocze/mapa.md`, `_robocze/plan.md`, log i zużycie modeli.
Nie jest testem jednostkowym - pytest go nie zbiera (nazwa nie zaczyna się od `test_`).
Warstwa: narzędzie diagnostyczne.

Uruchomienie (z katalogu głównego repo):
    python -m tests.probe_analyst --project <katalog robota> --plik raport.py --wyniki <katalog> [--bez-planu] [--kawalek 150]
"""

import argparse
import os
import sys

import decodagents.agents.analyst as _analyst
import decodagents.agents.planner as _planner
import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.knowledge as _knowledge
import decodagents.output as _output
import decodagents.progress as _progress


# --- Argumenty ---

def _parse_args(
    argv: list[str] | None,
) -> argparse.Namespace:
    """Odczytuje argumenty wiersza poleceń."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(prog="python -m tests.probe_analyst", description="Notatka jednego pliku robota.")
    parser.add_argument("--project", required=True, help="katalog główny robota")
    parser.add_argument("--plik", required=True, help="ścieżka pliku względem katalogu robota, z / (np. src/raport.py)")
    parser.add_argument("--wyniki", required=True, help="katalog wyników próbnika (ze znacznikiem albo nowy)")
    parser.add_argument("--config", default=os.path.join(repo_dir, "config.yaml"), help="plik konfiguracyjny")
    parser.add_argument("--bez-planu", action="store_true", help="bez plannera (bez podsumowania i wskazówki)")
    parser.add_argument("--kawalek", type=int, help="długość kawałka w liniach zamiast analysis.chunk_lines z configu")
    args = parser.parse_args(argv)
    return args


# --- Program ---

def main(
    argv: list[str] | None = None,
) -> int:
    """Skanuje projekt, opcjonalnie woła plannera, pisze notatkę jednego pliku; zwraca kod wyjścia.

    Po co: tania ocena analityka na jednym pliku.
    """
    args = _parse_args(argv)
    config = _config.load_config(args.config)
    if args.kawalek:
        config.analysis.chunk_lines = args.kawalek
    knowledge = _knowledge.load_knowledge(config.paths.knowledge, os.path.join(config.team.dir, "wiedza"), config.paths.formats)
    output_dir = _output.prepare_output_dir(os.path.abspath(args.wyniki))
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"))
    ctx = _context.RunContext(config=config, knowledge=knowledge, output_dir=output_dir, run_log=run_log)
    project_map = _graph.scan(os.path.abspath(args.project), ctx)
    entry = next((item for item in _planner.note_files(project_map) if item.path == args.plik), None)
    if entry is None:
        print(f"BŁĄD: pliku {args.plik} nie ma wśród plików do notatek: "
              f"{', '.join(item.path for item in _planner.note_files(project_map))}", file=sys.stderr)
        return 1
    project_plan = None if args.bez_planu else _planner.plan(project_map, ctx)
    with run_log.stage("analyst"):
        result = _analyst.analyze_file(project_map, entry, project_plan, ctx)
        path = _output.write_text(output_dir, f"notatki/{entry.path}.md", result.text)
        run_log.write("analyst", f"{entry.path}: problemy formy: {len(result.problems)}, odpowiedzi: {result.answers} - notatka: {path}")
    _output.write_text(output_dir, "_robocze/zuzycie.md", _progress.usage_markdown(ctx.usage, config.pricing))
    run_log.write("main", _progress.usage_total_line(ctx.usage, config.pricing))
    exit_code = 0
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
