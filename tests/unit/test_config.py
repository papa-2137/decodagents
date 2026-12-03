"""Testy wczytania i sprawdzenia configu (`decodagents/config.py`)."""

import os

import pytest
import yaml

import decodagents.config as _config


# --- Dane testowe ---

def _valid_config_data() -> dict:
    """Zwraca słownik poprawnego configu z dwoma profilami."""
    data = {
        "llm": {
            "profiles": {
                "small": {
                    "provider": "openai_compatible",
                    "model": "model-maly",
                    "api_key_env": "LLM_API_KEY",
                    "base_url_env": "LLM_BASE_URL",
                    "params": {"max_tokens": 1000},
                },
                "medium": {
                    "provider": "openai_compatible",
                    "model": "model-sredni",
                    "api_key_env": "LLM_API_KEY",
                    "base_url_env": "LLM_BASE_URL",
                },
            },
            "agents": {"planner": "medium", "examiner": "small"},
            "max_concurrency": 4,
            "form_fix_attempts": 2,
        },
        "paths": {"prompts": "prompts", "formats": "formaty", "knowledge": "wiedza"},
        "team": {"dir": "zespol"},
        "scan": {
            "ignore": ["venv"],
            "roles": {"config": ["*.yml"], "launch": ["*.bat"], "dependency": ["requirements.txt"], "doc": ["*.md"]},
            "secret_files": ["*.pfx"],
            "secret_values": [r"token=(?P<wartosc>\S+)"],
        },
        "analysis": {"chunk_lines": 300, "max_file_size_kb": 500, "review_rounds": 1},
        "questions": {"examiner": True, "per_file": 2},
    }
    return data


def _write_config(
    directory: str,
    data: dict,
) -> str:
    """Zapisuje config jako YAML w podanym katalogu i zwraca ścieżkę pliku."""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "config.yaml")
    with open(path, "w", encoding="utf-8") as file:
        yaml.safe_dump(data, file, allow_unicode=True, sort_keys=False)
    return path


def _load_error(
    path: str,
) -> str:
    """Wczytuje config, który ma być błędny, i zwraca treść błędu."""
    with pytest.raises(_config.ConfigError) as error:
        _config.load_config(path)
    message = str(error.value)
    return message


# --- Poprawny config ---

def test_valid_config_loads(
    tmp_path,
) -> None:
    """Poprawny config wczytuje się, a pola mają wartości z pliku."""
    path = _write_config(str(tmp_path), _valid_config_data())

    config = _config.load_config(path)

    assert config.config_dir == str(tmp_path)
    assert config.llm.profiles["small"].model == "model-maly"
    assert config.llm.profiles["small"].api_key_env == "LLM_API_KEY"
    assert config.llm.profiles["small"].params == {"max_tokens": 1000}
    assert config.llm.agents["planner"] == "medium"
    assert config.llm.max_concurrency == 4
    assert config.llm.form_fix_attempts == 2
    assert (config.analysis.chunk_lines, config.analysis.max_file_size_kb, config.analysis.review_rounds) == (300, 500, 1)
    assert (config.questions.examiner, config.questions.per_file) == (True, 2)


def test_missing_params_gives_empty_dict(
    tmp_path,
) -> None:
    """Profil bez `params` dostaje pusty słownik parametrów."""
    path = _write_config(str(tmp_path), _valid_config_data())

    config = _config.load_config(path)

    assert config.llm.profiles["medium"].params == {}


