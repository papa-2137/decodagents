"""Wczytanie i sprawdzenie `config.yaml`.

Istnieje, żeby program miał jedno miejsce ustawień i dostawał je już sprawdzone:
pomyłka w configu (literówka w kluczu, agent bez profilu) kończy się czytelnym błędem
na starcie, a nie w połowie przebiegu. Ścieżki względne liczy od katalogu configu,
więc program działa uruchomiony z dowolnego miejsca. Warstwa: rdzeń, wołany przez `main.py`.
"""

import os
import re

import yaml

import decodagents.model as _model


_ROLE_KEYS = ("config", "launch", "dependency", "doc")


# --- Błędy ---

class ConfigError(Exception):
    """Błąd w pliku konfiguracyjnym z komunikatem dla użytkownika.

    Po co: pozwala odróżnić błąd configu od błędu programu i pokazać go bez tracebacku.
    """


# --- Sprawdzenia ---

def _check_mapping(
    value: object,
    where: str,
) -> dict:
    """Zwraca wartość, jeśli jest słownikiem; w przeciwnym razie rzuca `ConfigError`."""
    if not isinstance(value, dict):
        raise ConfigError(f"{where}: oczekiwano sekcji z kluczami, a jest: {value!r}.")
    return value


def _check_keys(
    data: dict,
    required: list[str],
    optional: list[str],
    where: str,
) -> None:
    """Rzuca `ConfigError` przy pierwszym brakującym albo nieznanym kluczu."""
    for key in required:
        if key not in data:
            raise ConfigError(f"{where}: brak klucza '{key}'. Wymagane klucze: {', '.join(required)}.")
    allowed = required + optional
    for key in data:
        if key not in allowed:
            raise ConfigError(f"{where}: nieznany klucz '{key}'. Dozwolone klucze: {', '.join(allowed)}.")


# --- Odczyt ---

def _read_yaml(
    path: str,
) -> object:
    """Wczytuje plik YAML; brak pliku albo błąd składni zamienia na `ConfigError`."""
    if not os.path.isfile(path):
        raise ConfigError(f"Nie znaleziono pliku konfiguracyjnego: {path}")
    with open(path, encoding="utf-8") as file:
        try:
            data = yaml.safe_load(file)
        except yaml.YAMLError as error:
            raise ConfigError(f"{path}: błąd składni YAML: {error}") from error
    return data


# --- Budowanie sekcji ---

def _resolve_path(
    path: str,
    config_dir: str,
) -> str:
    """Zwraca ścieżkę bezwzględną; ścieżkę względną liczy od katalogu configu."""
    if os.path.isabs(path):
        resolved = path
    else:
        resolved = os.path.normpath(os.path.join(config_dir, path))
    return resolved


def _build_profile(
    name: str,
    data: object,
) -> _model.LlmProfile:
    """Sprawdza jeden profil modelu i zwraca go jako `LlmProfile`."""
    where = f"llm.profiles.{name}"
    data = _check_mapping(data, where)
    _check_keys(data, ["provider", "model", "api_key_env", "base_url_env"], ["params"], where)
    params = _check_mapping(data.get("params", {}), f"{where}.params")
    profile = _model.LlmProfile(
        name=name,
        provider=data["provider"],
        model=data["model"],
        api_key_env=data["api_key_env"],
        base_url_env=data["base_url_env"],
        params=dict(params),
    )
    return profile


def _build_llm(
    data: object,
) -> _model.LlmConfig:
    """Sprawdza sekcję `llm` (profile, przypisanie agentów, limity) i zwraca `LlmConfig`."""
    data = _check_mapping(data, "llm")
    _check_keys(data, ["profiles", "agents", "max_concurrency", "form_fix_attempts"], [], "llm")
    profiles = {}
    for name, profile_data in _check_mapping(data["profiles"], "llm.profiles").items():
        profiles[name] = _build_profile(name, profile_data)
    agents = _check_mapping(data["agents"], "llm.agents")
    for agent, profile_name in agents.items():
        if profile_name not in profiles:
            raise ConfigError(
                f"llm.agents.{agent}: nieznany profil '{profile_name}'. "
                f"Dostępne profile: {', '.join(profiles)}."
            )
    llm = _model.LlmConfig(
        profiles=profiles,
        agents=dict(agents),
        max_concurrency=data["max_concurrency"],
        form_fix_attempts=data["form_fix_attempts"],
    )
    return llm


