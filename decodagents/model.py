"""Klasy wymiany między węzłami grafu: plik robota, mapa projektu, plan i wynik notatki.

Istnieje, bo węzły grafu (skaner, planista, autorzy notatek, przebiegów i indeksu) nie wołają się nawzajem,
tylko przekazują sobie dane przez stan przebiegu. Jedno miejsce z prostymi klasami danych sprawia, że każdy
węzeł wie, co dostaje i co zwraca, a testy budują te obiekty bez uruchamiania węzłów.
Warstwa: rdzeń; klasy bez zachowania, tylko pola. `SourceFile` i `ProjectMap` wypełnia skaner, `Plan` planista,
`NoteResult` autor notatki pliku. Klasy `EntryPoint` i `Unit` leżą w `technologies/base.py`, bo są częścią
kontraktu technologii.
"""

from dataclasses import dataclass, field

import decodagents.technologies.base as _base


# --- SourceFile ---

@dataclass
class SourceFile:
    """Plik analizowanego robota w mapie projektu: ścieżka, rola, rozmiar, liczba linii i jednostki kodu.

    Po co: każdy węzeł grafu wie z jednego obiektu, czym jest plik i jak duży jest, bez ponownego
    zaglądania na dysk.

    Uwaga: `relative_path` jest względna od katalogu robota i zapisana z `/`. Rola to jeden z napisów:
    `sekret`, `kod`, `uruchamianie`, `konfiguracja`, `zależności`, `dokumentacja`, `inne`. Notatkę mogą dostać
    tylko pliki z rolą `kod`, `konfiguracja` i `uruchamianie`. `line_count` i `units_lst` skaner wypełnia
    wyłącznie dla plików z taką rolą (dla pozostałych zostaje 0 i pusta lista), a pliku z rolą `sekret` nigdy nie otwiera.
    """

    relative_path: str
    role: str
    size_bytes: int
    line_count: int = 0
    units_lst: list[_base.Unit] = field(default_factory=list)


# --- ProjectMap ---

@dataclass
class ProjectMap:
    """Mapa projektu robota zbudowana bez modelu: pliki z rolami, punkty wejścia, pliki bez notatki.

    Po co: wspólna podstawa dla planisty, autorów notatek, przebiegów i indeksu; człowiek widzi z niej,
    co program wie o robocie, zanim zapłaci za pierwsze wywołanie modelu.

    Uwaga: `files_lst` zawiera wszystkie pliki projektu (także sekrety, jako metadane bez treści), posortowane
    po ścieżce. `note_files_lst` to te same obiekty `SourceFile`, które dostaną notatkę: rola `kod`, `konfiguracja`
    albo `uruchamianie` i niepusta treść. `secret_paths_lst` i `empty_paths_lst` to ścieżki plików pominiętych
    jako sekrety i jako puste (puste pliki sprawdza skaner tylko wśród plików z rolą mającą notatkę).
    `technology_name` to nazwa technologii z configu (klucz `technologies`, np. `python`), która rozpoznała projekt;
    po niej `TechnologyLoader.create` tworzy obiekt technologii, więc mapa zostaje samymi danymi.
    `reading_order_lst` to ścieżki plików z notatką w kolejności czytania, którą liczy skaner (nie model): najpierw
    pliki punktów wejścia, potem pozostałe pliki z notatką według ścieżki.
    """

    project_name: str
    project_root: str
    technology_name: str
    files_lst: list[SourceFile]
    note_files_lst: list[SourceFile] = field(default_factory=list)
    entrypoints_lst: list[_base.EntryPoint] = field(default_factory=list)
    secret_paths_lst: list[str] = field(default_factory=list)
    empty_paths_lst: list[str] = field(default_factory=list)
    reading_order_lst: list[str] = field(default_factory=list)


# --- Plan ---

@dataclass
class Plan:
    """Plan robota przeczytany z odpowiedzi planisty: podsumowanie, framework i pliki wiedzy przydatne w całym robocie.

    Po co: autorzy notatek i przebiegów dostają z planu to, czego sam kod nie wie: czym jest robot, jakiego
    frameworka używa i które pliki z bazy wiedzy warto dołączyć do opisu każdego jego pliku.

    Uwaga: pola wypełnia `Planner` (formę planu opisuje `formaty/plan.md`). Plan jest jeden na robota, nie na plik.
    `framework_name` i `framework_knowledge_path` są puste, gdy planista uznał, że robot nie ma frameworka;
    ścieżki wiedzy są względne od katalogu `wiedza/`. `knowledge_paths_lst` zawiera wszystkie pliki wiedzy
    robota, także plik frameworka (kod dopisuje go na początku). `plan_text` to pełny tekst planu zapisany
    w `_robocze/plan.md`.
    """

    summary_text: str = ""
    framework_name: str = ""
    framework_knowledge_path: str = ""
    knowledge_paths_lst: list[str] = field(default_factory=list)
    plan_text: str = ""


# --- NoteResult ---

@dataclass
class NoteResult:
    """Wynik przetwarzania notatki jednego pliku: tekst notatki, uwagi recenzji, problemy, które zostały, i błąd.

    Po co: przebiegi, indeks i raporty czytają notatki i problemy z tych obiektów, a plik, przy którym
    coś poszło źle, zostaje widoczny w wynikach zamiast po cichu zniknąć.

    Uwaga: pola wypełnia `FileNote`. `note_text` to cały zapisany tekst notatki z nagłówkiem (pusty, gdy notatki
    nie napisano). `remarks_text` to uwagi recenzji, po jednej w linii `- [sekcja] opis` (pusty przy „Brak uwag.”
    i przy nieudanej recenzji), a `remarks_applied` mówi, czy poprawka według uwag się udała (fałsz także wtedy,
    gdy uwag nie było albo poprawka nie powiodła się - notatka zostaje wtedy w wersji sprzed poprawki). `problems_lst` to problemy formy
    i linii, których nie udało się poprawić. `error_text` jest niepusty, gdy przetwarzanie pliku skończyło się
    wyjątkiem albo zostało pominięte (np. plik za duży dla modelu).
    """

    relative_path: str
    note_text: str = ""
    remarks_text: str = ""
    remarks_applied: bool = False
    problems_lst: list[str] = field(default_factory=list)
    error_text: str = ""
