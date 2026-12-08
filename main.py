"""Punkt wejścia decodagents uruchamiany z PowerShella: jeden argument, katalog robota.

Istnieje tylko po to, żeby odczytać ścieżkę robota z wiersza poleceń i przekazać ją klasie `DecodagentsRun`,
w której jest cała kolejność kroków programu. Bez opcji: ustawienia są w `config.yaml` obok tego pliku.
Brak argumentu albo ich nadmiar kończy się krótką instrukcją użycia i kodem wyjścia 2.
Warstwa: program.

Uruchomienie (z dowolnego katalogu, ścieżkę ze spacjami ujmij w cudzysłów):
    python main.py C:\\ścieżka\\do\\robota
"""

import sys

import decodagents.run as _run


# Program uruchamia się tylko jako skrypt, nie przy imporcie.
if __name__ == "__main__":
    # Argumenty wiersza poleceń bez nazwy skryptu.
    command_line_arguments_lst = sys.argv[1:]

    # Program wymaga dokładnie jednego argumentu: katalogu robota; inaczej pokazuje instrukcję użycia i kończy się kodem 2.
    if len(command_line_arguments_lst) != 1:
        print("Użycie: python main.py <katalog robota>", file=sys.stderr, flush=True)
        sys.exit(2)

    # Uruchomienie programu na robocie i zakończenie z jego kodem wyjścia.
    project_path = command_line_arguments_lst[0]
    decodagents_run = _run.DecodagentsRun(project_path)
    exit_code = decodagents_run.run()
    sys.exit(exit_code)
