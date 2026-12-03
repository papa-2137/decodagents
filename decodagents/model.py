"""Struktury danych w pamięci - jedno miejsce dla wszystkich modułów.

Istnieje, żeby dane przekazywane między modułami (config, a w kolejnych krokach mapa
projektu, plan, wpisy z notatek) miały jeden, czytelny opis z typami pól.
Klasy to zwykłe `@dataclass` bez walidacji - sprawdzenia robi kod modułu, który dane
tworzy (np. `config.py`). Warstwa: rdzeń, używany przez wszystkie moduły.
"""

from dataclasses import dataclass, field


# --- Konfiguracja ---

@dataclass
class LlmProfile:
    """Profil modelu: dostawca, nazwa modelu, nazwy zmiennych środowiskowych i parametry.

    Po co: agenci nie znają modeli - dostają profil przypisany w configu, a przejście
    Kwadrat -> miasto zmienia tylko wartości w profilu.

    Uwaga: `api_key_env` i `base_url_env` to nazwy zmiennych, nie ich wartości.
    """

    name: str
    provider: str
    model: str
    api_key_env: str
    base_url_env: str
    params: dict = field(default_factory=dict)


@dataclass
class LlmConfig:
    """Ustawienia modeli: profile, przypisanie agentów do profili i limity wywołań.

    Po co: jedno miejsce decyzji, który agent używa którego modelu i ile wywołań
    może iść równolegle.
    """

    profiles: dict[str, LlmProfile]
    agents: dict[str, str]
    max_concurrency: int
    form_fix_attempts: int


@dataclass
class PathsConfig:
    """Ścieżki katalogów rdzenia: prompty, formaty, baza wiedzy.

    Po co: moduły dostają gotowe ścieżki bezwzględne i nie zależą od katalogu,
    z którego uruchomiono program.
    """

    prompts: str
    formats: str
    knowledge: str


@dataclass
class TeamConfig:
    """Warstwa zespołu: katalog z wiedzą o systemach i frameworkach, uwagami i promptem dla kilocode.

    Po co: rdzeń podmieniamy przy aktualizacji, a warstwa zespołu zostaje (może być osobnym
    repozytorium); program zna tylko jej ścieżkę.

    Uwaga: `prompt_output_name` to nazwa, pod którą prompt zespołu trafia do wyników -
    `AGENTS.md`, bo ten plik kilocode wczytuje sam (O2, krok 44).
    """

    dir: str
    prompt_output_name: str = "AGENTS.md"


@dataclass
class ScanConfig:
    """Ustawienia skanera projektu: pomijane nazwy, wzorce ról plików, wzorce sekretów.

    Po co: zespół dopisuje własne wzorce (śmieci, role, sekrety) w configu, bez zmian
    w kodzie (reguła 15).

    Uwaga: każdy wzorzec w `secret_values` ma grupę `(?P<wartosc>...)` - maskowana jest
    tylko ona, nazwa klucza (np. `password`) zostaje w tekście dla modelu. `roles` ma
    klucze config, launch, dependency, doc → listy wzorców nazw plików (fnmatch).
    `ignore` i `roles` mają wartości domyślne puste, żeby testy budowały obiekt krótko.
    """

    secret_files: list[str]
    secret_values: list[str]
    ignore: list[str] = field(default_factory=list)
    roles: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class AnalysisConfig:
    """Ustawienia analizy plików: długość kawałka i bezpiecznik rozmiaru pliku (sekcja `analysis`).

    Po co: plik dłuższy niż `chunk_lines` linii analityk opisuje po kawałkach (limity modelu),
    a plik większy niż `max_file_size_kb` w ogóle nie trafia do modelu (np. wygenerowany kod).

    `review_rounds` to najwięcej poprawek notatki po recenzji (0 - bez recenzji); po ostatniej
    poprawce jest jeszcze recenzja sprawdzająca, bez kolejnej poprawki.

    Uwaga: wartości domyślne służą testom budującym `Config` ręcznie; config z pliku
    zawsze podaje wszystkie klucze.
    """

    chunk_lines: int = 500
    max_file_size_kb: int = 500
    review_rounds: int = 1


