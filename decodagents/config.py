"""Wczytywanie ustawień programu z pliku `config.yaml`.

Istnieje, żeby program miał jedno miejsce ustawień i dostawał je od razu sprawdzone w tym, co psuje
przebieg: brakujący klucz, zły kształt sekcji, agent przypisany do nieistniejącego profilu modelu albo
zły wzorzec sekretów kończą się czytelnym błędem na starcie programu, a nie w połowie przebiegu, po
kosztownych wywołaniach modelu. Ścieżki względne są liczone od katalogu, w którym leży plik
konfiguracyjny, więc program działa tak samo uruchomiony z dowolnego miejsca.
Warstwa: rdzeń; ustawienia czytają wszystkie feature'y.
"""

import os
import re

import yaml


# --- Błąd ---

class ConfigError(Exception):
    """Błąd w pliku konfiguracyjnym, z komunikatem napisanym dla użytkownika programu.

    Po co: pozwala odróżnić błąd w configu (do poprawienia przez użytkownika) od błędu w programie
    i pokazać go na ekranie bez tracebacku.
    """


# --- Config ---

class Config:
    """Wczytuje plik `config.yaml` i udostępnia jego ustawienia jako atrybuty obiektu.

    Po co: cały program dostaje ustawienia w jednym obiekcie, a każdy błąd, który psuje przebieg,
    zgłasza jednym czytelnym komunikatem (`ConfigError`).

    Uwaga: to jedyny feature, którego wynikiem są atrybuty obiektu, a nie wartość zwrócona przez
    `run()` - ustawienia czytają wszystkie pozostałe klasy. Sprawdzenia są celowo krótkie: klucz
    spoza listy jest ignorowany, a typy wartości nie są badane (zły typ zwykle kończy się
    `ConfigError` o złym kształcie sekcji albo błędem w miejscu użycia). Sprawdzane jest to, co
    psuje przebieg: obecność kluczy, istnienie profilu agenta, wzorce sekretów, lista technologii
    i limity `chunk_lines` oraz `max_file_size_kb` (zero zapętliłoby kawałki). Klasa nie sprawdza,
    czy katalog wiedzy istnieje na dysku, i nie odczytuje wartości zmiennych środowiskowych, których
    nazwy są zapisane w profilach modeli - robią to moduły, które z nich korzystają.
    """

    def __init__(
        self,
        config_path: str,
    ) -> None:
        self.config_path = os.path.abspath(config_path)
        self.config_dir = os.path.dirname(self.config_path)
        self.config_content_dic = None

        # llm: profile modeli (nazwa -> słownik), przypisanie agentów (agent -> nazwa profilu), limity
        self.llm_profiles_dic = {}
        self.llm_agents_dic = {}
        self.max_concurrency = None
        self.form_fix_attempts = None

        # paths: po run() ścieżka bezwzględna
        self.knowledge_dir = None

        # Stałe miejsca w repozytorium obok config.yaml (bez kluczy w pliku): szablony wyników i prompty agentów; po run() ścieżki bezwzględne
        self.formats_dir = None
        self.prompts_dir = None

        # technologies: nazwy włączonych technologii
        self.technologies_lst = []

        # scan: wzorce pomijania, role plików (rola -> wzorce), pliki-sekrety, wzorce wartości-sekretów
        self.scan_ignore_lst = []
        self.scan_roles_dic = {}
        self.secret_files_lst = []
        self.secret_values_lst = []

        # analysis: limity wielkości plików podawanych modelowi
        self.chunk_lines = None
        self.max_file_size_kb = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Wczytuje plik `config.yaml` i zapisuje wartości z jego sekcji w atrybutach obiektu.

        Czyta plik, przepisuje ustawienia do atrybutów (sprawdzając przy tym kształt sekcji i to, co
        psuje przebieg) i zamienia ścieżki na bezwzględne. Przy pierwszym znalezionym błędzie przerywa
        pracę wyjątkiem `ConfigError` z opisem miejsca błędu. Po `run()` atrybuty ustawień są gotowe
        do odczytu przez resztę programu.
        """
        self._read_yaml()
        self._read_settings()
        self._resolve_paths()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _read_yaml(
        self,
    ) -> None:
        """Wczytuje plik konfiguracyjny z dysku jako zbiór kluczy najwyższego poziomu.

        Zgłasza błąd, gdy plik nie istnieje, gdy ma błąd składni YAML albo gdy jego treść nie jest
        zbiorem kluczy z wartościami (np. pusty plik albo lista).
        Wypełnia: `config_content_dic`. Czyta: `config_path`.
        """
        # Plik konfiguracyjny musi istnieć na dysku.
        if not os.path.isfile(self.config_path):
            raise ConfigError(f"Nie znaleziono pliku konfiguracyjnego: {self.config_path}")

        # Otwieramy plik i wczytujemy go jako YAML.
        with open(self.config_path, encoding="utf-8") as config_file:
            # Błąd składni YAML (np. niedomknięty nawias) zamieniamy na czytelny ConfigError.
            try:
                loaded_yaml = yaml.safe_load(config_file)
            except yaml.YAMLError as yaml_error:
                raise ConfigError(f"{self.config_path}: błąd składni YAML: {yaml_error}") from yaml_error

        # Treść pliku musi być zbiorem kluczy z wartościami (a nie np. pustym plikiem albo listą).
        if not isinstance(loaded_yaml, dict):
            raise ConfigError(f"{self.config_path}: oczekiwano sekcji z kluczami, a jest: {loaded_yaml!r}.")

        self.config_content_dic = loaded_yaml

    def _read_settings(
        self,
    ) -> None:
        """Przepisuje ustawienia z wczytanego pliku do atrybutów i sprawdza je, zamieniając błędy kształtu na `ConfigError`.

        Po co: brakujący klucz (`KeyError`) albo sekcja o złym kształcie (`TypeError`, `AttributeError`,
        np. lista tam, gdzie ma być zbiór kluczy) kończą się jednym czytelnym komunikatem z nazwą
        problemu, a nie tracebackiem. Szczegóły w `_copy_settings` i `_check_settings`.
        """
        # Błędy kształtu wczytanego pliku zamieniamy na ConfigError; błędy ConfigError z sprawdzeń przechodzą dalej bez zmian.
        try:
            self._copy_settings()
            self._check_settings()
        except (KeyError, TypeError, AttributeError) as structure_error:
            raise ConfigError(
                f"{self.config_path}: brak klucza albo zły kształt sekcji ({type(structure_error).__name__}: "
                f"{structure_error}). Porównaj plik z config.yaml z repozytorium."
            ) from structure_error

    def _copy_settings(
        self,
    ) -> None:
        """Przepisuje wartości z sekcji `llm`, `paths`, `technologies`, `scan` i `analysis` do atrybutów obiektu.

        Brakujący klucz zgłasza `KeyError`, a sekcja o złym kształcie `TypeError` albo `AttributeError` -
        zamienia je `_read_settings`. Profil modelu dostaje `params` równe `{}`, gdy ich nie zapisano.
        Wypełnia: wszystkie atrybuty ustawień poza katalogami `formats_dir` i `prompts_dir`.
        Czyta: `config_content_dic`.
        """
        # Sekcja llm: profile modeli (z domyślnymi params), przypisanie agentów i limity wywołań.
        llm_section_dic = self.config_content_dic["llm"]
        profiles_section_dic = llm_section_dic["profiles"]
        no_params_dic = {}

        # Każdy profil zapisujemy pod swoją nazwą tylko z polami, których używa ModelClient.
        for profile_name, profile_dic in profiles_section_dic.items():
            profile_params_dic = profile_dic.get("params", no_params_dic)
            self.llm_profiles_dic[profile_name] = {
                "model": profile_dic["model"],
                "api_key_env": profile_dic["api_key_env"],
                "base_url_env": profile_dic["base_url_env"],
                "params": profile_params_dic,
            }

        # Przypisanie agentów do profili i limity wywołań.
        self.llm_agents_dic = llm_section_dic["agents"]
        self.max_concurrency = llm_section_dic["max_concurrency"]
        self.form_fix_attempts = llm_section_dic["form_fix_attempts"]

        # Sekcje paths i technologies.
        paths_section_dic = self.config_content_dic["paths"]
        self.knowledge_dir = paths_section_dic["wiedza"]
        self.technologies_lst = self.config_content_dic["technologies"]

        # Sekcja scan: wzorce pomijania, role plików, pliki-sekrety i wzorce wartości-sekretów.
        scan_section_dic = self.config_content_dic["scan"]
        self.scan_ignore_lst = scan_section_dic["ignore"]
        self.scan_roles_dic = scan_section_dic["roles"]
        self.secret_files_lst = scan_section_dic["secret_files"]
        self.secret_values_lst = scan_section_dic["secret_values"]

        # Sekcja analysis: limity wielkości plików.
        analysis_section_dic = self.config_content_dic["analysis"]
        self.chunk_lines = analysis_section_dic["chunk_lines"]
        self.max_file_size_kb = analysis_section_dic["max_file_size_kb"]

    def _check_settings(
        self,
    ) -> None:
        """Sprawdza ustawienia, których błąd psuje przebieg: profile agentów, technologie, wzorce sekretów i limity.

        Zgłasza `ConfigError`, gdy nie ma żadnego profilu modelu, agent wskazuje nieistniejący profil,
        lista technologii jest pusta, wzorzec wartości-sekretów nie jest poprawnym wyrażeniem
        regularnym albo nie ma grupy `(?P<wartosc>...)` (tylko ona jest maskowana), albo gdy
        `chunk_lines` lub `max_file_size_kb` nie jest większe od zera (zero zapętliłoby kawałki).
        Czyta: atrybuty ustawień wypełnione przez `_copy_settings`.
        """
        # Bez żadnego profilu nie da się przypisać modelu żadnemu agentowi.
        if not self.llm_profiles_dic:
            raise ConfigError("llm.profiles: potrzebny co najmniej jeden profil modelu.")

        # Nazwa profilu przypisana każdemu agentowi musi być jedną z nazw w llm.profiles.
        for agent_name, assigned_profile_name in self.llm_agents_dic.items():
            # Agent wskazujący profil, którego nie ma w llm.profiles, kończy się błędem z listą profili.
            if assigned_profile_name not in self.llm_profiles_dic:
                raise ConfigError(
                    f"llm.agents.{agent_name}: nieznany profil '{assigned_profile_name}'. "
                    f"Dostępne profile: {', '.join(self.llm_profiles_dic)}."
                )

        # Bez żadnej technologii program nie miałby czego analizować.
        if not self.technologies_lst:
            raise ConfigError("technologies: potrzebna co najmniej jedna technologia, np. [python].")

        # Każdy wzorzec sekretów musi być poprawnym wyrażeniem regularnym z grupą o nazwie wartosc.
        for secret_pattern in self.secret_values_lst:
            # Kompilujemy wzorzec; niepoprawne wyrażenie (np. niedomknięty nawias) zgłaszamy z jego treścią.
            try:
                compiled_pattern = re.compile(secret_pattern)
            except re.error as regex_error:
                raise ConfigError(f"scan.secret_values: złe wyrażenie regularne ({regex_error}): {secret_pattern}") from regex_error

            # Maskowana jest tylko grupa wartosc, więc wzorzec bez niej niczego by nie zamaskował.
            if "wartosc" not in compiled_pattern.groupindex:
                raise ConfigError(f"scan.secret_values: wyrażenie musi mieć grupę (?P<wartosc>...): {secret_pattern}")

        # Limit zero lub ujemny zapętliłby dzielenie na kawałki albo odrzucił każdy plik.
        if self.chunk_lines <= 0 or self.max_file_size_kb <= 0:
            raise ConfigError(
                f"analysis: chunk_lines i max_file_size_kb muszą być większe od zera, "
                f"a są: {self.chunk_lines!r} i {self.max_file_size_kb!r}."
            )

    def _resolve_paths(
        self,
    ) -> None:
        """Zamienia ścieżkę katalogu wiedzy na bezwzględną i wylicza katalogi szablonów wyników i promptów.

        Ścieżka względna katalogu wiedzy jest liczona od katalogu, w którym leży `config.yaml`, a nie od katalogu,
        z którego uruchomiono program; ścieżka bezwzględna zostaje bez zmian. Szablony wyników (`formaty/`)
        i prompty agentów (`prompts/`) leżą w stałych miejscach repozytorium obok `config.yaml`, więc nie mają
        kluczy w pliku - ich ścieżki wynikają tylko z miejsca configu.
        Wypełnia: `formats_dir`, `prompts_dir`. Zmienia: `knowledge_dir`. Czyta: `config_dir`.
        """
        # Ścieżkę względną doklejamy do katalogu configu i normalizujemy (usuwamy kropki i podwójne ukośniki).
        if not os.path.isabs(self.knowledge_dir):
            self.knowledge_dir = os.path.normpath(os.path.join(self.config_dir, self.knowledge_dir))

        # Szablony wyników i prompty agentów leżą w katalogach `formaty` i `prompts` obok configu.
        self.formats_dir = os.path.join(self.config_dir, "formaty")
        self.prompts_dir = os.path.join(self.config_dir, "prompts")
