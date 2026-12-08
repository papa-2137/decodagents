"""Katalog wyników robota: przygotowanie na start przebiegu i bezpieczny zapis plików.

Istnieje, bo program pisze w cudzym miejscu - w katalogu analizowanego robota. Kasuje wyłącznie katalog,
który sam wcześniej utworzył i oznaczył plikiem-znacznikiem, sprawdza prawo zapisu przed czymkolwiek innym
i nie pozwala zapisać pliku poza katalogiem wyników (zasada architektury 8 z `AGENTS.md`).
Układ wyniku: `<robot>/decodagents_notes/` z plikami `index.md`, `starting_prompt.md` i katalogiem `notatki/`;
znacznik leży w `notatki/`, więc tylko ten katalog jest czyszczony przy kolejnym uruchomieniu.
Warstwa: rdzeń; używany przez `DecodagentsRun` i przez moduły zapisujące wyniki.
"""

import os
import shutil

import decodagents.tools as _tools


# --- Błąd ---

class OutputError(Exception):
    """Błąd katalogu wyników, z komunikatem napisanym dla użytkownika programu.

    Po co: pozwala zatrzymać program na starcie czytelnym komunikatem (katalog obcy, brak prawa zapisu),
    zanim padnie pierwsze wywołanie modelu, i pokazać go na ekranie bez tracebacku.
    """


# --- OutputDir ---