@dataclass
class QuestionsConfig:
    """Ustawienia pytań kontrolnych (sekcja `questions`).

    Po co: egzaminator kosztuje jedno wywołanie modelu na plik - `examiner: false` zostawia
    tylko pytania składane kodem z mapy (O4); `per_file` to najwięcej pytań egzaminatora na plik.

    Uwaga: wartości domyślne służą testom budującym `Config` ręcznie.
    """

    examiner: bool = True
    per_file: int = 3


@dataclass
class Pricing:
    """Cena modelu za milion tokenów wejścia i wyjścia (sekcja `pricing` configu).

    Po co: pozwala policzyć przybliżony koszt przebiegu w `zuzycie.md`.

    Uwaga: waluta i aktualność cen są po stronie użytkownika (cennik dostawcy).
    """

    input_per_mtok: float
    output_per_mtok: float


@dataclass
class Config:
    """Cała konfiguracja programu po wczytaniu i sprawdzeniu.

    Po co: jeden obiekt z ustawieniami przekazywany dalej (do `main.py` i `RunContext`)
    zamiast słownika z YAML.
    """

    config_dir: str
    llm: LlmConfig
    paths: PathsConfig
    team: TeamConfig
    scan: ScanConfig
    pricing: dict[str, Pricing] = field(default_factory=dict)
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    questions: QuestionsConfig = field(default_factory=QuestionsConfig)


# --- Zużycie modeli ---

@dataclass
class UsageStats:
    """Zużycie modelu przez jednego agenta: wywołania, tokeny, czas, największy prompt.

    Po co: podstawa tabeli `zuzycie.md` i podsumowania w konsoli - wiadomo, ile kosztuje
    i ile trwa każdy agent (decyzje o profilach i o egzaminatorze, O4).
    """

    model: str
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    largest_prompt_chars: int = 0


@dataclass
class GenerateResult:
    """Wynik wspólnego wywołania modelu z kontrolą formy: tekst, problemy, które zostały, i liczba odpowiedzi.

    Po co: agent zawsze dostaje tekst; problemy formy (pusta lista = forma dobra) trafiają
    do recenzji i do pokrycia w `index.md`, zamiast zatrzymywać przebieg.

    Uwaga: `text` to wersja z najmniejszą liczbą problemów (przy remisie - późniejsza).
    """

    text: str
    problems: list[str]
    answers: int


@dataclass
class NoteOutcome:
    """Wynik analizy jednego pliku w przebiegu: plik, ścieżka notatki, problemy formy, błąd.

    Po co: stan grafu zbiera wyniki analityków bez treści notatek (te są na dysku);
    pokrycie w `index.md` pokaże pliki bez notatki i notatki z problemami.

    Uwaga: `note` to ścieżka względna w katalogu wyników (np. `notatki/src/reguly.py.md`),
    pusta, gdy analiza się nie udała - wtedy `error` ma opis błędu. Recenzja: `reviews` -
    liczba recenzji, `fixes` - liczba poprawek, `remarks` - uwagi ostatniej recenzji,
    `reviewed` - czy obecna wersja notatki jest już zrecenzowana; `chunked` - plik opisany
    po kawałkach (na razie bez recenzji).
    """

    path: str
    note: str = ""
    problems: list[str] = field(default_factory=list)
    error: str = ""
    chunked: bool = False
    reviews: int = 0
    fixes: int = 0
    remarks: list[str] = field(default_factory=list)
    reviewed: bool = False


# --- Baza wiedzy ---

@dataclass
class ExtensionPoint:
    """Punkt rozszerzenia frameworka: nazwa metody lub workflow, zakres i rola.

    Po co: skaner szuka tych nazw w kodzie robota, a zakres (przebieg / transakcja / błąd)
    rozdziela przebieg frameworka od przebiegu transakcji.
    """

    name: str
    scope: str
    role: str


