"""Testy `decodagents/technologies/base.py`: klasa bazowa technologii, ładowanie technologii z configu i kontrakt
technologii sprawdzany na ich projektach przykładowych z `tests/przyklady/<technologia>/`.
"""

import importlib
import os
import re
import sys
import types

import pytest

import decodagents.graph as _graph
import decodagents.technologies as _technologies
import decodagents.technologies.base as _base
import tests.fakes as _fakes
from tests.unit.test_graph import make_graph_context, make_respond_function
from tests.unit.test_planner import make_plan_text


# --- Pomocniki ---

def make_loader(
    technology_names_lst: list[str],
    project_root: str,
) -> _base.TechnologyLoader:
    """Tworzy `TechnologyLoader` dla configu z podaną listą technologii i robota z jednym plikiem `main.py`."""
    # Config zastąpiony obiektem z samą listą nazw technologii i lista plików udawanego robota.
    config = types.SimpleNamespace(technologies_lst=technology_names_lst)
    files_lst = ["main.py"]

    # Obiekt ładujący technologie.
    loader = _base.TechnologyLoader(config, project_root, files_lst)

    return loader


def make_technology_source(
    class_name: str,
    detect_result: bool,
) -> str:
    """Zwraca kod klasy technologii o podanej nazwie, której `detect()` zawsze zwraca `detect_result`."""
    # Klasa dziedzicząca po `Technology` z jedną metodą `detect`.
    class_source = (
        f"class {class_name}(_base.Technology):\n"
        f"    def detect(self):\n"
        f"        return {detect_result}\n"
    )

    return class_source


def list_project_files(
    project_root: str,
) -> list[str]:
    """Zwraca pliki projektu jako posortowane ścieżki względne z `/`, bez katalogów `__pycache__`."""
    # Lista wypełniana podczas przejścia po katalogach projektu.
    files_lst = []

    # Przejście po projekcie; katalogi `__pycache__` są pomijane, a nazwy sortowane dla stałej kolejności.
    for directory_path, directory_names_lst, file_names_lst in os.walk(project_root):
        directory_names_lst[:] = sorted(name for name in directory_names_lst if name != "__pycache__")

        # Ścieżki plików z bieżącego katalogu względem katalogu projektu.
        for file_name in sorted(file_names_lst):
            file_path = os.path.join(directory_path, file_name)
            files_lst.append(os.path.relpath(file_path, project_root).replace(os.sep, "/"))

    return files_lst


@pytest.fixture
def fake_technologies_dir(
    tmp_path,
    monkeypatch,
) -> str:
    """Daje katalog na pliki udawanych technologii, widoczny dla importu jako część pakietu `decodagents.technologies`.

    Po co: ładowanie technologii importuje `decodagents.technologies.<nazwa>`, więc test zapisuje prawdziwe pliki
    `fake_*.py` i sprawdza prawdziwy import. Po teście moduły `fake_*` są usuwane z pamięci, żeby kolejny test
    mógł użyć tej samej nazwy z inną treścią.
    """
    # Katalog na pliki udawanych technologii.
    fake_dir = os.path.join(str(tmp_path), "fake_technologies")
    os.makedirs(fake_dir)

    # Dopisanie katalogu na początek ścieżek pakietu technologii na czas testu.
    patched_paths_lst = [fake_dir] + list(_technologies.__path__)
    monkeypatch.setattr(_technologies, "__path__", patched_paths_lst)

    yield fake_dir

    # Usunięcie z pamięci modułów udawanych technologii zaimportowanych w teście.
    fake_module_names_lst = [module_name for module_name in sys.modules if module_name.startswith("decodagents.technologies.fake_")]
    for fake_module_name in fake_module_names_lst:
        del sys.modules[fake_module_name]


def write_technology_module(
    fake_technologies_dir: str,
    module_name: str,
    module_source: str,
) -> None:
    """Zapisuje plik `<module_name>.py` udawanej technologii: import kontraktu i podany kod."""
    # Zapis pliku w UTF-8 z importem klasy bazowej na górze.
    module_path = os.path.join(fake_technologies_dir, f"{module_name}.py")
    with open(module_path, "w", encoding="utf-8") as module_file:
        module_file.write("import decodagents.technologies.base as _base\n\n\n")
        module_file.write(module_source)

    # Import ma zobaczyć świeżo zapisany plik, mimo pamięci podręcznej listy plików katalogu.
    importlib.invalidate_caches()


