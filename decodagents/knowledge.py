"""Baza wiedzy zespołu z katalogu `wiedza/`: wiedza ogólna z `index.md`, spis plików wiedzy i odczyt wskazanego pliku.

Istnieje, żeby reszta programu nie znała układu katalogu wiedzy ani sposobu odczytu jego plików. Wiedza ma
dowolną formę (zwykły tekst Markdown w dowolnych podkatalogach) i kod jej nie parsuje: `index.md` to spis plików
z zasadami ogólnymi, który dostaje każdy agent, a pozostałe pliki trafiają tylko tam, gdzie wskaże je plan.
Plik bez treści oznacza brak wiedzy, a nie błąd (notatki zapiszą go jako brak wiedzy).
Warstwa: rdzeń; używany przez agentów i przez kod składający prompty.
"""

import os

import decodagents.tools as _tools


# --- Błąd ---

class KnowledgeError(Exception):
    """Błąd bazy wiedzy (brak katalogu, brak pliku, ścieżka poza katalogiem), z komunikatem dla zespołu.

    Po co: zły katalog wiedzy to błąd ustawień zespołu, a nie modelu - przebieg zatrzymuje się czytelnym
    komunikatem ze ścieżką, zanim padnie pierwsze wywołanie modelu.
    """


# --- KnowledgeBase ---

