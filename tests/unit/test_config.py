"""Testy `decodagents/config.py`: wczytanie poprawnego pliku, ścieżki i czytelne błędy configu."""

import os

import pytest
import yaml

import decodagents.config as _config
import decodagents.tools as _tools


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


def make_valid_config_content() -> dict:
    """Zwraca nowy słownik z poprawnym, kompletnym configiem; każdy test dostaje własną kopię, którą może zepsuć."""
    config_content_dic = {
        "llm": {
            "profiles": {
                "small": {
                    "provider": "openai_compatible",
                    "model": "model-s",
                    "api_key_env": "KEY",
                    "base_url_env": "URL",
                    "params": {"max_tokens": 100},
                },
                "medium": {
                    "provider": "openai_compatible",
                    "model": "model-m",
                    "api_key_env": "KEY",
                    "base_url_env": "URL",
                },
            },
            "agents": {"planner": "medium", "examiner": "small"},
            "max_concurrency": 4,
            "form_fix_attempts": 2,
        },
        "paths": {"wiedza": "wiedza"},
        "technologies": ["python"],
        "scan": {
            "ignore": ["venv", "*.pyc"],
            "roles": {"dependency": ["requirements*.txt"], "launch": ["*.bat"], "config": ["*.yaml"], "doc": ["*.md"]},
            "secret_files": ["*.pem"],
            "secret_values": [r"(?P<klucz>pwd)=(?P<wartosc>\S+)"],
        },
        "analysis": {"chunk_lines": 1000, "max_file_size_kb": 500, "cross_input_chars": 200000},
    }
    return config_content_dic


def run_config(
    tmp_path,
    config_content_dic: dict,
) -> _config.Config:
    """Zapisuje `config_content_dic` jako plik config.yaml w katalogu `tmp_path`, wczytuje go klasą `Config` i zwraca obiekt po `run()`.

    Klucze są zapisywane w kolejności ze słownika (bez sortowania), żeby test kolejności ról miał sens.
    """
    # Zapisanie słownika jako pliku config.yaml w katalogu tymczasowym.
    config_path = tmp_path / "config.yaml"
    config_yaml_text = yaml.safe_dump(config_content_dic, allow_unicode=True, sort_keys=False)
    config_path.write_text(config_yaml_text, encoding="utf-8")

    # Wczytanie tego pliku klasą Config.
    config = _config.Config(str(config_path))
    config.run()
    return config


# --- Poprawny plik ---

def test_run_fills_all_settings(tmp_path):
    # Wczytanie poprawnego configu.
    config = run_config(tmp_path, make_valid_config_content())

    # Pobranie z wczytanego configu profili modeli, ich parametrów i nazw ról plików.
    small_profile_dic = config.llm_profiles_dic["small"]
    medium_profile_dic = config.llm_profiles_dic["medium"]
    small_profile_model = small_profile_dic["model"]
    small_profile_params_dic = small_profile_dic["params"]
    medium_profile_params_dic = medium_profile_dic["params"]
    scan_role_names_lst = list(config.scan_roles_dic)

    # Sprawdzenie, czy każda sekcja configu trafiła do właściwych atrybutów obiektu.
    assert small_profile_model == "model-s"
    assert small_profile_params_dic == {"max_tokens": 100}
    assert medium_profile_params_dic == {}
    assert config.llm_agents_dic == {"planner": "medium", "examiner": "small"}
    assert (config.max_concurrency, config.form_fix_attempts) == (4, 2)
    assert config.technologies_lst == ["python"]
    assert config.scan_ignore_lst == ["venv", "*.pyc"]
    assert scan_role_names_lst == ["dependency", "launch", "config", "doc"]
    assert config.secret_files_lst == ["*.pem"]
    assert len(config.secret_values_lst) == 1
    assert (config.chunk_lines, config.max_file_size_kb, config.cross_input_chars) == (1000, 500, 200000)


def test_init_does_not_read_file(tmp_path):
    # Utworzenie obiektu dla pliku, którego nie ma, bez wywołania run().
    config = _config.Config(str(tmp_path / "nie_ma.yaml"))

    # Sprawdzenie, czy konstruktor niczego nie wczytał, a atrybuty mają wartości początkowe.
    assert config.llm_profiles_dic == {}
    assert config.knowledge_dir is None
    assert config.formats_dir is None
    assert config.prompts_dir is None


