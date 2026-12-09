"""Raporty zbiorcze z notatek: `braki_wiedzy.md` (czego brakuje w `wiedza/`) i `uwagi_recenzji.md` (co zgłosił recenzent).

Istnieje, bo zespół widzi w jednym miejscu, co uzupełnić w bazie wiedzy i jakie uwagi recenzent miał do notatek,
a przyszły model dostaje listę luk, o których nie ma sensu zgadywać. Raporty składa kod z gotowych notatek
(sekcja `Braki wiedzy`) i z wyników recenzji (`NoteResult`), bez modelu.
Warstwa: rdzeń; wołany po wszystkich notatkach (w kroku 30 przejmie to `IndexWriter`).
"""

import os

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model


# --- NoteReports ---

class NoteReports:
    """Składa i zapisuje `notatki/braki_wiedzy.md` i `notatki/uwagi_recenzji.md` z notatek plików.

    Po co: luki w wiedzy i uwagi recenzenta są rozproszone po notatkach plików; raport zbiera je z odsyłaczami do notatek.

    Uwaga: to feature z `run()`. Oba pliki powstają zawsze (przy braku pozycji z informacją, że ich nie ma), żeby odsyłacze
    z indeksu nie prowadziły donikąd. Pliki bez notatki (pominięte, błąd) nie wchodzą do raportów. Pozycje są w kolejności ścieżek
    plików. Uwagi dostają informację, czy poprawka według nich została naniesiona (`remarks_applied`); gdy nie, notatka
    zostaje w wersji sprzed poprawki.
    """

    # Nazwa sekcji notatki z lukami w wiedzy i zapis jej braku (muszą być takie same jak w `formaty/notatka.md`)
    KNOWLEDGE_SECTION = "Braki wiedzy"
    NO_GAPS_TEXT = "Brak."

    # Raporty: plik w katalogu wyników, tytuł, opis, zdanie o braku pozycji i nazwa atrybutu z blokami plików
    REPORTS_LST = [
        ("notatki/braki_wiedzy.md", "Braki wiedzy", "Czego autorzy notatek nie znaleźli w bazie wiedzy (`wiedza/`), a było im potrzebne. Uzupełnij pliki wiedzy wskazane przy pozycjach.", "Autorzy notatek nie zgłosili braków wiedzy.", "gap_blocks_lst"),
        ("notatki/uwagi_recenzji.md", "Uwagi recenzji", "Uwagi recenzenta do notatek plików i informacja, czy poprawka według nich została naniesiona.", "Recenzent nie miał uwag do żadnej notatki.", "remark_blocks_lst"),
    ]

    # Opisy poprawki przy uwagach recenzenta
    APPLIED_TEXT = "poprawka naniesiona"
    NOT_APPLIED_TEXT = "poprawka nie naniesiona - notatka zostaje w wersji sprzed poprawki"

    def __init__(
        self,
        context: _context.RunContext,
        notes_lst: list[_model.NoteResult],
    ) -> None:
        # Wspólne obiekty przebiegu i notatki z zapisaną treścią (po ścieżce); szablon i bloki raportów wypełnia run()
        self.context = context
        self.notes_lst = sorted((n for n in notes_lst if n.note_text != ""), key=lambda n: n.relative_path)
        self.template = None
        self.gap_blocks_lst = []
        self.remark_blocks_lst = []

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> None:
        """Zbiera luki w wiedzy i uwagi recenzenta z notatek i zapisuje oba raporty w `notatki/`."""
        self._load_template()
        self._collect_knowledge_gaps()
        self._collect_review_remarks()
        self._write_reports()

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------

    def _load_template(
        self,
    ) -> None:
        """Wczytuje szablon notatki `formaty/notatka.md`; zły szablon kończy się `FormatError`.

        Wypełnia: `template`. Czyta: `context`.
        """
        # Szablon z katalogu formatów z configu
        self.template = _formats.Template(os.path.join(self.context.config.formats_dir, "notatka.md"))
        self.template.load()

    def _collect_knowledge_gaps(
        self,
    ) -> None:
        """Wycina z każdej notatki sekcję `Braki wiedzy` i zbiera bloki z sekcji innych niż pusta lub `Brak.`.

        Wypełnia: `gap_blocks_lst`. Czyta: `notes_lst`, `template`.
        """
        # Sekcja każdej notatki; pusta albo `Brak.` oznacza, że plik niczego nie zgłosił
        for note in self.notes_lst:
            section_text = self.template.cut_section(note.note_text, self.KNOWLEDGE_SECTION)
            if section_text not in ("", self.NO_GAPS_TEXT):
                self.gap_blocks_lst.append(self._build_block(note, section_text))

    def _collect_review_remarks(
        self,
    ) -> None:
        """Zbiera bloki z uwagami recenzenta (z `NoteResult`) i informacją, czy poprawka według nich została naniesiona.

        Wypełnia: `remark_blocks_lst`. Czyta: `notes_lst`.
        """
        # Tylko pliki, w których recenzent miał uwagi
        for note in self.notes_lst:
            if note.remarks_text != "":
                status_text = self.APPLIED_TEXT if note.remarks_applied else self.NOT_APPLIED_TEXT
                self.remark_blocks_lst.append(self._build_block(note, f"Poprawka: {status_text}.\n\n{note.remarks_text}"))

    def _build_block(
        self,
        note: _model.NoteResult,
        body_text: str,
    ) -> str:
        """Zwraca blok raportu pliku: nagłówek ze ścieżką, odsyłacz do notatki (względem `notatki/`) i treść `body_text`."""
        # Odsyłacz do notatki pliku obok raportu
        block_text = f"## `{note.relative_path}`\n\nNotatka: [{note.relative_path}](pliki/{note.relative_path}.md)\n\n{body_text}"

        return block_text

    def _write_reports(
        self,
    ) -> None:
        """Zapisuje `braki_wiedzy.md` i `uwagi_recenzji.md` (z informacją o braku pozycji, gdy lista jest pusta) i dopisuje linię do logu.

        Czyta: `gap_blocks_lst`, `remark_blocks_lst`, `context`.
        """
        # Dwa raporty: tytuł, opis, bloki plików albo zdanie o braku pozycji
        for file_path, title_line, intro_text, empty_text, blocks_lst in self.REPORTS_LST:
            body_text = "\n\n".join(getattr(self, blocks_lst)) or empty_text
            self.context.output.write_text(file_path, f"# {title_line}\n\n{intro_text}\n\n{body_text}\n")

        # Linia w logu z liczbą plików w każdym raporcie
        self.context.run_log.write("reports", f"braki wiedzy: {len(self.gap_blocks_lst)} plików, uwagi recenzji: {len(self.remark_blocks_lst)} plików (z {len(self.notes_lst)} notatek)")
