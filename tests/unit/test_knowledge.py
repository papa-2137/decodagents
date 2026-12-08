"""Testy `decodagents/knowledge.py`: wiedza ogólna z `index.md`, lista plików wiedzy i bezpieczny odczyt wskazanego pliku."""

import os
import re

import pytest

import decodagents.config as _config
import decodagents.knowledge as _knowledge


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


def write_knowledge_file(
    knowledge_dir: str,
    relative_path: str,
    file_text: str = "",
) -> None:
    """Zapisuje plik wiedzy pod ścieżką względną w `knowledge_dir` (UTF-8), tworząc brakujące podkatalogi."""
    # Pełna ścieżka pliku i brakujące podkatalogi.
    file_path = os.path.join(knowledge_dir, relative_path)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # Zapis tekstu w UTF-8.
    with open(file_path, "w", encoding="utf-8") as written_file:
        written_file.write(file_text)


def make_knowledge_base(
    tmp_path,
) -> _knowledge.KnowledgeBase:
    """Tworzy w `tmp_path` katalog `wiedza` z przykładowymi plikami i zwraca obiekt `KnowledgeBase` dla niego."""
    # Przykładowe pliki: wiedza ogólna, framework z treścią, pusty opis systemu, plik w głębszym podkatalogu i technologia.
    knowledge_dir = os.path.join(str(tmp_path), "wiedza")
    files_dic = {
        "index.md": "# Wiedza\n\nSpis plików.\n",
        "frameworki/roboforge.md": "# Roboforge\n\nOpis frameworka.\n",
        "systemy/omni.md": "",
        "systemy/crm/fix.md": "# CRM fix\n",
        "technologie/python.md": "# Python\n",
    }

    # Zapis wszystkich plików w katalogu wiedzy.
    for relative_path, file_text in files_dic.items():
        write_knowledge_file(knowledge_dir, relative_path, file_text)

    # Baza wiedzy dla utworzonego katalogu.
    knowledge = _knowledge.KnowledgeBase(knowledge_dir)

    return knowledge


# --- Konstruktor ---

def test_init_does_not_touch_disk(tmp_path):
    # Utworzenie bazy dla katalogu, którego nie ma.
    missing_dir = os.path.join(str(tmp_path), "nie_ma")
    knowledge = _knowledge.KnowledgeBase(missing_dir)

    # Sprawdzenie atrybutów (ścieżki bezwzględne) i tego, że na dysku nic nie powstało.
    assert knowledge.knowledge_dir == os.path.abspath(missing_dir)
    assert knowledge.index_file_path == os.path.join(os.path.abspath(missing_dir), "index.md")
    assert not os.path.exists(missing_dir)


@pytest.mark.parametrize(
    "call_method",
    [
        lambda knowledge: knowledge.read_index(),
        lambda knowledge: knowledge.list_file_paths(),
        lambda knowledge: knowledge.read_file("index.md"),
    ],
)
def test_missing_knowledge_dir_raises_with_config_hint(tmp_path, call_method):
    # Baza wiedzy wskazująca katalog, którego nie ma.
    missing_dir = os.path.join(str(tmp_path), "nie_ma")
    knowledge = _knowledge.KnowledgeBase(missing_dir)

    # Każda z trzech metod publicznych kończy się błędem z podpowiedzią o configu.
    with pytest.raises(_knowledge.KnowledgeError, match="paths.wiedza") as error_info:
        call_method(knowledge)

    # Sprawdzenie, czy komunikat zawiera ścieżkę katalogu wiedzy.
    assert missing_dir in str(error_info.value)


# --- Wiedza ogólna ---

def test_read_index_returns_index_text(tmp_path):
    # Baza wiedzy z przykładowym `index.md`.
    knowledge = make_knowledge_base(tmp_path)

    # Odczyt wiedzy ogólnej.
    index_text = knowledge.read_index()

    # Sprawdzenie, czy treść jest taka jak w pliku.
    assert index_text == "# Wiedza\n\nSpis plików.\n"