@dataclass
class KnowledgeFile:
    """Plik bazy wiedzy po wczytaniu: nagłówek, treść i - dla frameworka - punkty rozszerzenia.

    Po co: kod wie z nagłówka, czego dotyczy plik (rodzaj, kiedy użyć, wzorce rozpoznania),
    a treść trafia do promptów analityków plików, których dotyczy.

    Uwaga: `name` to nazwa pliku (np. `omni.md`) - po niej plik zespołu zastępuje plik rdzenia;
    `source` to `rdzeń` albo `zespół`.
    """

    name: str
    path: str
    source: str
    title: str
    kind: str
    when_to_use: str
    patterns: list[str]
    text: str
    framework_files: list[str] = field(default_factory=list)
    extension_points: list[ExtensionPoint] = field(default_factory=list)


@dataclass
class KnowledgeMatch:
    """Dopasowanie pliku wiedzy do tekstu: nazwa pliku wiedzy, wzorce i numery linii, w których wystąpiły.

    Po co: plik wiedzy dołączany jest do analizy tylko tego pliku robota, w którym kod
    znalazł jego wzorzec, a numery linii trafiają do pytań kontrolnych (plik:linia).
    """

    name: str
    patterns: list[str]
    lines: list[int]


# --- Mapa projektu ---

@dataclass
class Unit:
    """Jednostka kodu: klasa, funkcja, metoda (`Klasa.metoda`) albo workflow, z zakresem linii.

    Po co: podział długich plików na kawałki po granicach jednostek i kontrola, czy notatka
    podaje funkcje i linie zgodne z kodem.
    """

    name: str
    start: int
    end: int


@dataclass
class References:
    """Odwołania pliku: pliki projektu i pakiety zewnętrzne, z których korzysta.

    Po co: graf zależności (kolejność czytania, zasięgi) i lista bibliotek w notatkach.

    Uwaga: `files` to ścieżki względne z `/`, jak w `FileEntry.path`.
    """

    files: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)


@dataclass
class FileEntry:
    """Plik projektu robota ze wszystkim, co skaner o nim wie.

    Po co: jeden obiekt na plik - analityk, mapa i indeks biorą komplet informacji o pliku
    z jednego miejsca.

    Uwaga: `path` to ścieżka względna od katalogu robota, zawsze z `/` (np. `src/reguly.py`).
    `role`: source, config, launch, dependency, doc, secret, other. `scope`: przebieg,
    transakcja, oba, brak. `technology` jest pusta dla plików, które nie są kodem.
    Plik o roli secret ma tylko metadane (ścieżka, rozmiar) - jego treść nie jest czytana.
    """

    path: str
    role: str
    size: int
    technology: str = ""
    is_framework: bool = False
    units: list[Unit] = field(default_factory=list)
    references: References = field(default_factory=References)
    knowledge: list[KnowledgeMatch] = field(default_factory=list)
    scope: str = "brak"


@dataclass
class EntryPoint:
    """Punkt wejścia robota: plik, linia i powód (np. `if __name__ == "__main__"`, wywołanie z run.bat).

    Po co: od punktów wejścia liczona jest kolejność czytania, a `index.md` podaje je z linią i opisem.
    """

    path: str
    line: int
    reason: str


@dataclass
class Hook:
    """Miejsce w kodzie robota, które implementuje punkt rozszerzenia frameworka.

    Po co: rozdział przebiegu frameworka i transakcji - zakres punktu (przebieg, transakcja,
    błąd) z pliku wiedzy frameworka wyznacza zasięgi plików osiągalnych z tego miejsca.

    Uwaga: `uses` to pliki projektu, których używa sama metoda punktu (a nie cały jej plik) -
    od nich liczony jest zasięg, bo zwykle wszystkie punkty są w jednym pliku robota.
    """

    point: str
    scope: str
    path: str
    unit: str
    line: int
    uses: list[str] = field(default_factory=list)


@dataclass
class ProjectMap:
    """Mapa projektu robota zbudowana bez modelu: pliki, technologia, framework, punkty wejścia i frameworka.

    Po co: wspólna podstawa dla plannera, analityków, agregatów, przebiegów i `index.md`;
    człowiek widzi ją jako `_robocze/mapa.md` przed wywołaniem modelu.

    Uwaga: `framework` to nazwa pliku wiedzy frameworka (np. `roboforge.md`) albo pusty napis;
    `reading_order` to ścieżki plików w kolejności czytania.
    """

    name: str
    root: str
    technology: str = ""
    framework: str = ""
    files: list[FileEntry] = field(default_factory=list)
    entrypoints: list[EntryPoint] = field(default_factory=list)
    hooks: list[Hook] = field(default_factory=list)
    reading_order: list[str] = field(default_factory=list)


