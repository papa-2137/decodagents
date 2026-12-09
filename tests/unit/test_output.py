"""Testy `decodagents/output.py`: przygotowanie katalogu wyników, ochrona cudzych katalogów i bezpieczny zapis plików."""

import os

import pytest

import decodagents.output as _output


def write_file(
    file_path: str,
    file_text: str = "x",
) -> None:
    """Zapisuje mały plik tekstowy pod `file_path`, tworząc brakujące katalogi."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as written_file:
        written_file.write(file_text)


def read_file(
    file_path: str,
) -> str:
    """Zwraca treść pliku jako tekst UTF-8 bez zamiany końców linii, żeby test widział prawdziwe `\\n`."""
    with open(file_path, encoding="utf-8", newline="") as opened_file:
        file_text = opened_file.read()

    return file_text


def make_prepared_output(
    tmp_path,
) -> _output.OutputDir:
    """Tworzy katalog robota w `tmp_path`, przygotowuje w nim katalog wyników i zwraca obiekt `OutputDir`."""
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    output = _output.OutputDir(project_root)
    output.prepare()
    return output


# --- Przygotowanie katalogu ---

def test_prepare_creates_notes_dir_with_marker(tmp_path):
    # Przygotowanie katalogu wyników w katalogu robota, w którym jeszcze go nie ma.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    output = _output.OutputDir(project_root)
    output.prepare()

    # Sprawdzenie układu: na górze tylko `notatki`, a w nich sam znacznik.
    output_dir = os.path.join(project_root, "decodagents_notes")
    notes_dir = os.path.join(output_dir, "notatki")
    assert output.output_dir == output_dir
    assert os.listdir(output_dir) == ["notatki"]
    assert os.listdir(notes_dir) == [".decodagents_output"]


def test_prepare_adopts_empty_existing_directory(tmp_path):
    # Pusty katalog `decodagents_notes` już istnieje w katalogu robota.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(os.path.join(project_root, "decodagents_notes"))

    # Przygotowanie katalogu wyników.
    output = _output.OutputDir(project_root)
    output.prepare()

    # Sprawdzenie, czy pusty katalog został przejęty: dostał katalog notatek ze znacznikiem.
    assert os.listdir(output.notes_dir) == [".decodagents_output"]


def test_prepare_again_clears_notes_but_keeps_marker_and_top_files(tmp_path):
    # Pierwsze przygotowanie i wyniki zapisane w katalogu notatek oraz na górze.
    output = make_prepared_output(tmp_path)
    write_file(os.path.join(output.output_dir, "index.md"), "stary index")
    write_file(os.path.join(output.notes_dir, "stary_plik.md"))
    write_file(os.path.join(output.notes_dir, "pliki", "src", "a.py.md"))

    # Ponowne przygotowanie tego samego katalogu.
    output.prepare()

    # Sprawdzenie, czy katalog notatek ma tylko znacznik, a plik na górze nie został usunięty.
    assert os.listdir(output.notes_dir) == [".decodagents_output"]
    assert read_file(os.path.join(output.output_dir, "index.md")) == "stary index"


def test_prepare_refuses_foreign_directory_and_keeps_it(tmp_path):
    # Katalog `decodagents_notes` z cudzym plikiem, bez znacznika.
    project_root = os.path.join(str(tmp_path), "robot")
    foreign_file_path = os.path.join(project_root, "decodagents_notes", "wazne.txt")
    write_file(foreign_file_path, "nie kasować")

    # Obiekt do przygotowania katalogu wyników.
    output = _output.OutputDir(project_root)

    # Próba przygotowania katalogu musi skończyć się błędem.
    with pytest.raises(_output.OutputError) as raised_error:
        output.prepare()

    # Sprawdzenie, czy komunikat wskazuje brakujący znacznik, a cudzy plik i katalog zostały nietknięte.
    assert ".decodagents_output" in str(raised_error.value)
    assert read_file(foreign_file_path) == "nie kasować"
    assert os.listdir(os.path.join(project_root, "decodagents_notes")) == ["wazne.txt"]


def test_prepare_refuses_results_of_older_version_with_marker_on_top(tmp_path):
    # Katalog wyników w układzie starszej wersji: znacznik na górze i notatki bez własnego znacznika.
    project_root = os.path.join(str(tmp_path), "robot")
    old_output_dir = os.path.join(project_root, "decodagents_notes")
    write_file(os.path.join(old_output_dir, ".decodagents_output"))
    write_file(os.path.join(old_output_dir, "notatki", "src", "a.py.md"), "stara notatka")

    # Obiekt do przygotowania katalogu wyników.
    output = _output.OutputDir(project_root)

    # Próba przygotowania katalogu musi skończyć się błędem.
    with pytest.raises(_output.OutputError):
        output.prepare()

    # Sprawdzenie, czy stara notatka została nietknięta.
    old_note_path = os.path.join(old_output_dir, "notatki", "src", "a.py.md")
    assert read_file(old_note_path) == "stara notatka"


def test_prepare_refuses_file_in_place_of_output_dir(tmp_path):
    # W miejscu katalogu wyników leży zwykły plik.
    project_root = os.path.join(str(tmp_path), "robot")
    write_file(os.path.join(project_root, "decodagents_notes"))

    # Obiekt do przygotowania katalogu wyników.
    output = _output.OutputDir(project_root)

    # Próba przygotowania katalogu musi skończyć się błędem o pliku.
    with pytest.raises(_output.OutputError) as raised_error:
        output.prepare()

    # Sprawdzenie, czy komunikat mówi o pliku.
    assert "jest plik" in str(raised_error.value)


def test_prepare_refuses_missing_project_root_and_creates_nothing(tmp_path):
    # Katalog robota, który nie istnieje.
    missing_project_root = os.path.join(str(tmp_path), "nie_ma_takiego_robota")

    # Obiekt do przygotowania katalogu wyników.
    output = _output.OutputDir(missing_project_root)

    # Próba przygotowania katalogu wyników musi skończyć się błędem.
    with pytest.raises(_output.OutputError) as raised_error:
        output.prepare()

    # Sprawdzenie, czy błąd wskazuje katalog robota i czy po błędnej ścieżce nic nie powstało.
    assert "Nie znaleziono katalogu robota" in str(raised_error.value)
    assert not os.path.exists(missing_project_root)


def test_prepare_reports_clearing_failure(tmp_path, monkeypatch):
    # Katalog wyników z plikiem w katalogu notatek, którego system nie pozwoli usunąć.
    output = make_prepared_output(tmp_path)
    write_file(os.path.join(output.notes_dir, "otwarty.md"))

    # Funkcja zastępująca `os.remove`: zgłasza odmowę dostępu, jak przy pliku otwartym w innym programie.
    def refuse_removal(file_path):
        raise PermissionError("plik jest otwarty w innym programie")

    # Podmiana `os.remove` na tę funkcję na czas testu.
    monkeypatch.setattr(os, "remove", refuse_removal)

    # Ponowne przygotowanie katalogu musi skończyć się czytelnym błędem.
    with pytest.raises(_output.OutputError) as raised_error:
        output.prepare()

    # Sprawdzenie, czy komunikat mówi o czyszczeniu i o otwartym pliku.
    assert "Nie można wyczyścić" in str(raised_error.value)
    assert "otwarty w innym programie" in str(raised_error.value)


# --- Zapis plików ---

def test_write_text_creates_subdirectories_and_uses_unix_line_endings(tmp_path):
    # Zapis notatki w głębokiej ścieżce, której podkatalogi jeszcze nie istnieją.
    output = make_prepared_output(tmp_path)
    saved_path = output.write_text("notatki/pliki/src/a.py.md", "# Notatka\nZażółć gęślą jaźń\n")

    # Sprawdzenie ścieżki wyniku oraz treści w UTF-8 z końcami linii `\n`.
    expected_path = os.path.join(output.output_dir, "notatki", "pliki", "src", "a.py.md")
    assert saved_path == expected_path
    assert read_file(saved_path) == "# Notatka\nZażółć gęślą jaźń\n"


@pytest.mark.parametrize("relative_path", ["../poza.md", "notatki/../../poza.md", "."])
def test_write_text_refuses_path_outside_output_dir(tmp_path, relative_path):
    # Katalog wyników gotowy do zapisu.
    output = make_prepared_output(tmp_path)

    # Zapis poza katalogiem wyników (albo w samym katalogu) musi skończyć się błędem.
    with pytest.raises(_output.OutputError) as raised_error:
        output.write_text(relative_path, "x")

    # Sprawdzenie, czy błąd mówi o wyjściu poza katalog i czy nic nie powstało obok katalogu wyników.
    assert "poza katalog wyników" in str(raised_error.value)
    assert not os.path.exists(os.path.join(output.project_root, "poza.md"))


def test_write_text_refuses_absolute_path_outside_output_dir(tmp_path):
    # Katalog wyników gotowy do zapisu i ścieżka bezwzględna spoza niego.
    output = make_prepared_output(tmp_path)
    outside_path = os.path.join(str(tmp_path), "obcy.md")

    # Zapis pod ścieżką bezwzględną spoza katalogu wyników musi skończyć się błędem.
    with pytest.raises(_output.OutputError):
        output.write_text(outside_path, "x")

    # Sprawdzenie, czy plik poza katalogiem wyników nie powstał.
    assert not os.path.exists(outside_path)


def test_copy_starting_prompt_copies_template_unchanged(tmp_path):
    # Szablon z polskimi znakami i znacznikiem w klamrach, który ma zostać bez zmian.
    output = make_prepared_output(tmp_path)
    template_path = os.path.join(str(tmp_path), "formaty", "starting_prompt.md")
    write_file(template_path, "# Zasady\nZacznij od `index.md` {nazwa_robota}\n")

    # Kopiowanie szablonu do katalogu wyników.
    copied_path = output.copy_starting_prompt(template_path)

    # Sprawdzenie, czy kopia leży na górze katalogu wyników i ma identyczną treść.
    assert copied_path == os.path.join(output.output_dir, "starting_prompt.md")
    assert read_file(copied_path) == "# Zasady\nZacznij od `index.md` {nazwa_robota}\n"


def test_copy_starting_prompt_removes_dev_comments(tmp_path):
    # Szablon z blokiem komentarza dla dewelopera na początku i notką w środku.
    output = make_prepared_output(tmp_path)
    template_path = os.path.join(str(tmp_path), "formaty", "starting_prompt.md")
    template_text = "<!-- dev: ZAKRES EDYCJI\nKto pisze: zespół.\n-->\n\n# Zasady\n<!-- dev: notka -->\nZacznij od `index.md`\n"
    write_file(template_path, template_text)

    # Kopiowanie szablonu do katalogu wyników.
    copied_path = output.copy_starting_prompt(template_path)

    # Sprawdzenie, czy w kopii nie ma komentarzy `dev:`, a reszta tekstu została bez zmian.
    assert read_file(copied_path) == "\n# Zasady\nZacznij od `index.md`\n"


def test_copy_starting_prompt_refuses_missing_template(tmp_path):
    # Szablon, którego nie ma na dysku.
    output = make_prepared_output(tmp_path)
    missing_template_path = os.path.join(str(tmp_path), "formaty", "starting_prompt.md")

    # Kopiowanie nieistniejącego szablonu musi skończyć się błędem.
    with pytest.raises(_output.OutputError) as raised_error:
        output.copy_starting_prompt(missing_template_path)

    # Sprawdzenie, czy komunikat wskazuje brakujący szablon i czy na górze katalogu wyników nie ma kopii.
    assert "Nie znaleziono szablonu" in str(raised_error.value)
    assert not os.path.exists(os.path.join(output.output_dir, "starting_prompt.md"))