class KnowledgeBase:
    """Baza wiedzy zespołu: odczyt `index.md`, lista plików wiedzy i treść wskazanego pliku.

    Po co: jedno miejsce, które zna układ katalogu wiedzy i nie wypuści odczytu poza ten katalog
    (planista może wskazać ścieżkę wymyśloną albo z `..`).

    Uwaga: to klasa usługowa z trzema metodami publicznymi (`read_index`, `list_file_paths`, `read_file`),
    więc nie ma `run()`. Konstruktor niczego nie czyta z dysku; każda metoda sprawdza, czy katalog istnieje.
    Pliki są czytane przy każdym wywołaniu, a obiekt nie trzyma stanu wywołania, więc może być wspólny dla wątków.
    Parametr `knowledge_dir` to katalog wiedzy z configu (`paths.wiedza`).
    """

    def __init__(
        self,
        knowledge_dir: str,
    ) -> None:
        # Katalog wiedzy (ścieżka bezwzględna)
        self.knowledge_dir = os.path.abspath(knowledge_dir)

        # Plik z wiedzą ogólną: spis plików i zasady ogólne zespołu
        self.index_file_name = "index.md"
        self.index_file_path = os.path.join(self.knowledge_dir, self.index_file_name)

    # --- Wiedza ogólna ---

    def read_index(
        self,
    ) -> str:
        """Zwraca treść `index.md`: spis plików wiedzy i zasady ogólne, które dostaje każdy agent.

        Po co: wiedza ogólna trafia do każdego promptu, a z jej spisu planista wybiera pliki dla notatek.

        Uwaga: brak katalogu albo brak `index.md` kończy się `KnowledgeError` (usunięty plik po cichu
        zabrałby agentom zasady ogólne). Plik bez treści daje pusty tekst.
        Czyta: `knowledge_dir`, `index_file_path`.
        """
        # Katalog wiedzy musi istnieć.
        self._check_knowledge_dir()

        # Plik `index.md` musi istnieć.
        if not os.path.isfile(self.index_file_path):
            raise KnowledgeError(f"Nie znaleziono pliku {self.index_file_name} w katalogu wiedzy: {self.knowledge_dir}")

        # Odczyt treści pliku
        index_text = self._read_text(self.index_file_path)

        return index_text

    # --- Pliki wiedzy ---

    def list_file_paths(
        self,
    ) -> list:
        """Zwraca ścieżki plików wiedzy względem katalogu wiedzy, posortowane, z ukośnikami `/` na każdym systemie.

        Po co: planista widzi, jakie pliki wiedzy istnieją, i przypisuje je plikom robota; kod sprawdza
        po tej liście, czy wskazana ścieżka naprawdę istnieje.

        Uwaga: liczą się tylko pliki `.md` z katalogu wiedzy i jego podkatalogów; `index.md` z góry katalogu
        jest pominięty (to wiedza ogólna, nie plik do przypisania). Puste pliki są na liście.
        Czyta: `knowledge_dir`, `index_file_name`.
        """
        # Katalog wiedzy musi istnieć.
        self._check_knowledge_dir()

        # Ścieżki względne plików wiedzy; wypełniane podczas przejścia po katalogu
        file_paths_lst = []

        # Przejście po katalogu wiedzy razem z podkatalogami
        for directory_path, subdirectory_names_lst, file_names_lst in os.walk(self.knowledge_dir):
            # Pliki Markdown z bieżącego katalogu
            markdown_names_lst = [file_name for file_name in file_names_lst if file_name.lower().endswith(".md")]

            # Każdy plik Markdown jest oceniany osobno.
            for markdown_name in markdown_names_lst:
                # Ścieżka pliku względem katalogu wiedzy, z ukośnikami `/` na każdym systemie
                markdown_path = os.path.join(directory_path, markdown_name)
                relative_path = os.path.relpath(markdown_path, self.knowledge_dir).replace(os.sep, "/")

                # Wiedza ogólna z `index.md` nie jest plikiem do przypisania, więc nie trafia na listę.
                if relative_path != self.index_file_name:
                    file_paths_lst.append(relative_path)

        # Stała kolejność listy, niezależna od kolejności katalogów w systemie
        file_paths_lst.sort()

        return file_paths_lst

    def read_file(
        self,
        relative_path: str,
    ) -> str:
        """Zwraca treść pliku wiedzy wskazanego ścieżką względem katalogu wiedzy (np. `frameworki/roboforge.md`).

        Po co: analityk dostaje tylko wiedzę przypisaną plikowi robota, a ścieżkę wskazał model,
        więc odczyt nie może wyjść poza katalog wiedzy.

        Uwaga: plik bez treści (także z samymi białymi znakami) daje pusty tekst, czyli brak wiedzy.
        Ścieżka poza katalogiem wiedzy albo nieistniejący plik kończy się `KnowledgeError`.
        Czyta: `knowledge_dir`.
        """
        # Katalog wiedzy musi istnieć.
        self._check_knowledge_dir()

        # Pełna ścieżka pliku wewnątrz katalogu wiedzy; ścieżkę wychodzącą poza katalog zamieniamy na czytelny komunikat.
        try:
            file_path = _tools.safe_join(self.knowledge_dir, relative_path)
        except ValueError as path_error:
            raise KnowledgeError(f"Ścieżka pliku wiedzy wychodzi poza katalog wiedzy: {relative_path}") from path_error

        # Plik musi istnieć.
        if not os.path.isfile(file_path):
            raise KnowledgeError(f"Nie znaleziono pliku wiedzy: {relative_path} (katalog wiedzy: {self.knowledge_dir})")

        # Odczyt treści pliku
        file_text = self._read_text(file_path)

        return file_text

    # --- Wspólne ---

    def _check_knowledge_dir(
        self,
    ) -> None:
        """Sprawdza, czy katalog wiedzy istnieje; gdy nie, zgłasza `KnowledgeError` ze wskazówką o configu.

        Czyta: `knowledge_dir`.
        """
        # Katalog wiedzy musi być istniejącym katalogiem.
        if not os.path.isdir(self.knowledge_dir):
            raise KnowledgeError(
                f"Nie znaleziono katalogu wiedzy: {self.knowledge_dir}. "
                f"Sprawdź klucz paths.wiedza w config.yaml."
            )

    def _read_text(
        self,
        file_path: str,
    ) -> str:
        """Czyta plik wiedzy jako tekst; plik z samymi białymi znakami daje pusty tekst.

        Błąd odczytu (np. brak prawa) zamienia na `KnowledgeError` ze ścieżką pliku.
        """
        # Odczyt z rozpoznaniem kodowania; błąd systemu zamieniamy na czytelny komunikat.
        try:
            file_text = _tools.read_text_safe(file_path)
        except OSError as os_error:
            raise KnowledgeError(f"Nie można odczytać pliku wiedzy: {file_path} ({os_error})") from os_error

        # Plik bez treści oznacza brak wiedzy, więc zwracamy pusty tekst, a nie same znaki nowej linii.
        if not file_text.strip():
            file_text = ""

        return file_text