def _build_paths(
    data: object,
    config_dir: str,
) -> _model.PathsConfig:
    """Sprawdza sekcję `paths` i zwraca ścieżki bezwzględne jako `PathsConfig`."""
    data = _check_mapping(data, "paths")
    _check_keys(data, ["prompts", "formats", "knowledge"], [], "paths")
    paths = _model.PathsConfig(
        prompts=_resolve_path(data["prompts"], config_dir),
        formats=_resolve_path(data["formats"], config_dir),
        knowledge=_resolve_path(data["knowledge"], config_dir),
    )
    return paths


def _build_team(
    data: object,
    config_dir: str,
) -> _model.TeamConfig:
    """Sprawdza sekcję `team` i zwraca ścieżkę bezwzględną katalogu warstwy zespołu oraz nazwę promptu w wynikach.

    Uwaga: `prompt_output_name` jest opcjonalny (domyślnie `AGENTS.md`); musi być samą nazwą pliku `.md`.
    """
    data = _check_mapping(data, "team")
    _check_keys(data, ["dir"], ["prompt_output_name"], "team")
    name = data.get("prompt_output_name", "AGENTS.md")
    if not isinstance(name, str) or not name.endswith(".md") or "/" in name or "\\" in name:
        raise ConfigError(f"team.prompt_output_name: oczekiwano samej nazwy pliku z rozszerzeniem .md, jest: {name!r}.")
    team = _model.TeamConfig(dir=_resolve_path(data["dir"], config_dir), prompt_output_name=name)
    return team


def _string_list(
    data: object,
    where: str,
) -> list[str]:
    """Sprawdza, że wartość jest listą napisów, i ją zwraca."""
    if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
        raise ConfigError(f"{where}: oczekiwana lista napisów")
    items = list(data)
    return items


def _build_scan(
    data: object,
) -> _model.ScanConfig:
    """Sprawdza sekcję `scan`: pomijane nazwy, wzorce ról, pliki-sekrety i wzorce wartości (grupa `wartosc`)."""
    data = _check_mapping(data, "scan")
    _check_keys(data, ["ignore", "roles", "secret_files", "secret_values"], [], "scan")
    values = _string_list(data["secret_values"], "scan.secret_values")
    for index, pattern in enumerate(values):
        where = f"scan.secret_values[{index}]"
        try:
            compiled = re.compile(pattern)
        except re.error as error:
            raise ConfigError(f"{where}: złe wyrażenie regularne ({error}): {pattern}") from error
        if "wartosc" not in compiled.groupindex:
            raise ConfigError(f"{where}: wyrażenie musi mieć grupę (?P<wartosc>...) - maskowana jest tylko ona: {pattern}")
    scan = _model.ScanConfig(
        secret_files=_string_list(data["secret_files"], "scan.secret_files"),
        secret_values=values,
        ignore=_string_list(data["ignore"], "scan.ignore"),
        roles=_build_roles(data["roles"]),
    )
    return scan


def _build_roles(
    data: object,
) -> dict[str, list[str]]:
    """Sprawdza `scan.roles`: wymagane klucze config, launch, dependency, doc, każdy z listą wzorców."""
    data = _check_mapping(data, "scan.roles")
    _check_keys(data, list(_ROLE_KEYS), [], "scan.roles")
    roles = {key: _string_list(data[key], f"scan.roles.{key}") for key in _ROLE_KEYS}
    return roles