# --- Klasa bazowa ---

def test_init_keeps_project_root_and_files_without_touching_disk() -> None:
    """Konstruktor zapisuje katalog i listę plików robota, nie sprawdzając, czy katalog istnieje."""
    # Technologia dla katalogu, którego nie ma.
    files_lst = ["main.py", "src/a.py"]
    technology = _base.Technology("/nie/ma/takiego/katalogu", files_lst)

    # Sprawdzenie zapisanych atrybutów.
    assert technology.project_root == "/nie/ma/takiego/katalogu"
    assert technology.files_lst == files_lst


@pytest.mark.parametrize(
    "method_name, call_method",
    [
        ("detect", lambda technology: technology.detect()),
        ("is_source", lambda technology: technology.is_source("main.py")),
        ("find_entrypoints", lambda technology: technology.find_entrypoints()),
    ],
    ids=["detect", "is_source", "find_entrypoints"],
)
def test_required_methods_raise_not_implemented_with_method_name(
    method_name: str,
    call_method,
) -> None:
    """Metoda wymagana bez implementacji rzuca `NotImplementedError` z nazwą klasy i metody."""
    # Technologia bez żadnej implementacji.
    no_files_lst = []
    technology = _base.Technology("/robot", no_files_lst)

    # Wywołanie metody wymaganej kończy się błędem z nazwami klasy i metody.
    with pytest.raises(NotImplementedError, match=method_name) as error_info:
        call_method(technology)
    assert "Technology" in str(error_info.value)


def test_optional_methods_give_no_data_and_numbered_lines() -> None:
    """Metody opcjonalne bez implementacji dają „brak danych”, a kod dla modelu to tekst z numerami linii."""
    # Technologia bez implementacji metod opcjonalnych.
    no_files_lst = []
    technology = _base.Technology("/robot", no_files_lst)

    # Wywołanie obu metod opcjonalnych.
    units_lst = technology.find_units("main.py")
    prepared_code = technology.prepare_code("main.py", "x = 1\ny = 2\n")

    # Brak jednostek i numerowane linie bez pustej linii na końcu.
    assert units_lst == []
    assert prepared_code == "1 | x = 1\n2 | y = 2"


def test_read_file_reads_file_inside_project(tmp_path) -> None:
    """`read_file` czyta plik względem katalogu robota, z polskimi znakami i końcami linii zamienionymi na `\\n`."""
    # Plik robota w podkatalogu, zapisany z końcami linii Windows.
    project_root = str(tmp_path)
    os.makedirs(os.path.join(project_root, "src"))
    with open(os.path.join(project_root, "src", "a.py"), "wb") as written_file:
        written_file.write("# zażółć\r\nx = 1\r\n".encode("utf-8"))

    # Odczyt przez technologię.
    files_lst = ["src/a.py"]
    technology = _base.Technology(project_root, files_lst)
    file_text = technology.read_file("src/a.py")

    # Tekst z polskimi znakami i końcami linii `\n`.
    assert file_text == "# zażółć\nx = 1\n"


@pytest.mark.parametrize(
    "relative_path, expected_error",
    [
        ("../poza.txt", ValueError),
        ("nie_ma.py", OSError),
    ],
    ids=["poza katalogiem robota", "brak pliku"],
)
def test_read_file_raises_for_path_outside_project_and_missing_file(
    tmp_path,
    relative_path: str,
    expected_error: type,
) -> None:
    """`read_file` zgłasza `ValueError` dla ścieżki spoza katalogu robota i `OSError` dla brakującego pliku."""
    # Technologia dla pustego katalogu robota.
    no_files_lst = []
    technology = _base.Technology(str(tmp_path), no_files_lst)

    # Odczyt kończy się odpowiednim błędem.
    with pytest.raises(expected_error):
        technology.read_file(relative_path)


# --- Ładowanie technologii ---