def test_config_does_not_need_environment_variables(
    tmp_path,
    monkeypatch,
) -> None:
    """Config wczytuje się bez ustawionych zmiennych środowiskowych - trzyma tylko ich nazwy."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    path = _write_config(str(tmp_path), _valid_config_data())

    config = _config.load_config(path)

    assert config.llm.profiles["small"].base_url_env == "LLM_BASE_URL"


# --- Ścieżki ---

def test_relative_path_is_resolved_from_config_dir(
    tmp_path,
) -> None:
    """Ścieżka względna jest liczona od katalogu configu, nie od katalogu bieżącego."""
    config_dir = os.path.join(str(tmp_path), "repo")
    data = _valid_config_data()
    data["paths"]["formats"] = os.path.join("..", "wspolne", "formaty")
    path = _write_config(config_dir, data)

    config = _config.load_config(path)

    assert config.paths.prompts == os.path.join(config_dir, "prompts")
    assert config.paths.formats == os.path.join(str(tmp_path), "wspolne", "formaty")


def test_absolute_path_is_kept(
    tmp_path,
) -> None:
    """Ścieżka bezwzględna zostaje bez zmian."""
    absolute = os.path.join(str(tmp_path), "gdzie_indziej", "wiedza")
    data = _valid_config_data()
    data["paths"]["knowledge"] = absolute
    path = _write_config(os.path.join(str(tmp_path), "repo"), data)

    config = _config.load_config(path)

    assert config.paths.knowledge == absolute


# --- Błędy ---

def test_missing_file_is_reported(
    tmp_path,
) -> None:
    """Brak pliku configu daje błąd ze ścieżką pliku."""
    path = os.path.join(str(tmp_path), "brak.yaml")

    message = _load_error(path)

    assert "brak.yaml" in message


def test_invalid_yaml_is_reported(
    tmp_path,
) -> None:
    """Błąd składni YAML daje `ConfigError`, a nie wyjątek biblioteki."""
    path = os.path.join(str(tmp_path), "config.yaml")
    with open(path, "w", encoding="utf-8") as file:
        file.write("llm: [niedomknieta lista\n")

    message = _load_error(path)

    assert "YAML" in message


def test_agent_with_unknown_profile_is_reported(
    tmp_path,
) -> None:
    """Agent wskazujący nieistniejący profil daje błąd z nazwą agenta i listą profili."""
    data = _valid_config_data()
    data["llm"]["agents"]["planner"] = "large"
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "planner" in message
    assert "large" in message
    assert "small, medium" in message


@pytest.mark.parametrize("missing_key", ["provider", "model", "api_key_env", "base_url_env"])
def test_missing_profile_key_is_reported(
    tmp_path,
    missing_key,
) -> None:
    """Brak wymaganego klucza profilu daje błąd z nazwą klucza i profilu."""
    data = _valid_config_data()
    del data["llm"]["profiles"]["small"][missing_key]
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert missing_key in message
    assert "small" in message


@pytest.mark.parametrize("missing_key", ["profiles", "agents", "max_concurrency", "form_fix_attempts"])
def test_missing_llm_key_is_reported(
    tmp_path,
    missing_key,
) -> None:
    """Brak wymaganego klucza sekcji `llm` daje błąd z nazwą klucza."""
    data = _valid_config_data()
    del data["llm"][missing_key]
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert missing_key in message


def test_team_dir_is_resolved(
    tmp_path,
) -> None:
    """Katalog warstwy zespołu jest liczony od katalogu configu."""
    config_dir = os.path.join(str(tmp_path), "repo")
    path = _write_config(config_dir, _valid_config_data())

    config = _config.load_config(path)

    assert config.team.dir == os.path.join(config_dir, "zespol")
    assert config.team.prompt_output_name == "AGENTS.md"


@pytest.mark.parametrize("name", ["prompt.txt", "wyniki/AGENTS.md", ""])
def test_bad_prompt_output_name_is_reported(
    tmp_path,
    name: str,
) -> None:
    """`team.prompt_output_name` musi być samą nazwą pliku `.md`."""
    data = _valid_config_data()
    data["team"]["prompt_output_name"] = name

    message = _load_error(_write_config(str(tmp_path), data))

    assert "team.prompt_output_name" in message


@pytest.mark.parametrize(
    "patterns, expected",
    [
        (["token=(\\S+"], "złe wyrażenie regularne"),
        (["token=(\\S+)"], "(?P<wartosc>...)"),
        ("token", "lista napisów"),
    ],
)
def test_bad_secret_values_are_reported(
    tmp_path,
    patterns,
    expected: str,
) -> None:
    """Zły wzorzec sekretu (składnia, brak grupy `wartosc`, nie lista) daje błąd z miejscem w configu."""
    data = _valid_config_data()
    data["scan"]["secret_values"] = patterns
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "scan.secret_values" in message
    assert expected in message


@pytest.mark.parametrize(
    "key, value, expected",
    [
        ("ignore", "venv", "scan.ignore: oczekiwana lista napisów"),
        ("roles", ["*.yml"], "scan.roles: oczekiwano sekcji"),
        ("roles", {"config": [], "launch": [], "dependency": []}, "scan.roles: brak klucza 'doc'"),
        ("roles", {"config": "*.yml", "launch": [], "dependency": [], "doc": []}, "scan.roles.config: oczekiwana lista napisów"),
    ],
)
def test_bad_scan_ignore_and_roles_are_reported(
    tmp_path,
    key: str,
    value: object,
    expected: str,
) -> None:
    """Zła lista pomijanych nazw albo złe role (nie słownik, brak klucza, nie lista) dają błąd z miejscem w configu."""
    data = _valid_config_data()
    data["scan"][key] = value
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert expected in message


def test_missing_team_is_reported(
    tmp_path,
) -> None:
    """Brak sekcji `team` daje błąd z nazwą sekcji."""
    data = _valid_config_data()
    del data["team"]
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "team" in message


@pytest.mark.parametrize(
    "section_path, unknown_key",
    [
        ([], "llmm"),
        (["llm"], "max_concurency"),
        (["llm", "profiles", "small"], "parms"),
        (["paths"], "prompty"),
        (["team"], "katalog"),
        (["scan"], "ignor"),
        (["scan", "roles"], "docs"),
        (["analysis"], "chunk"),
        (["questions"], "per_plik"),
    ],
)
def test_unknown_key_is_reported(
    tmp_path,
    section_path,
    unknown_key,
) -> None:
    """Nieznany klucz (np. literówka) daje błąd z tym kluczem i listą dozwolonych."""
    data = _valid_config_data()
    section = data
    for name in section_path:
        section = section[name]
    section[unknown_key] = "x"
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert unknown_key in message
    assert "Dozwolone klucze" in message


# --- Cennik ---

def test_pricing_is_optional_and_loaded(
    tmp_path,
) -> None:
    """Bez sekcji `pricing` cennik jest pusty; z sekcją - ceny są liczbami."""
    data = _valid_config_data()
    without = _config.load_config(_write_config(os.path.join(str(tmp_path), "a"), data))
    data["pricing"] = {"model-maly": {"input_per_mtok": 1, "output_per_mtok": 4.5}}

    config = _config.load_config(_write_config(os.path.join(str(tmp_path), "b"), data))

    assert without.pricing == {}
    assert config.pricing["model-maly"].input_per_mtok == 1.0
    assert config.pricing["model-maly"].output_per_mtok == 4.5


@pytest.mark.parametrize(
    "prices, expected",
    [
        ({"input_per_mtok": 1.0}, "output_per_mtok"),
        ({"input_per_mtok": "drogo", "output_per_mtok": 1.0}, "input_per_mtok"),
    ],
)
def test_bad_pricing_is_reported(
    tmp_path,
    prices,
    expected,
) -> None:
    """Brak ceny albo cena, która nie jest liczbą, daje błąd z nazwą pola."""
    data = _valid_config_data()
    data["pricing"] = {"model-maly": prices}
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "pricing.model-maly" in message
    assert expected in message


# --- Config z repo ---

def test_repo_config_loads() -> None:
    """`config.yaml` z katalogu głównego repo jest poprawny."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(repo_dir, "config.yaml")

    config = _config.load_config(path)

    assert config.llm.agents
    assert config.paths.prompts == os.path.join(repo_dir, "prompts")
    assert config.team.dir == os.path.join(repo_dir, "zespol")
    assert "venv" in config.scan.ignore
    assert sorted(config.scan.roles) == ["config", "dependency", "doc", "launch"]