@pytest.mark.parametrize(
    "blank_text",
    ["", "\n", "  \n\n  "],
)
def test_read_index_of_blank_file_is_empty_text(tmp_path, blank_text):
    # Baza wiedzy, w której `index.md` nie ma treści.
    knowledge = make_knowledge_base(tmp_path)
    write_knowledge_file(knowledge.knowledge_dir, "index.md", blank_text)

    # Odczyt wiedzy ogólnej.
    index_text = knowledge.read_index()

    # Sprawdzenie, czy brak wiedzy to pusty tekst, a nie same białe znaki.
    assert index_text == ""


def test_read_index_without_index_file_raises(tmp_path):
    # Katalog wiedzy z plikiem, ale bez `index.md`.
    knowledge_dir = os.path.join(str(tmp_path), "wiedza")
    write_knowledge_file(knowledge_dir, "frameworki/roboforge.md", "x")
    knowledge = _knowledge.KnowledgeBase(knowledge_dir)

    # Odczyt wiedzy ogólnej kończy się błędem z nazwą brakującego pliku.
    with pytest.raises(_knowledge.KnowledgeError, match="index.md"):
        knowledge.read_index()


# --- Lista plików wiedzy ---

def test_list_file_paths_returns_sorted_relative_paths_without_top_index(tmp_path):
    # Baza wiedzy z dodatkowymi plikami: plik na górze, plik innego rodzaju i `index.md` w podkatalogu.
    knowledge = make_knowledge_base(tmp_path)
    write_knowledge_file(knowledge.knowledge_dir, "ogolne.md", "x")
    write_knowledge_file(knowledge.knowledge_dir, "notatki.txt", "x")
    write_knowledge_file(knowledge.knowledge_dir, "frameworki/index.md", "x")

    # Odczyt listy plików.
    file_paths_lst = knowledge.list_file_paths()

    # Sprawdzenie: ścieżki względne z `/`, posortowane, bez `index.md` z góry i bez plików innych niż Markdown, z pustym plikiem na liście.
    expected_paths_lst = [
        "frameworki/index.md",
        "frameworki/roboforge.md",
        "ogolne.md",
        "systemy/crm/fix.md",
        "systemy/omni.md",
        "technologie/python.md",
    ]
    assert file_paths_lst == expected_paths_lst


def test_list_file_paths_of_directory_with_only_index_is_empty(tmp_path):
    # Katalog wiedzy z samym `index.md`.
    knowledge_dir = os.path.join(str(tmp_path), "wiedza")
    write_knowledge_file(knowledge_dir, "index.md", "# Wiedza\n")
    knowledge = _knowledge.KnowledgeBase(knowledge_dir)

    # Odczyt listy plików.
    file_paths_lst = knowledge.list_file_paths()

    # Sprawdzenie, czy lista jest pusta.
    assert file_paths_lst == []


# --- Odczyt pliku wiedzy ---

def test_read_file_returns_file_text(tmp_path):
    # Baza wiedzy z przykładowymi plikami.
    knowledge = make_knowledge_base(tmp_path)

    # Odczyt pliku frameworka i pliku z głębszego podkatalogu.
    roboforge_text = knowledge.read_file("frameworki/roboforge.md")
    crm_text = knowledge.read_file("systemy/crm/fix.md")

    # Sprawdzenie, czy treść jest taka jak w plikach.
    assert roboforge_text == "# Roboforge\n\nOpis frameworka.\n"
    assert crm_text == "# CRM fix\n"


@pytest.mark.parametrize(
    "blank_text",
    ["", "\n", "  \n\n  "],
)
def test_read_file_of_blank_file_is_empty_text(tmp_path, blank_text):
    # Baza wiedzy, w której opis systemu nie ma treści.
    knowledge = make_knowledge_base(tmp_path)
    write_knowledge_file(knowledge.knowledge_dir, "systemy/omni.md", blank_text)

    # Odczyt pustego pliku.
    omni_text = knowledge.read_file("systemy/omni.md")

    # Sprawdzenie, czy brak wiedzy to pusty tekst.
    assert omni_text == ""