@dataclass
class Plan:
    """Plan plannera: podsumowanie projektu, wskazówki dla plików i dodatkowa wiedza.

    Po co: podsumowanie trafia do `index.md` (poziom 0), wskazówki i dodatkowa wiedza -
    do promptów analityków.

    Uwaga: `extra_knowledge` to plik wiedzy → ścieżki plików, do których go dołączyć (linia `dla:`);
    `text` to cała odpowiedź plannera, zapisywana jako `_robocze/plan.md`.
    """

    summary: str
    hints: dict[str, str] = field(default_factory=dict)
    extra_knowledge: dict[str, list[str]] = field(default_factory=dict)
    text: str = ""


# --- Formaty ---

@dataclass
class TemplateSection:
    """Sekcja szablonu z `formaty/`: nazwa, wymagalność, zachowanie i wzory linii.

    Po co: kod zna sekcje i składnię linii wyłącznie z szablonu (reguła 8 w `AGENTS.md`),
    więc wszystko, co o sekcji trzeba wiedzieć, siedzi w tej strukturze.

    Uwaga: `requirement` to tekst z szablonu (np. `wymagane (source), opcjonalne (config)`);
    czy sekcja jest wymagana dla danej roli, mówi `formats.is_required`. `lines` to klucz
    treści sekcji, po którym kod ją znajduje (nie nazwa); `writer` to `kod` albo `model`.
    """

    name: str
    requirement: str
    lines: str
    instruction: str
    writer: str = "model"
    patterns: list[str] = field(default_factory=list)
    sub_patterns: list[str] = field(default_factory=list)
    list_item_pattern: str = ""
    allowed_values: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class Template:
    """Szablon pliku Markdown: nazwa, wzór nagłówka i sekcje w kolejności z pliku.

    Po co: jedno źródło dla promptu (co model ma napisać), kontroli formy (co kod sprawdza)
    i kodu, który pisze albo czyta nagłówki i pliki zbiorcze.

    Uwaga: `head` to część przed pierwszą sekcją bez komentarzy - linie z polami `<x>` są
    wzorami, pozostałe to stały tekst. `when_to_read` to zdanie dla spisu plików w `index.md`.
    """

    name: str
    sections: list[TemplateSection]
    head: str = ""
    head_values: dict[str, list[str]] = field(default_factory=dict)
    head_optional: list[str] = field(default_factory=list)
    head_list_item_pattern: str = ""
    when_to_read: str = ""


@dataclass
class DocumentSection:
    """Sekcja dokumentu Markdown: nazwa z nagłówka `## `, treść i numer linii nagłówka.

    Po co: kontrola formy i wyciąganie wpisów pracują na sekcjach, a numer linii
    pozwala wskazać modelowi miejsce problemu.
    """

    name: str
    body: str
    line: int


@dataclass
class SplitDocument:
    """Dokument podzielony na część przed pierwszą sekcją i sekcje.

    Po co: oddziela nagłówek (pisany przez kod) od sekcji (pisanych przez model).
    """

    head: str
    sections: list[DocumentSection]


@dataclass
class NoteEntry:
    """Wpis wyciągnięty z linii notatki czytanej przez kod (np. czynność, błąd, ustawienie).

    Po co: agregaty i indeks pracują na wpisach, a nie na tekście notatki. Rodzaj wpisu
    i nazwy pól pochodzą z szablonu (atrybut `linie` i pola wzorów), nie z kodu.

    Uwaga: `note_line` to linia w notatce; linia w pliku robota jest polem wpisu
    (np. `fields["linia"]`), jeśli wzór je ma. Pola o rodzaju `lista` są też w `lists`,
    już podzielone na elementy (`brak` daje pustą listę).
    """

    kind: str
    section: str
    note_line: int
    fields: dict[str, str] = field(default_factory=dict)
    lists: dict[str, list[dict[str, str]]] = field(default_factory=dict)