def test_loader_returns_first_detecting_technology_and_does_not_load_later_ones(fake_technologies_dir) -> None:
    """Loader zwraca pierwszą technologię, która rozpozna projekt, i nie importuje dalszych pozycji listy (nawet nieistniejących)."""
    # Dwa pliki technologii: nierozpoznająca i rozpoznająca; trzecia nazwa z listy nie ma pliku.
    write_technology_module(fake_technologies_dir, "fake_no", make_technology_source("Rejecting", False))
    write_technology_module(fake_technologies_dir, "fake_yes", make_technology_source("Accepting", True))

    # Ładowanie technologii w kolejności z configu kończy się na drugiej, więc brak pliku trzeciej nie przeszkadza.
    technology_names_lst = ["fake_no", "fake_yes", "fake_missing"]
    loader = make_loader(technology_names_lst, "/robot")
    technology = loader.run()

    # Wynik to pierwsza rozpoznająca technologia z katalogiem i plikami robota.
    assert type(technology).__name__ == "Accepting"
    assert technology.project_root == "/robot"
    assert technology.files_lst == ["main.py"]

    # Nazwa z configu technologii, która rozpoznała projekt (nie nazwa klasy).
    assert loader.technology_name == "fake_yes"


def test_loader_create_builds_new_technology_object_for_given_name(fake_technologies_dir) -> None:
    """`create` zwraca świeży obiekt technologii z katalogiem i plikami robota, bez wołania `detect` i bez uruchamiania loadera."""
    # Plik technologii z jedną klasą, której `detect` odpowiada `True`.
    write_technology_module(fake_technologies_dir, "fake_create", make_technology_source("Created", True))

    # Obiekt zwrócony przez `create` jest nowy przy każdym wywołaniu i ma dane robota z loadera.
    technology_names_lst = ["fake_create"]
    loader = make_loader(technology_names_lst, "/robot")
    first_technology = loader.create("fake_create")
    second_technology = loader.create("fake_create")
    assert type(first_technology).__name__ == "Created"
    assert first_technology is not second_technology
    assert first_technology.project_root == "/robot"
    assert first_technology.files_lst == ["main.py"]


def test_loader_read_code_masks_secrets_then_numbers_lines_and_passes_read_errors(fake_technologies_dir, tmp_path) -> None:
    """`read_code` czyta plik przez technologię, maskuje wartości sekretów z configu przed numerowaniem linii, a błąd odczytu przechodzi do wołającego."""
    # Technologia z pliku, config z jednym wzorcem sekretu (grupa `wartosc`) i robot z plikiem z hasłem
    write_technology_module(fake_technologies_dir, "fake_code", make_technology_source("Coder", True))
    project_root = str(tmp_path)
    with open(os.path.join(project_root, "main.py"), "w", encoding="utf-8") as robot_file:
        robot_file.write('PASSWORD = "tajne"\nx = 1\n')
    config = types.SimpleNamespace(technologies_lst=["fake_code"], secret_values_lst=[r"PASSWORD\s*=\s*\"(?P<wartosc>[^\"]+)\""])
    loader = _base.TechnologyLoader(config, project_root, ["main.py"])

    # Kod z zamaskowaną wartością i numerami linii oryginału
    assert loader.read_code("fake_code", "main.py") == '1 | PASSWORD = "***"\n2 | x = 1'

    # Brak pliku to `OSError` z technologii, bez opakowania
    with pytest.raises(OSError):
        loader.read_code("fake_code", "nie_ma.py")


def test_loader_create_raises_for_unknown_technology_name() -> None:
    """`create` dla nazwy bez pliku technologii zgłasza `TechnologyError` z nazwą i wskazaniem pliku."""
    # Nazwa, której nie ma w pakiecie technologii.
    technology_names_lst = ["python"]
    loader = make_loader(technology_names_lst, "/robot")
    with pytest.raises(_base.TechnologyError, match="technologies/nie_ma_takiej.py") as error_info:
        loader.create("nie_ma_takiej")
    assert "nie_ma_takiej" in str(error_info.value)