class OutputDir:
    """Katalog wyników `<robot>/decodagents_notes/`: przygotowuje go na start przebiegu i zapisuje w nim pliki.

    Po co: jedno miejsce, które decyduje, co wolno usunąć (tylko to, co program sam utworzył i oznaczył
    znacznikiem), i które nie wypuści zapisu poza katalog wyników.

    Uwaga: to klasa usługowa z trzema metodami publicznymi (`prepare`, `write_text`, `copy_starting_prompt`),
    więc nie ma `run()`. Kolejność użycia: najpierw `prepare()`, potem zapisy. Konstruktor niczego nie robi
    na dysku. Parametr `project_root` to katalog analizowanego robota; musi istnieć.
    """

    def __init__(
        self,
        project_root: str,
    ) -> None:
        # Katalog robota (ścieżka bezwzględna) i katalog wyników w nim
        self.project_root = os.path.abspath(project_root)
        self.output_dir = os.path.join(self.project_root, "decodagents_notes")

        # Katalog notatek ze znacznikiem: tylko on jest czyszczony przy kolejnym uruchomieniu
        self.notes_dir = os.path.join(self.output_dir, "notatki")
        self.marker_file_path = os.path.join(self.notes_dir, ".decodagents_output")

    # --- Przygotowanie katalogu ---

    def prepare(
        self,
    ) -> None:
        """Przygotowuje katalog wyników do nowego przebiegu: sprawdza go, tworzy, oznacza znacznikiem i czyści notatki.

        Katalog nowy albo pusty dostaje katalog `notatki/` ze znacznikiem. Katalog ze znacznikiem ma
        wyczyszczony katalog `notatki/` (znacznik zostaje). Katalog z zawartością, ale bez znacznika
        (także wyniki starszej wersji programu), albo plik w miejscu katalogu daje `OutputError`
        i wtedy niczego nie usuwamy. Pliki `index.md` i `starting_prompt.md` na górze nie są usuwane,
        tylko nadpisywane przy zapisie.

        Po co: każdy przebieg zaczyna od czystego katalogu notatek, a program nigdy nie usunie czegoś,
        czego sam nie utworzył.

        Uwaga: prawo zapisu jest sprawdzane (zapis znacznika) przed czyszczeniem, więc przy braku prawa
        zapisu nic nie zostaje usunięte.
        """
        self._check_project_root()
        self._check_output_dir_is_ours()
        self._create_notes_dir()
        self._write_marker()
        self._clear_notes_dir()

    def _check_project_root(
        self,
    ) -> None:
        """Sprawdza, czy katalog robota istnieje; gdy nie, zgłasza `OutputError`.

        Katalogu robota nie tworzymy, bo błędna ścieżka nie może zostawić katalogu wyników w przypadkowym miejscu.
        Czyta: `project_root`.
        """
        # Katalog robota musi być istniejącym katalogiem.
        if not os.path.isdir(self.project_root):
            raise OutputError(f"Nie znaleziono katalogu robota: {self.project_root}")

    def _check_output_dir_is_ours(
        self,
    ) -> None:
        """Sprawdza, czy w miejscu katalogu wyników można pracować; gdy nie, zgłasza `OutputError` i niczego nie zmienia.

        Można, gdy katalogu nie ma, gdy jest pusty (zostanie przejęty) albo gdy zawiera znacznik
        (to wynik poprzedniego uruchomienia). Nie można, gdy w tym miejscu leży plik albo gdy katalog ma
        zawartość, ale nie ma znacznika.
        Czyta: `output_dir`, `marker_file_path`.
        """
        # W miejscu katalogu wyników nie może leżeć plik.
        if os.path.exists(self.output_dir) and not os.path.isdir(self.output_dir):
            raise OutputError(f"W miejscu katalogu wyników jest plik: {self.output_dir}")

        # Zawartość katalogu wyników; pusta lista, gdy go jeszcze nie ma.
        existing_names_lst = []

        # Gdy katalog wyników istnieje, odczytujemy jego zawartość.
        if os.path.isdir(self.output_dir):
            existing_names_lst = os.listdir(self.output_dir)

        # Informacja, czy w katalogu notatek jest znacznik poprzedniego uruchomienia.
        has_marker = os.path.isfile(self.marker_file_path)

        # Katalog z zawartością, ale bez znacznika, jest obcy: nie wolno go czyścić ani w nim pisać.
        if existing_names_lst and not has_marker:
            marker_relative_path = os.path.relpath(self.marker_file_path, self.output_dir)
            raise OutputError(
                f"Katalog wyników nie jest pusty i nie został utworzony przez ten program "
                f"(brak pliku {marker_relative_path}): {self.output_dir}. Niczego nie usunięto - "
                f"przenieś ten katalog albo usuń go ręcznie (tak jest np. z wynikami starszej wersji programu) "
                f"i uruchom program ponownie."
            )

    def _create_notes_dir(
        self,
    ) -> None:
        """Tworzy katalog notatek razem z katalogiem wyników; już istniejące katalogi nie są błędem.

        Czyta: `notes_dir`.
        """
        # Utworzenie katalogów; błąd systemu (np. brak uprawnień) zamieniamy na czytelny komunikat.
        try:
            os.makedirs(self.notes_dir, exist_ok=True)
        except OSError as os_error:
            raise OutputError(f"Nie można utworzyć katalogu wyników: {self.notes_dir} ({os_error})") from os_error

    def _write_marker(
        self,
    ) -> None:
        """Zapisuje plik-znacznik w katalogu notatek; przy okazji sprawdza prawo zapisu w katalogu wyników.

        Czyta: `marker_file_path`, `notes_dir`.
        """
        # Treść znacznika wyjaśnia człowiekowi, do czego służy plik.
        marker_text = "Katalog wyników decodagents. Zawartość tego katalogu jest usuwana przy każdym uruchomieniu.\n"

        # Zapis znacznika; brak prawa zapisu zamieniamy na czytelny komunikat.
        try:
            with open(self.marker_file_path, "w", encoding="utf-8", newline="\n") as marker_file:
                marker_file.write(marker_text)
        except OSError as os_error:
            raise OutputError(f"Brak prawa zapisu w katalogu wyników: {self.notes_dir} ({os_error})") from os_error

    def _clear_notes_dir(
        self,
    ) -> None:
        """Usuwa z katalogu notatek wszystko oprócz znacznika.

        Czyta: `notes_dir`, `marker_file_path`.
        """
        # Nazwa znacznika, który ma zostać w katalogu.
        marker_file_name = os.path.basename(self.marker_file_path)

        # Usunięcie pozostałych plików i katalogów; błąd systemu (np. plik otwarty w innym programie) zamieniamy na czytelny komunikat.
        try:
            for entry_name in os.listdir(self.notes_dir):
                # Wszystko poza znacznikiem jest usuwane.
                if entry_name != marker_file_name:
                    entry_path = os.path.join(self.notes_dir, entry_name)
                    self._remove_entry(entry_path)
        except OSError as os_error:
            raise OutputError(
                f"Nie można wyczyścić katalogu wyników: {self.notes_dir} ({os_error}). "
                f"Sprawdź, czy żaden plik z wyników nie jest otwarty w innym programie."
            ) from os_error

    def _remove_entry(
        self,
        entry_path: str,
    ) -> None:
        """Usuwa jeden plik, dowiązanie albo katalog razem z całą jego zawartością."""
        # Katalog (ale nie dowiązanie do katalogu) usuwamy z zawartością, plik i dowiązanie pojedynczo.
        entry_is_directory = os.path.isdir(entry_path) and not os.path.islink(entry_path)
        if entry_is_directory:
            shutil.rmtree(entry_path)
        else:
            os.remove(entry_path)

    # --- Zapis plików ---

    def write_text(
        self,
        relative_path: str,
        text_to_write: str,
    ) -> str:
        """Zapisuje tekst w UTF-8 pod ścieżką względną w katalogu wyników i zwraca pełną ścieżkę pliku.

        Brakujące podkatalogi tworzy (np. `notatki/pliki/src/omni_page.py.md`).

        Po co: jedno miejsce zapisu wyników, które nie wypuści pliku poza katalog wyników
        (przez `..` ani przez ścieżkę bezwzględną zbudowaną z nazwy pliku robota).

        Uwaga: końce linii są zawsze `\\n`, niezależnie od systemu, więc pliki są takie same wszędzie.
        Ścieżka wychodząca poza katalog wyników (albo będąca samym katalogiem) kończy się `OutputError`.
        Czyta: `output_dir`.
        """
        # Pełna ścieżka pliku wewnątrz katalogu wyników; ścieżka wychodząca poza katalog zamieniamy na czytelny komunikat.
        try:
            file_path = _tools.safe_join(self.output_dir, relative_path)
        except ValueError as path_error:
            raise OutputError(f"Ścieżka wychodzi poza katalog wyników: {relative_path}") from path_error

        # Utworzenie brakujących podkatalogów.
        file_directory = os.path.dirname(file_path)
        os.makedirs(file_directory, exist_ok=True)

        # Zapis tekstu w UTF-8 z końcami linii `\n`.
        with open(file_path, "w", encoding="utf-8", newline="\n") as output_file:
            output_file.write(text_to_write)

        return file_path

    def copy_starting_prompt(
        self,
        template_path: str,
    ) -> str:
        """Kopiuje szablon `starting_prompt.md` na górę katalogu wyników i zwraca ścieżkę skopiowanego pliku.

        Po co: przyszły model (np. w kilocode) dostaje od pierwszej wiadomości zasady pracy na notatkach:
        od czego zacząć, jak podawać źródła, czego nie zgadywać.

        Uwaga: to kopia bez podstawień - w treści nic nie jest zmieniane poza usunięciem komentarzy dla
        dewelopera (`<!-- dev: ... -->`), które są tylko w szablonie. Brak szablonu kończy się `OutputError`.
        """
        # Szablon musi istnieć; bez niego wynik byłby niekompletny.
        if not os.path.isfile(template_path):
            raise OutputError(f"Nie znaleziono szablonu starting_prompt.md: {template_path}")

        # Odczyt szablonu, usunięcie z niego komentarzy dla dewelopera i zapis treści w katalogu wyników.
        template_text = _tools.read_text_safe(template_path)
        text_for_model = _tools.remove_dev_comments(template_text)
        copied_file_path = self.write_text("starting_prompt.md", text_for_model)
        return copied_file_path
