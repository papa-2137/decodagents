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
    """

    dir: str


@dataclass
class ScanConfig:
    """Ustawienia skanera projektu: wzorce plików-sekretów i wzorce wartości do zamaskowania.

    Po co: zespół dopisuje własne wzorce sekretów w configu, bez zmian w kodzie (reguła 15).

    Uwaga: każdy wzorzec w `secret_values` ma grupę `(?P<wartosc>...)` - maskowana jest
    tylko ona, nazwa klucza (np. `password`) zostaje w tekście dla modelu.
    """

    secret_files: list[str]
    secret_values: list[str]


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
    merge: str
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