def test_loader_raises_when_no_technology_detects_project(fake_technologies_dir) -> None:
    """Gdy żadna technologia nie rozpozna projektu, błąd wymienia sprawdzone technologie i katalog robota."""
    # Dwie technologie, które nie rozpoznają żadnego projektu.
    write_technology_module(fake_technologies_dir, "fake_no_a", make_technology_source("RejectingA", False))
    write_technology_module(fake_technologies_dir, "fake_no_b", make_technology_source("RejectingB", False))

    # Ładowanie kończy się błędem z nazwami obu technologii i katalogiem robota.
    technology_names_lst = ["fake_no_a", "fake_no_b"]
    loader = make_loader(technology_names_lst, "/robot")
    with pytest.raises(_base.TechnologyError, match="fake_no_a, fake_no_b") as error_info:
        loader.run()
    assert "/robot" in str(error_info.value)


def test_loader_includes_import_error_of_technology_file(fake_technologies_dir) -> None:
    """Plik technologii, który importuje nieistniejącą bibliotekę, kończy się błędem z przyczyną importu."""
    # Plik technologii z importem biblioteki, której nie ma.
    write_technology_module(fake_technologies_dir, "fake_broken", "import biblioteka_ktorej_nie_ma\n")
    technology_names_lst = ["fake_broken"]
    loader = make_loader(technology_names_lst, "/robot")

    # Ładowanie kończy się błędem, w którym jest nazwa brakującej biblioteki.
    with pytest.raises(_base.TechnologyError, match="biblioteka_ktorej_nie_ma"):
        loader.run()


@pytest.mark.parametrize(
    "module_source",
    [
        "VALUE = 1\n",
        "Technology = _base.Technology\n",
    ],
    ids=["bez klasy", "tylko klasa bazowa"],
)
def test_loader_requires_own_technology_class_in_file(
    fake_technologies_dir,
    module_source: str,
) -> None:
    """Plik technologii ma mieć własną klasę dziedziczącą po `Technology`; sama klasa bazowa się nie liczy."""
    # Plik technologii z zawartością z przypadku testowego.
    write_technology_module(fake_technologies_dir, "fake_shape", module_source)
    technology_names_lst = ["fake_shape"]
    loader = make_loader(technology_names_lst, "/robot")

    # Ładowanie kończy się błędem o braku klasy technologii.
    with pytest.raises(_base.TechnologyError, match="nie ma klasy dziedziczącej po Technology"):
        loader.run()


@pytest.mark.parametrize(
    "technology_name",
    ["uipath", "nice"],
)
def test_loader_passes_through_not_implemented_error_of_empty_technology(
    technology_name: str,
) -> None:
    """Technologia włączona w configu, ale pusta (UiPath, NICE), zgłasza `NotImplementedError` o braku `detect`, którego loader nie opakowuje."""
    # Loader z jedną pustą technologią z repozytorium.
    technology_names_lst = [technology_name]
    loader = make_loader(technology_names_lst, "/robot")

    # Ładowanie kończy się błędem z nazwą klasy technologii i brakującą metodą.
    with pytest.raises(NotImplementedError, match="detect"):
        loader.run()


# --- Kontrakt na projektach przykładowych ---

@pytest.mark.parametrize(
    "technology_name",
    ["python", "uipath", "nice"],
)
def test_technology_contract_on_example_project(
    technology_name: str,
) -> None:
    """Technologia z projektem przykładowym i zaimplementowanym plikiem spełnia kontrakt na tym projekcie.

    Test jest pomijany, dopóki technologia nie ma projektu w `tests/przyklady/<technologia>/` albo pliku
    `technologies/<technologia>.py`; po dodaniu obu zaczyna działać bez zmian w teście.
    """
    # Projekt przykładowy i plik technologii muszą istnieć, inaczej test jest pomijany.
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", technology_name)
    if not os.path.isdir(example_root):
        pytest.skip(f"brak projektu przykładowego tests/przyklady/{technology_name}/")
    pytest.importorskip(f"decodagents.technologies.{technology_name}", reason=f"brak pliku technologies/{technology_name}.py")

    # Załadowanie technologii przez loader: musi rozpoznać projekt przykładowy.
    files_lst = list_project_files(example_root)
    technology_names_lst = [technology_name]
    config = types.SimpleNamespace(technologies_lst=technology_names_lst)
    technology = _base.TechnologyLoader(config, example_root, files_lst).run()

    # Źródła i punkty wejścia: są, a punkty wejścia wskazują pliki projektu z niepustym powodem.
    source_paths_lst = [file_path for file_path in files_lst if technology.is_source(file_path)]
    entrypoints_lst = technology.find_entrypoints()
    assert source_paths_lst
    assert entrypoints_lst
    assert all(entrypoint.relative_path in files_lst and entrypoint.reason.strip() for entrypoint in entrypoints_lst)

    # Każde źródło: jednostki z poprawnymi zakresami linii i niepusty kod dla modelu.
    for source_path in source_paths_lst:
        code_text = technology.read_file(source_path)
        line_count = len(code_text.split("\n"))
        units_lst = technology.find_units(source_path)
        prepared_code = technology.prepare_code(source_path, code_text)
        assert all(unit.unit_name and 1 <= unit.start_line <= unit.end_line <= line_count for unit in units_lst), source_path
        assert prepared_code.strip() or not code_text.strip(), source_path