def _build_analysis(
    data: object,
) -> _model.AnalysisConfig:
    """Sprawdza sekcję `analysis`: `chunk_lines` i `max_file_size_kb` (co najmniej 20), `review_rounds` (co najmniej 0)."""
    data = _check_mapping(data, "analysis")
    _check_keys(data, ["chunk_lines", "max_file_size_kb", "review_rounds"], [], "analysis")
    for key, minimum in (("chunk_lines", 20), ("max_file_size_kb", 20), ("review_rounds", 0)):
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ConfigError(f"analysis.{key}: oczekiwano liczby całkowitej co najmniej {minimum}, a jest: {value!r}.")
    analysis = _model.AnalysisConfig(
        chunk_lines=data["chunk_lines"], max_file_size_kb=data["max_file_size_kb"], review_rounds=data["review_rounds"],
    )
    return analysis


def _build_questions(
    data: object,
) -> _model.QuestionsConfig:
    """Sprawdza sekcję `questions`: `examiner` (prawda/fałsz), `per_file` (liczba całkowita co najmniej 1)."""
    data = _check_mapping(data, "questions")
    _check_keys(data, ["examiner", "per_file"], [], "questions")
    if not isinstance(data["examiner"], bool):
        raise ConfigError(f"questions.examiner: oczekiwano true albo false, a jest: {data['examiner']!r}.")
    per_file = data["per_file"]
    if isinstance(per_file, bool) or not isinstance(per_file, int) or per_file < 1:
        raise ConfigError(f"questions.per_file: oczekiwano liczby całkowitej co najmniej 1, a jest: {per_file!r}.")
    questions = _model.QuestionsConfig(examiner=data["examiner"], per_file=per_file)
    return questions


def _check_number(
    value: object,
    where: str,
) -> float:
    """Zwraca wartość jako liczbę; tekst albo wartość logiczna daje `ConfigError`."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{where}: oczekiwano liczby, a jest: {value!r}.")
    number = float(value)
    return number


def _build_pricing(
    data: object,
) -> dict[str, _model.Pricing]:
    """Sprawdza opcjonalną sekcję `pricing` (model → ceny za milion tokenów)."""
    pricing = {}
    for model_name, prices in _check_mapping(data, "pricing").items():
        where = f"pricing.{model_name}"
        prices = _check_mapping(prices, where)
        _check_keys(prices, ["input_per_mtok", "output_per_mtok"], [], where)
        pricing[model_name] = _model.Pricing(
            input_per_mtok=_check_number(prices["input_per_mtok"], f"{where}.input_per_mtok"),
            output_per_mtok=_check_number(prices["output_per_mtok"], f"{where}.output_per_mtok"),
        )
    return pricing


# --- Wczytanie configu ---

def load_config(
    path: str,
) -> _model.Config:
    """Wczytuje plik konfiguracyjny, sprawdza go i zwraca jako `Config`.

    Po co: cały program dostaje ustawienia w jednym, sprawdzonym obiekcie, a każdy
    błąd configu jest zgłaszany na starcie jednym czytelnym komunikatem (`ConfigError`).

    Uwaga: zatrzymuje się na pierwszym błędzie. Nie sprawdza, czy katalogi z `paths`
    istnieją, ani nie czyta zmiennych środowiskowych - robią to moduły, które ich używają.
    """
    config_path = os.path.abspath(path)
    config_dir = os.path.dirname(config_path)
    file_name = os.path.basename(config_path)
    data = _check_mapping(_read_yaml(config_path), file_name)
    _check_keys(data, ["llm", "paths", "team", "scan", "analysis", "questions"], ["pricing"], file_name)
    config = _model.Config(
        config_dir=config_dir,
        llm=_build_llm(data["llm"]),
        paths=_build_paths(data["paths"], config_dir),
        team=_build_team(data["team"], config_dir),
        scan=_build_scan(data["scan"]),
        pricing=_build_pricing(data.get("pricing", {})),
        analysis=_build_analysis(data["analysis"]),
        questions=_build_questions(data["questions"]),
    )
    return config