def test_relative_path_is_counted_from_config_dir(tmp_path, monkeypatch):
    # Przejście do innego katalogu niż ten, w którym leży config, żeby ścieżka względna mogła się pomylić.
    other_directory = tmp_path / "inny"
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)

    # Wczytanie configu ze ścieżką względną `wiedza`.
    config = run_config(tmp_path, make_valid_config_content())

    # Sprawdzenie, czy ścieżka jest liczona od katalogu configu, a nie od katalogu bieżącego.
    assert config.knowledge_dir == os.path.join(str(tmp_path), "wiedza")


def test_formats_and_prompts_dirs_are_next_to_config(tmp_path, monkeypatch):
    # Przejście do innego katalogu niż ten, w którym leży config, żeby ścieżki nie dało się policzyć od katalogu bieżącego.
    other_directory = tmp_path / "inny"
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)

    # Wczytanie configu, który nie ma kluczy `formaty` ani `prompts`.
    config = run_config(tmp_path, make_valid_config_content())

    # Sprawdzenie, czy katalogi szablonów i promptów leżą obok pliku configu jako ścieżki bezwzględne.
    assert config.formats_dir == os.path.join(str(tmp_path), "formaty")
    assert config.prompts_dir == os.path.join(str(tmp_path), "prompts")


def test_absolute_path_stays_unchanged(tmp_path):
    # Zapisanie w configu bezwzględnej ścieżki katalogu wiedzy.
    config_content_dic = make_valid_config_content()
    paths_section_dic = config_content_dic["paths"]
    paths_section_dic["wiedza"] = str(tmp_path / "gdzies" / "wiedza")

    # Wczytanie takiego configu.
    config = run_config(tmp_path, config_content_dic)

    # Sprawdzenie, czy ścieżka bezwzględna nie została zmieniona.
    assert config.knowledge_dir == str(tmp_path / "gdzies" / "wiedza")


# --- Błędy pliku ---

def test_missing_file_raises(tmp_path):
    # Obiekt dla pliku, którego nie ma.
    config = _config.Config(str(tmp_path / "nie_ma.yaml"))

    # Brak pliku configu musi zakończyć się błędem ConfigError.
    with pytest.raises(_config.ConfigError, match="Nie znaleziono pliku konfiguracyjnego"):
        config.run()


def test_yaml_syntax_error_raises(tmp_path):
    # Zapisanie pliku z niedomkniętym nawiasem i utworzenie obiektu dla tego pliku.
    config_path = tmp_path / "config.yaml"
    config_path.write_text("llm: [zle\n", encoding="utf-8")
    config = _config.Config(str(config_path))

    # Niedomknięty nawias w YAML musi zakończyć się błędem ConfigError.
    with pytest.raises(_config.ConfigError, match="błąd składni YAML"):
        config.run()


def test_empty_file_raises(tmp_path):
    # Zapisanie pustego pliku i utworzenie obiektu dla tego pliku.
    config_path = tmp_path / "config.yaml"
    config_path.write_text("", encoding="utf-8")
    config = _config.Config(str(config_path))

    # Pusty plik nie jest zbiorem kluczy, więc musi zakończyć się błędem ConfigError.
    with pytest.raises(_config.ConfigError, match="oczekiwano sekcji z kluczami"):
        config.run()


# --- Błędy wartości ---