# --- Analiza ---

@pytest.mark.parametrize("value", [0, 10, "300", 1.5, True])
def test_bad_chunk_lines_is_reported(
    tmp_path,
    value: object,
) -> None:
    """`analysis.chunk_lines` musi być liczbą całkowitą co najmniej 20."""
    data = _valid_config_data()
    data["analysis"]["chunk_lines"] = value
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "analysis.chunk_lines" in message


@pytest.mark.parametrize("value", [-1, "1", True])
def test_bad_review_rounds_is_reported(
    tmp_path,
    value: object,
) -> None:
    """`analysis.review_rounds` musi być liczbą całkowitą co najmniej 0 (0 wyłącza recenzję)."""
    data = _valid_config_data()
    data["analysis"]["review_rounds"] = value
    path = _write_config(str(tmp_path), data)

    message = _load_error(path)

    assert "analysis.review_rounds" in message


@pytest.mark.parametrize(
    "key, value",
    [("examiner", "tak"), ("examiner", 1), ("per_file", 0), ("per_file", True), ("per_file", "3")],
)
def test_bad_questions_value_is_reported(
    tmp_path,
    key,
    value,
) -> None:
    """`questions.examiner` musi być true/false, `questions.per_file` liczbą całkowitą co najmniej 1."""
    data = _valid_config_data()
    data["questions"][key] = value

    with pytest.raises(_config.ConfigError) as error:
        _config.load_config(_write_config(str(tmp_path), data))

    assert f"questions.{key}" in str(error.value)