# --- Sucha próba: nowa technologia bez zmian w rdzeniu ---

def test_technology_from_readme_runs_through_whole_graph(fake_technologies_dir, tmp_path) -> None:
    """Przykład z `technologies/README.md` (technologia `Toy`), włączony tylko przez plik i listę w configu, przechodzi skan, plan, notatki, przebieg, pytania i index.

    Dowód na zasadę „nowa technologia to jedna klasa”: graf, agenci i formaty nie wiedzą nic o plikach `.toy`.
    """
    # Jedyny blok kodu Pythona z README zapisany jako plik udawanej technologii.
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(repo_dir, "decodagents", "technologies", "README.md"), encoding="utf-8") as readme_file:
        python_blocks_lst = re.findall(r"```python\n(.*?)```", readme_file.read(), flags=re.S)
    assert len(python_blocks_lst) == 1
    write_technology_module(fake_technologies_dir, "fake_toy", python_blocks_lst[0])

    # Robot w nowej technologii: dwa pliki `.toy` (start i biblioteka) oraz plik konfiguracji.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    robot_files_dic = {
        "start.toy": "sub main\n  call pobierz\nend\n",
        "lib.toy": "sub pobierz\n  log ok\nend\n",
        "ustawienia.yml": "adres: http://system\n",
    }
    for file_name, file_text in robot_files_dic.items():
        with open(os.path.join(project_root, file_name), "w", encoding="utf-8", newline="") as robot_file:
            robot_file.write(file_text)

    # Graf na udawanym modelu (zapamiętuje prompty) z technologią `fake_toy` zamiast `python` w configu.
    prompts_lst = []
    respond_function = make_respond_function(make_plan_text())

    def respond_and_remember(messages: list) -> str:
        prompts_lst.append(messages[1].text)
        return respond_function(messages)

    fake_chat_model = _fakes.FakeChatModel(respond_function=respond_and_remember)
    graph_context = make_graph_context(project_root, fake_chat_model, technologies_lst=["fake_toy"])
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Skan: technologia z configu, punkt wejścia z technologii, jednostki z technologii, kolejność czytania od punktu wejścia.
    project_map = graph_state["project_map"]
    assert project_map.technology_name == "fake_toy"
    assert [entrypoint.relative_path for entrypoint in project_map.entrypoints_lst] == ["start.toy"]
    assert project_map.reading_order_lst == ["start.toy", "lib.toy", "ustawienia.yml"]
    library_file = next(source_file for source_file in project_map.note_files_lst if source_file.relative_path == "lib.toy")
    assert [(unit.unit_name, unit.start_line, unit.end_line) for unit in library_file.units_lst] == [("pobierz", 1, 3)]

    # Notatki wszystkich trzech plików bez błędów i bez problemów w stanie; analityk dostał kod z numerami linii.
    assert [note_result.relative_path for note_result in graph_state["notes_lst"]] == project_map.reading_order_lst
    assert all(note_result.error_text == "" for note_result in graph_state["notes_lst"])
    assert graph_state.get("problems_lst", []) == []
    assert any("1 | sub main" in prompt_text for prompt_text in prompts_lst)

    # Wyniki na dysku: notatki plików i index z nazwą technologii.
    output_dir = graph_context.output.output_dir
    for note_path in project_map.reading_order_lst:
        assert os.path.isfile(os.path.join(output_dir, "notatki", "pliki", note_path) + ".md")
    with open(os.path.join(output_dir, "index.md"), encoding="utf-8") as index_file:
        assert "fake_toy" in index_file.read()
