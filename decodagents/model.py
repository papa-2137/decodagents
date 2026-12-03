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
class Config:
    """Cała konfiguracja programu po wczytaniu i sprawdzeniu.

    Po co: jeden obiekt z ustawieniami przekazywany dalej (do `main.py` i `RunContext`)
    zamiast słownika z YAML.
    """

    config_dir: str
    llm: LlmConfig
    paths: PathsConfig
