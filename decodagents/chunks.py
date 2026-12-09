"""Podział długiego pliku na kawałki dla analityka - po granicach jednostek kodu.

Istnieje, bo plik na tysiące linii nie mieści się w jednym wywołaniu modelu albo daje płytką notatkę.
Kawałki tnie kod, deterministycznie: na granicy funkcji lub metody, a gdy w zasięgu kawałka nie ma granicy -
w środku, z zakładką kilku linii, żeby zdanie przecięte w pół było widoczne w obu kawałkach.
Warstwa: rdzeń; używany przez `FileNote`.
"""

import decodagents.technologies.base as _base


# --- CodeChunks ---

class CodeChunks:
    """Dzieli plik o `total_lines` liniach na kawałki o najwyżej `chunk_lines` liniach, po granicach jednostek kodu.

    Po co: analityk dostaje kawałek z bezwzględnymi numerami linii, a kawałki nie tną funkcji, jeśli tylko się da.

    Uwaga: to feature z `run()`, który zwraca zakresy `(od, do)` (numeracja od 1, włącznie), pokrywające cały
    plik po kolei. Plik nie dłuższy niż `chunk_lines` to jeden kawałek (pusty plik - `(1, 1)`). Kawałek kończy się
    przed najdalszą granicą jednostki w swoim zasięgu, ale nie wcześniej niż w połowie jego długości (bez drobnych
    kawałków). Bez takiej granicy cięcie jest na końcu zasięgu, a następny kawałek zaczyna się `OVERLAP_LINES`
    linii wcześniej (zakładka). Mechanizm przeniesiony z v1 bez zmian zachowania.
    """

    # Liczba linii wspólnych dla sąsiednich kawałków, gdy cięcie wypada w środku jednostki
    OVERLAP_LINES = 5

    def __init__(
        self,
        units_lst: list[_base.Unit],
        total_lines: int,
        chunk_lines: int,
    ) -> None:
        # Jednostki kodu pliku, liczba jego linii i najwyższa liczba linii kawałka
        self.units_lst = units_lst
        self.total_lines = total_lines
        self.chunk_lines = chunk_lines

        # Linie, przed którymi wolno ciąć, i wynik: zakresy kawałków
        self.boundaries_lst = []
        self.ranges_lst = []

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> list[tuple[int, int]]:
        """Zwraca zakresy linii kawałków `(od, do)` pokrywające cały plik; krótki plik daje jeden zakres."""
        self._find_boundaries()
        self._cut_ranges()

        return self.ranges_lst

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _find_boundaries(
        self,
    ) -> None:
        """Zbiera linie, przed którymi wolno ciąć: początki jednostek i linie tuż za ich końcem (poza pierwszą linią pliku).

        Wypełnia: `boundaries_lst`. Czyta: `units_lst`, `total_lines`.
        """
        # Początek jednostki i linia za jej końcem, bez powtórzeń
        boundaries_set = set()
        for unit in self.units_lst:
            boundaries_set.add(unit.start_line)
            boundaries_set.add(unit.end_line + 1)

        # Tylko linie wewnątrz pliku, od drugiej wzwyż
        self.boundaries_lst = [line for line in boundaries_set if 1 < line <= self.total_lines]

    def _cut_ranges(
        self,
    ) -> None:
        """Tnie plik od początku na kawałki: przed najdalszą granicą w zasięgu albo na końcu zasięgu z zakładką.

        Wypełnia: `ranges_lst`. Czyta: `boundaries_lst`, `total_lines`, `chunk_lines`.
        """
        # Pusty plik liczy się jako jedna linia, żeby zawsze był jeden kawałek
        last_line = max(self.total_lines, 1)
        self.ranges_lst = []
        start_line = 1

        # Kolejne kawałki aż do końca pliku
        while start_line <= last_line:
            limit_line = start_line + self.chunk_lines - 1
            if limit_line >= last_line:
                self.ranges_lst.append((start_line, last_line))
                break

            # Granice w zasięgu kawałka, nie bliżej niż pół kawałka od jego początku
            candidates_lst = [line for line in self.boundaries_lst if start_line + self.chunk_lines // 2 <= line <= limit_line + 1]
            if candidates_lst:
                end_line = max(candidates_lst) - 1
                next_start_line = end_line + 1
            else:
                end_line = limit_line
                next_start_line = limit_line + 1 - self.OVERLAP_LINES
            self.ranges_lst.append((start_line, end_line))
            start_line = next_start_line