def test_read_file_decodes_bom_and_polish_characters_and_line_endings(tmp_path):
    # Baza wiedzy i bajty pliku zapisanego jak w Notatniku: UTF-8 z BOM, polskie litery i końce linii `\r\n`.
    knowledge = make_knowledge_base(tmp_path)
    file_path = os.path.join(knowledge.knowledge_dir, "systemy", "omni.md")
    file_bytes = b"\xef\xbb\xbf" + "Zażółć gęślą\r\njaźń\r\n".encode("utf-8")

    # Zapis bajtów bez zamiany końców linii.
    with open(file_path, "wb") as written_file:
        written_file.write(file_bytes)

    # Odczyt pliku.
    omni_text = knowledge.read_file("systemy/omni.md")

    # Sprawdzenie, czy BOM zniknął, litery są poprawne, a końce linii to `\n`.
    assert omni_text == "Zażółć gęślą\njaźń\n"


@pytest.mark.parametrize(
    "outside_relative_path",
    ["../tajne.md", "frameworki/../../tajne.md"],
)
def test_read_file_refuses_path_outside_knowledge_dir(tmp_path, outside_relative_path):
    # Baza wiedzy i plik leżący obok jej katalogu, do którego ścieżka próbuje wyjść.
    knowledge = make_knowledge_base(tmp_path)
    write_knowledge_file(str(tmp_path), "tajne.md", "sekret")

    # Odczyt ścieżki wychodzącej poza katalog wiedzy kończy się błędem.
    with pytest.raises(_knowledge.KnowledgeError, match="poza katalog wiedzy"):
        knowledge.read_file(outside_relative_path)


def test_read_file_refuses_absolute_path(tmp_path):
    # Baza wiedzy i plik poza jej katalogiem, wskazany ścieżką bezwzględną.
    knowledge = make_knowledge_base(tmp_path)
    write_knowledge_file(str(tmp_path), "tajne.md", "sekret")
    outside_file_path = os.path.join(str(tmp_path), "tajne.md")

    # Odczyt ścieżką bezwzględną kończy się błędem.
    with pytest.raises(_knowledge.KnowledgeError, match="poza katalog wiedzy"):
        knowledge.read_file(outside_file_path)


def test_read_file_of_missing_file_raises(tmp_path):
    # Baza wiedzy bez pliku, o który prosi planista.
    knowledge = make_knowledge_base(tmp_path)

    # Odczyt nieistniejącego pliku kończy się błędem z jego ścieżką.
    with pytest.raises(_knowledge.KnowledgeError, match="frameworki/nie_ma.md"):
        knowledge.read_file("frameworki/nie_ma.md")


# --- Katalog wiedzy z repozytorium ---

def test_repo_knowledge_dir_is_valid():
    # Baza wiedzy dla katalogu wskazanego w prawdziwym config.yaml z repozytorium.
    config = _config.Config(REPO_CONFIG)
    config.run()
    knowledge = _knowledge.KnowledgeBase(config.knowledge_dir)

    # Odczyt wiedzy ogólnej oraz dwóch plików z treścią.
    index_text = knowledge.read_index()
    roboforge_text = knowledge.read_file("frameworki/roboforge.md")
    python_text = knowledge.read_file("technologie/python.md")

    # Sprawdzenie, czy zasada ogólna jest w indeksie, a oba pliki mają treść.
    assert "Nie traktuj dostępu do GIT-a jako wymaganego dostępu." in index_text
    assert "_Worker" in roboforge_text
    assert "__main__" in python_text


def test_repo_index_lists_exactly_the_knowledge_files():
    # Baza wiedzy dla katalogu z repozytorium, jej lista plików i ścieżki wymienione w indeksie w odwrotnych apostrofach.
    config = _config.Config(REPO_CONFIG)
    config.run()
    knowledge = _knowledge.KnowledgeBase(config.knowledge_dir)
    index_text = knowledge.read_index()
    file_paths_lst = knowledge.list_file_paths()
    listed_paths_lst = re.findall(r"`([^`]+\.md)`", index_text)

    # Sprawdzenie, czy spis w `index.md` obejmuje dokładnie pliki, które są w katalogu (nowy plik wymaga wpisu w spisie).
    assert set(listed_paths_lst) == set(file_paths_lst)
    assert len(listed_paths_lst) == len(file_paths_lst)
