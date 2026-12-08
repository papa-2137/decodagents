"""Wczytywanie ustawień programu z pliku `config.yaml`.

Istnieje, żeby program miał jedno miejsce ustawień i dostawał je od razu sprawdzone: literówka
w nazwie klucza, brakująca wartość albo agent przypisany do nieistniejącego profilu modelu kończą się
czytelnym błędem na starcie programu, a nie w połowie przebiegu, po kosztownych wywołaniach modelu.
Ścieżki względne są liczone od katalogu, w którym leży plik konfiguracyjny, więc program działa tak
samo uruchomiony z dowolnego miejsca.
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

    Po co: cały program dostaje ustawienia w jednym obiekcie, w którym każdy klucz jest już
    sprawdzony pod względem obecności i typu wartości, a każdy błąd zgłasza jednym czytelnym
    komunikatem (`ConfigError`) z nazwą miejsca w configu, np. `llm.profiles.small.model`.

    Uwaga: to jedyny feature, którego wynikiem są atrybuty obiektu, a nie wartość zwrócona przez
    `run()` - ustawienia czytają wszystkie pozostałe klasy. Praca zatrzymuje się na pierwszym
    znalezionym błędzie. Klasa nie sprawdza, czy katalog wiedzy istnieje na dysku, i nie odczytuje
    wartości zmiennych środowiskowych, których nazwy są zapisane w profilach modeli - robią to
    moduły, które z nich korzystają.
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

        # analysis: limity wielkości plików i danych podawanych modelowi
        self.chunk_lines = None
        self.max_file_size_kb = None
        self.cross_input_chars = None

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Wczytuje plik `config.yaml` i zapisuje wartości z jego sekcji w atrybutach obiektu.

        Po kolei czyta sekcje `llm`, `paths`, `technologies`, `scan` i `analysis`. Przy pierwszym
        brakującym kluczu, kluczu spoza listy dozwolonych albo wartości złego typu przerywa pracę
        wyjątkiem `ConfigError` z opisem miejsca błędu. Na końcu upewnia się, że każdy agent jest
        przypisany do istniejącego profilu modelu, zamienia ścieżkę względną na bezwzględną i wylicza katalogi
        szablonów wyników (`formaty/`) i promptów agentów (`prompts/`) leżące obok pliku configu.
        Po `run()` atrybuty ustawień są gotowe do odczytu przez resztę programu.
        """
        self._read_yaml()
        self._read_llm()
        self._read_paths()
        self._read_technologies()
        self._read_scan()
        self._read_analysis()
        self._check_agents_profiles()
        self._resolve_paths()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _read_yaml(
        self,
    ) -> None:
        """Wczytuje plik konfiguracyjny z dysku i rozbija go na klucze najwyższego poziomu.

        Zgłasza błąd, gdy plik nie istnieje, gdy ma błąd składni YAML, gdy jego treść nie jest zbiorem
        kluczy z wartościami albo gdy na najwyższym poziomie brakuje któregoś z kluczy `llm`, `paths`,
        `technologies`, `scan`, `analysis` lub jest klucz spoza tej listy.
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

        # Sprawdzenie, czy treść pliku jest zbiorem kluczy z wartościami (a nie np. pustym plikiem albo listą).
        config_file_name = os.path.basename(self.config_path)
        self.config_content_dic = self._check_mapping(loaded_yaml, config_file_name)

        # Sprawdzenie, czy na najwyższym poziomie pliku są klucze llm, paths, technologies, scan, analysis i nie ma innych.
        required_top_level_keys_lst = ["llm", "paths", "technologies", "scan", "analysis"]
        no_optional_keys_lst = []
        self._check_keys(
            self.config_content_dic,
            required_top_level_keys_lst,
            no_optional_keys_lst,
            config_file_name,
        )

    def _read_llm(
        self,
    ) -> None:
        """Czyta sekcję `llm`: profile modeli, przypisanie agentów do profili i limity wywołań.

        Sprawdza, czy sekcja ma klucze `profiles`, `agents`, `max_concurrency` i `form_fix_attempts`,
        czy każdy profil jest poprawny (szczegóły w `_read_profile`), czy nazwa profilu przypisana
        każdemu agentowi jest niepustym napisem oraz czy `max_concurrency` jest liczbą całkowitą
        co najmniej 1, a `form_fix_attempts` liczbą całkowitą co najmniej 0. To, czy profil
        przypisany agentowi istnieje, rozstrzyga dopiero `_check_agents_profiles`.
        Wypełnia: `llm_profiles_dic`, `llm_agents_dic`, `max_concurrency`, `form_fix_attempts`.
        Czyta: `config_content_dic`.
        """
        # Sprawdzenie, czy sekcja llm jest zbiorem kluczy z wartościami.
        config_content_llm = self.config_content_dic["llm"]
        llm_section_dic = self._check_mapping(config_content_llm, "llm")

        # Sprawdzenie, czy sekcja llm ma klucze profiles, agents, max_concurrency, form_fix_attempts i nie ma innych.
        required_llm_keys_lst = ["profiles", "agents", "max_concurrency", "form_fix_attempts"]
        no_optional_keys_lst = []
        self._check_keys(llm_section_dic, required_llm_keys_lst, no_optional_keys_lst, "llm")

        # Sprawdzenie, czy llm.profiles jest zbiorem profili (nazwa profilu -> jego ustawienia).
        llm_section_profiles = llm_section_dic["profiles"]
        profiles_section_dic = self._check_mapping(llm_section_profiles, "llm.profiles")

        # Każdy profil modelu jest sprawdzany osobno i zapisywany pod swoją nazwą.
        for profile_name, profile_content in profiles_section_dic.items():
            self.llm_profiles_dic[profile_name] = self._read_profile(profile_name, profile_content)

        # Sprawdzenie, czy llm.agents jest zbiorem przypisań (nazwa agenta -> nazwa profilu).
        llm_section_agents = llm_section_dic["agents"]
        agents_section_dic = self._check_mapping(llm_section_agents, "llm.agents")

        # Dla każdego agenta zapisujemy nazwę profilu, który ma on używać (czy profil istnieje, sprawdzamy później).
        for agent_name, assigned_profile_name in agents_section_dic.items():
            self.llm_agents_dic[agent_name] = self._check_text(assigned_profile_name, f"llm.agents.{agent_name}")

        # Sprawdzenie, czy max_concurrency jest liczbą całkowitą co najmniej 1, a form_fix_attempts liczbą całkowitą co najmniej 0.
        llm_section_max_concurrency = llm_section_dic["max_concurrency"]
        llm_section_form_fix_attempts = llm_section_dic["form_fix_attempts"]
        self.max_concurrency = self._check_int(llm_section_max_concurrency, "llm.max_concurrency", 1)
        self.form_fix_attempts = self._check_int(llm_section_form_fix_attempts, "llm.form_fix_attempts", 0)

    def _read_profile(
        self,
        profile_name: str,
        profile_content: object,
    ) -> dict:
        """Czyta jeden profil modelu z sekcji `llm.profiles` i zwraca go jako słownik.

        Sprawdza, czy profil ma klucze `provider`, `model`, `api_key_env` i `base_url_env` (opcjonalnie
        `params`), czy dostawca jest jednym z obsługiwanych (na razie tylko `openai_compatible`), czy
        model oraz nazwy zmiennych środowiskowych są niepustymi napisami i czy `params` jest zbiorem
        kluczy z wartościami. Gdy `params` nie ma, zwrócony słownik ma pustą wartość `params`.
        Nie wypełnia atrybutów - zwraca wynik wołającemu.
        """
        # Sprawdzenie, czy profil jest zbiorem kluczy z wartościami.
        config_location = f"llm.profiles.{profile_name}"
        profile_section_dic = self._check_mapping(profile_content, config_location)

        # Sprawdzenie, czy profil ma klucze provider, model, api_key_env, base_url_env, a z opcjonalnych tylko params.
        required_profile_keys_lst = ["provider", "model", "api_key_env", "base_url_env"]
        optional_profile_keys_lst = ["params"]
        self._check_keys(profile_section_dic, required_profile_keys_lst, optional_profile_keys_lst, config_location)

        # Pobranie dostawcy modelu z profilu i listy dostawców obsługiwanych przez program.
        supported_providers_lst = ["openai_compatible"]
        profile_provider = profile_section_dic["provider"]

        # Dostawca modelu musi być jednym z obsługiwanych przez program.
        if profile_provider not in supported_providers_lst:
            raise ConfigError(
                f"{config_location}.provider: nieznany dostawca {profile_provider!r}. "
                f"Dozwoleni dostawcy: {', '.join(supported_providers_lst)}."
            )

        # Pobranie pól profilu i sprawdzenie, czy params (jeśli jest) jest zbiorem kluczy z wartościami.
        profile_model = profile_section_dic["model"]
        profile_api_key_env = profile_section_dic["api_key_env"]
        profile_base_url_env = profile_section_dic["base_url_env"]
        no_model_params_dic = {}
        profile_params = profile_section_dic.get("params", no_model_params_dic)
        model_params_dic = self._check_mapping(profile_params, f"{config_location}.params")

        # Zbudowanie profilu; model i nazwy zmiennych środowiskowych muszą być niepustymi napisami.
        checked_profile_dic = {
            "provider": profile_provider,
            "model": self._check_text(profile_model, f"{config_location}.model"),
            "api_key_env": self._check_text(profile_api_key_env, f"{config_location}.api_key_env"),
            "base_url_env": self._check_text(profile_base_url_env, f"{config_location}.base_url_env"),
            "params": dict(model_params_dic),
        }
        return checked_profile_dic

    def _read_paths(
        self,
    ) -> None:
        """Czyta sekcję `paths`: ścieżkę katalogu z bazą wiedzy zespołu.

        Sprawdza, czy sekcja ma klucz `wiedza` i czy jego wartość jest niepustym napisem.
        Ścieżkę zapisuje tak, jak jest w pliku; na bezwzględną zamienia ją dopiero `_resolve_paths`.
        Wypełnia: `knowledge_dir`. Czyta: `config_content_dic`.
        """
        # Sprawdzenie, czy sekcja paths jest zbiorem kluczy z wartościami.
        config_content_paths = self.config_content_dic["paths"]
        paths_section_dic = self._check_mapping(config_content_paths, "paths")

        # Sprawdzenie, czy sekcja paths ma klucz wiedza i nie ma innych kluczy.
        required_paths_keys_lst = ["wiedza"]
        no_optional_keys_lst = []
        self._check_keys(paths_section_dic, required_paths_keys_lst, no_optional_keys_lst, "paths")

        # Sprawdzenie, czy ścieżka wiedza jest niepustym napisem, i zapisanie jej tak, jak jest w pliku.
        paths_section_wiedza = paths_section_dic["wiedza"]
        self.knowledge_dir = self._check_text(paths_section_wiedza, "paths.wiedza")

    def _read_technologies(
        self,
    ) -> None:
        """Czyta listę `technologies`: nazwy technologii robotów, które program ma obsługiwać.

        Sprawdza, czy wartość jest listą napisów i czy lista ma co najmniej jedną nazwę (bez żadnej
        technologii program nie miałby czego analizować). To, czy dla nazwy istnieje plik
        `technologies/<nazwa>.py`, rozstrzyga moduł wczytujący technologie.
        Wypełnia: `technologies_lst`. Czyta: `config_content_dic`.
        """
        # Sprawdzenie, czy technologies jest listą napisów.
        config_content_technologies = self.config_content_dic["technologies"]
        technology_names_lst = self._check_text_list(config_content_technologies, "technologies")

        # Pusta lista nie jest dozwolona, bo program musi znać co najmniej jedną technologię.
        if not technology_names_lst:
            raise ConfigError("technologies: potrzebna co najmniej jedna technologia, np. [python].")

        # Zapisanie sprawdzonej listy nazw technologii.
        self.technologies_lst = technology_names_lst

    def _read_scan(
        self,
    ) -> None:
        """Czyta sekcję `scan`: ustawienia skanera plików analizowanego projektu.

        Sprawdza, czy sekcja ma klucze `ignore`, `roles`, `secret_files` i `secret_values` oraz czy
        `ignore` i `secret_files` są listami napisów (wzorców nazw plików). Role plików i wzorce
        wartości-sekretów mają własne sprawdzenia w `_read_roles` i `_read_secret_patterns`.
        Wypełnia: `scan_ignore_lst`, `scan_roles_dic`, `secret_files_lst`, `secret_values_lst`.
        Czyta: `config_content_dic`.
        """
        # Sprawdzenie, czy sekcja scan jest zbiorem kluczy z wartościami.
        config_content_scan = self.config_content_dic["scan"]
        scan_section_dic = self._check_mapping(config_content_scan, "scan")

        # Sprawdzenie, czy sekcja scan ma klucze ignore, roles, secret_files, secret_values i nie ma innych.
        required_scan_keys_lst = ["ignore", "roles", "secret_files", "secret_values"]
        no_optional_keys_lst = []
        self._check_keys(scan_section_dic, required_scan_keys_lst, no_optional_keys_lst, "scan")

        # Pobranie wartości czterech kluczy sekcji scan.
        scan_section_ignore = scan_section_dic["ignore"]
        scan_section_roles = scan_section_dic["roles"]
        scan_section_secret_files = scan_section_dic["secret_files"]
        scan_section_secret_values = scan_section_dic["secret_values"]

        # Sprawdzenie i zapisanie: ignore i secret_files muszą być listami napisów, role i wzorce sekretów mają własne sprawdzenia.
        self.scan_ignore_lst = self._check_text_list(scan_section_ignore, "scan.ignore")
        self.scan_roles_dic = self._read_roles(scan_section_roles)
        self.secret_files_lst = self._check_text_list(scan_section_secret_files, "scan.secret_files")
        self.secret_values_lst = self._read_secret_patterns(scan_section_secret_values)

    def _read_roles(
        self,
        roles_content: object,
    ) -> dict:
        """Czyta sekcję `scan.roles` i zwraca słownik: rola pliku -> lista wzorców nazw plików.

        Sprawdza, czy sekcja ma wszystkie cztery role (`dependency`, `launch`, `config`, `doc`),
        czy nie ma w niej innych kluczy i czy wartość każdej roli jest listą napisów. Zwracany słownik
        ma role w kolejności `dependency`, `launch`, `config`, `doc` - to kolejność dopasowywania,
        w której pierwsze trafienie wygrywa.
        Nie wypełnia atrybutów - zwraca wynik wołającemu.
        """
        # Sprawdzenie, czy scan.roles jest zbiorem kluczy z wartościami.
        roles_section_dic = self._check_mapping(roles_content, "scan.roles")

        # Sprawdzenie, czy scan.roles ma role dependency, launch, config, doc i nie ma innych kluczy.
        role_names_lst = ["dependency", "launch", "config", "doc"]
        no_optional_keys_lst = []
        self._check_keys(roles_section_dic, role_names_lst, no_optional_keys_lst, "scan.roles")

        # Dla każdej roli sprawdzamy, że jej wzorce są listą napisów, i zapisujemy je pod nazwą roli w słowniku wynikowym.
        patterns_by_role_dic = {}
        for role_name in role_names_lst:
            roles_section_role_patterns = roles_section_dic[role_name]
            patterns_by_role_dic[role_name] = self._check_text_list(
                roles_section_role_patterns,
                f"scan.roles.{role_name}",
            )

        return patterns_by_role_dic

    def _read_secret_patterns(
        self,
        secret_patterns_content: object,
    ) -> list:
        """Czyta listę `scan.secret_values` i zwraca ją, gdy każdy wzorzec nadaje się do maskowania.

        Sprawdza, czy wartość jest listą napisów, czy każdy napis jest poprawnym wyrażeniem
        regularnym oraz czy każde wyrażenie ma grupę nazwaną `wartosc` (w nawiasach, jako
        `(?P<wartosc>...)`), bo tylko ta grupa jest zamieniana na `***`, a reszta dopasowania,
        np. nazwa klucza, zostaje w tekście.
        Nie wypełnia atrybutów - zwraca wynik wołającemu.
        """
        # Sprawdzenie, czy scan.secret_values jest listą napisów.
        secret_patterns_lst = self._check_text_list(secret_patterns_content, "scan.secret_values")

        # Każdy wzorzec musi być poprawnym wyrażeniem regularnym i mieć grupę o nazwie wartosc.
        for pattern_index, secret_pattern in enumerate(secret_patterns_lst):
            # Miejsce wzorca w configu, używane w komunikatach o błędach.
            config_location = f"scan.secret_values[{pattern_index}]"

            # Kompilujemy wzorzec; niepoprawne wyrażenie (np. niedomknięty nawias) zgłaszamy z jego treścią.
            try:
                compiled_pattern = re.compile(secret_pattern)
            except re.error as regex_error:
                raise ConfigError(
                    f"{config_location}: złe wyrażenie regularne ({regex_error}): {secret_pattern}"
                ) from regex_error

            # Maskowana jest tylko grupa wartosc, więc wzorzec bez niej niczego by nie zamaskował.
            if "wartosc" not in compiled_pattern.groupindex:
                raise ConfigError(
                    f"{config_location}: wyrażenie musi mieć grupę (?P<wartosc>...) - "
                    f"maskowana jest tylko ona: {secret_pattern}"
                )

        return secret_patterns_lst

    def _read_analysis(
        self,
    ) -> None:
        """Czyta sekcję `analysis`: limity wielkości plików i danych podawanych modelowi.

        Sprawdza, czy sekcja ma klucze `chunk_lines`, `max_file_size_kb` i `cross_input_chars` oraz czy
        każdy jest liczbą całkowitą nie mniejszą niż minimum: 20 dla `chunk_lines` (najwięcej linii
        pliku opisywanych naraz), 20 dla `max_file_size_kb` (największy plik, jaki trafia do modelu)
        i 1000 dla `cross_input_chars` (najwięcej znaków notatek podawanych naraz agentowi przekrojów).
        Wypełnia: `chunk_lines`, `max_file_size_kb`, `cross_input_chars`. Czyta: `config_content_dic`.
        """
        # Sprawdzenie, czy sekcja analysis jest zbiorem kluczy z wartościami.
        config_content_analysis = self.config_content_dic["analysis"]
        analysis_section_dic = self._check_mapping(config_content_analysis, "analysis")

        # Sprawdzenie, czy sekcja analysis ma klucze chunk_lines, max_file_size_kb, cross_input_chars i nie ma innych.
        required_analysis_keys_lst = ["chunk_lines", "max_file_size_kb", "cross_input_chars"]
        no_optional_keys_lst = []
        self._check_keys(analysis_section_dic, required_analysis_keys_lst, no_optional_keys_lst, "analysis")

        # Sprawdzenie, czy chunk_lines i max_file_size_kb są liczbami całkowitymi co najmniej 20, a cross_input_chars co najmniej 1000.
        analysis_section_chunk_lines = analysis_section_dic["chunk_lines"]
        analysis_section_max_file_size_kb = analysis_section_dic["max_file_size_kb"]
        analysis_section_cross_input_chars = analysis_section_dic["cross_input_chars"]
        self.chunk_lines = self._check_int(analysis_section_chunk_lines, "analysis.chunk_lines", 20)
        self.max_file_size_kb = self._check_int(analysis_section_max_file_size_kb, "analysis.max_file_size_kb", 20)
        self.cross_input_chars = self._check_int(
            analysis_section_cross_input_chars,
            "analysis.cross_input_chars",
            1000,
        )

    def _check_agents_profiles(
        self,
    ) -> None:
        """Sprawdza, czy w configu jest co najmniej jeden profil modelu i czy każdy agent wskazuje istniejący profil.

        Błąd mówi, który agent wskazuje nieznany profil, i wymienia nazwy profili zapisanych w
        `llm.profiles`. Nie sprawdza, czy zapisano wszystkich agentów, których program używa.
        Czyta: `llm_profiles_dic`, `llm_agents_dic`.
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

    # --- Sprawdzenia wartości używane przez kilka metod ---

    def _check_mapping(
        self,
        checked_value: object,
        config_location: str,
    ) -> dict:
        """Zwraca wartość z configu, jeśli jest sekcją, czyli zbiorem kluczy z wartościami (`klucz: wartość`).

        Gdy wartością jest coś innego, np. liczba, napis albo lista, zgłasza `ConfigError`
        z nazwą miejsca w configu (`config_location`) i znalezioną wartością.
        """
        # Sekcja w YAML to zbiór kluczy z wartościami; liczba, napis czy lista nie są sekcją.
        if not isinstance(checked_value, dict):
            raise ConfigError(f"{config_location}: oczekiwano sekcji z kluczami, a jest: {checked_value!r}.")

        return checked_value

    def _check_keys(
        self,
        section_content_dic: dict,
        required_keys_lst: list,
        optional_keys_lst: list,
        config_location: str,
    ) -> None:
        """Sprawdza, czy sekcja ma wszystkie wymagane klucze i nie ma kluczy spoza listy dozwolonych.

        Dozwolone są klucze wymagane i opcjonalne. Pierwszy brakujący klucz wymagany albo pierwszy
        klucz nieznany (np. literówka w nazwie) kończy się `ConfigError`, którego komunikat
        podaje miejsce w configu (`config_location`) i wymienia klucze dozwolone.
        """
        # Każdy klucz wymagany musi być zapisany w sekcji.
        for required_key in required_keys_lst:
            # Brakujący klucz kończy się błędem z listą kluczy wymaganych.
            if required_key not in section_content_dic:
                raise ConfigError(
                    f"{config_location}: brak klucza '{required_key}'. "
                    f"Wymagane klucze: {', '.join(required_keys_lst)}."
                )

        # Zebranie wszystkich dozwolonych kluczy: wymaganych i opcjonalnych.
        allowed_keys_lst = required_keys_lst + optional_keys_lst

        # Każdy klucz zapisany w sekcji musi być na liście dozwolonych, inaczej to najpewniej literówka.
        for present_key in section_content_dic:
            # Klucz spoza listy dozwolonych kończy się błędem z listą kluczy dozwolonych.
            if present_key not in allowed_keys_lst:
                raise ConfigError(
                    f"{config_location}: nieznany klucz '{present_key}'. "
                    f"Dozwolone klucze: {', '.join(allowed_keys_lst)}."
                )

    def _check_text(
        self,
        checked_value: object,
        config_location: str,
    ) -> str:
        """Zwraca wartość z configu, jeśli jest napisem, który ma w sobie co najmniej jeden znak niebędący spacją.

        Gdy wartość nie jest napisem (np. liczba albo lista) albo jest pustym napisem, zgłasza
        `ConfigError` z miejscem w configu (`config_location`) i znalezioną wartością.
        """
        # Wartość musi być napisem i nie może być pusta ani składać się z samych spacji.
        if not isinstance(checked_value, str) or not checked_value.strip():
            raise ConfigError(f"{config_location}: oczekiwano niepustego napisu, a jest: {checked_value!r}.")

        return checked_value

    def _check_text_list(
        self,
        checked_value: object,
        config_location: str,
    ) -> list:
        """Zwraca kopię wartości z configu, jeśli jest listą napisów (lista może być pusta).

        Gdy wartość nie jest listą albo któryś jej element nie jest napisem, zgłasza `ConfigError`
        z miejscem w configu (`config_location`) i znalezioną wartością.
        """
        # Wartość musi być listą, a każdy jej element napisem.
        if not isinstance(checked_value, list) or not all(isinstance(list_item, str) for list_item in checked_value):
            raise ConfigError(f"{config_location}: oczekiwana lista napisów, a jest: {checked_value!r}.")

        # Zwracamy kopię listy, żeby zmiana wyniku nie zmieniała wczytanego configu.
        copied_lst = list(checked_value)
        return copied_lst

    def _check_int(
        self,
        checked_value: object,
        config_location: str,
        minimum_value: int,
    ) -> int:
        """Zwraca wartość z configu, jeśli jest liczbą całkowitą nie mniejszą niż `minimum_value`.

        Wartości `true` i `false` nie są uznawane za liczby, choć w Pythonie `bool` jest podtypem `int`.
        Gdy wartość jest inna, zgłasza `ConfigError` z miejscem w configu (`config_location`), wymaganym
        minimum i znalezioną wartością.
        """
        # Wartość musi być liczbą całkowitą (nie true/false) i nie może być mniejsza od minimum.
        if isinstance(checked_value, bool) or not isinstance(checked_value, int) or checked_value < minimum_value:
            raise ConfigError(
                f"{config_location}: oczekiwano liczby całkowitej co najmniej {minimum_value}, "
                f"a jest: {checked_value!r}."
            )

        return checked_value