@pytest.mark.parametrize(
    "break_config, expected_message",
    [
        (lambda config_content_dic: config_content_dic.pop("llm"), "brak klucza 'llm'"),
        (lambda config_content_dic: config_content_dic.update(pricing={}), "nieznany klucz 'pricing'"),
        (lambda config_content_dic: config_content_dic["llm"]["profiles"]["small"].pop("model"), "llm.profiles.small: brak klucza 'model'"),
        (lambda config_content_dic: config_content_dic["llm"]["profiles"]["small"].update(provider="anthropic"), "nieznany dostawca 'anthropic'"),
        (lambda config_content_dic: config_content_dic["llm"]["profiles"]["small"].update(api_key_env=""), "llm.profiles.small.api_key_env"),
        (lambda config_content_dic: config_content_dic["llm"]["profiles"]["small"].update(params=[1]), "llm.profiles.small.params"),
        (lambda config_content_dic: config_content_dic["llm"]["agents"].update(planner="duzy"), "nieznany profil 'duzy'. Dostępne profile: small, medium"),
        (lambda config_content_dic: config_content_dic["llm"].update(profiles={}), "potrzebny co najmniej jeden profil"),
        (lambda config_content_dic: config_content_dic["llm"].update(max_concurrency=0), "llm.max_concurrency: oczekiwano liczby całkowitej co najmniej 1"),
        (lambda config_content_dic: config_content_dic["llm"].update(form_fix_attempts=True), "llm.form_fix_attempts"),
        (lambda config_content_dic: config_content_dic["paths"].pop("wiedza"), "paths: brak klucza 'wiedza'"),
        (lambda config_content_dic: config_content_dic.update(technologies=[]), "co najmniej jedna technologia"),
        (lambda config_content_dic: config_content_dic.update(technologies="python"), "technologies: oczekiwana lista napisów"),
        (lambda config_content_dic: config_content_dic["scan"]["roles"].pop("doc"), "scan.roles: brak klucza 'doc'"),
        (lambda config_content_dic: config_content_dic["scan"].update(ignore="venv"), "scan.ignore: oczekiwana lista napisów"),
        (lambda config_content_dic: config_content_dic["scan"].update(secret_values=["(zle"]), "złe wyrażenie regularne"),
        (lambda config_content_dic: config_content_dic["scan"].update(secret_values=["pwd=\\S+"]), "grupę (?P<wartosc>...)"),
        (lambda config_content_dic: config_content_dic["analysis"].update(chunk_lines=5), "analysis.chunk_lines: oczekiwano liczby całkowitej co najmniej 20"),
        (lambda config_content_dic: config_content_dic["analysis"].update(literowka=1), "nieznany klucz 'literowka'"),
    ],
)
def test_wrong_value_raises_readable_error(tmp_path, break_config, expected_message):
    # Przygotowanie poprawnego configu i zepsucie w nim jednej rzeczy.
    config_content_dic = make_valid_config_content()
    break_config(config_content_dic)

    # Zepsuty config musi zakończyć się błędem ConfigError z opisem problemu.
    with pytest.raises(_config.ConfigError) as raised_error:
        run_config(tmp_path, config_content_dic)

    # Sprawdzenie, czy komunikat błędu mówi, co jest nie tak.
    assert expected_message in str(raised_error.value)


# --- Config z repozytorium ---

def test_repo_config_is_valid():
    # Wczytanie prawdziwego config.yaml z repozytorium.
    config = _config.Config(REPO_CONFIG)
    config.run()

    # Zebranie nazw profili przypisanych agentom i nazw profili zapisanych w configu.
    assigned_profile_names_set = set(config.llm_agents_dic.values())
    profile_names_set = set(config.llm_profiles_dic)

    # Sprawdzenie, czy config repozytorium jest spójny: technologia python, agenci mają istniejące profile, ścieżka jest bezwzględna, są dwa wzorce sekretów.
    assert config.technologies_lst == ["python"]
    assert assigned_profile_names_set <= profile_names_set
    assert os.path.isabs(config.knowledge_dir)
    assert os.path.isfile(os.path.join(config.formats_dir, "notatka.md"))
    assert os.path.isfile(os.path.join(config.prompts_dir, "zasady_formy.md"))
    assert len(config.secret_values_lst) == 2


@pytest.mark.parametrize(
    "source_text, expected_masked_text",
    [
        ('password = "tajne"', 'password = "***"'),
        ("api_key: abc123", "api_key: ***"),
        ("db = postgres://user:haslo123@host/baza", "db = postgres://user:***@host/baza"),
        ("token: str", "token: str"),
        ("x = 1", "x = 1"),
    ],
)
def test_repo_secret_patterns_mask_values(source_text, expected_masked_text):
    # Wczytanie wzorców sekretów z prawdziwego config.yaml.
    config = _config.Config(REPO_CONFIG)
    config.run()

    # Zamaskowanie tekstu wzorcami z configu.
    masked_text = _tools.mask_secrets(source_text, config.secret_values_lst)

    # Sprawdzenie, czy wartość sekretu jest zamaskowana, a tekst bez sekretu zostaje bez zmian.
    assert masked_text == expected_masked_text
