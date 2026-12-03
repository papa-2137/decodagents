"""Testy pytań kontrolnych (`decodagents/questions.py`): część z mapy i scalanie z pytaniami egzaminatora."""

import os

import decodagents.formats as _formats
import decodagents.graph as _graph
import decodagents.model as _model
import decodagents.questions as _questions
import tests.unit.test_flows as _test_flows
import tests.unit.test_graph as _test_graph


_EXAMINER_TEXT = (
    "## Dane\n1. Skąd plik bierze kwotę?\n   - Gdzie w kodzie: `src/pomocnik.py`:5, `src/pomocnik.py`:6\n   - Źródło: kod\n\n"
    "## Pliki\n1. Do czego służy plik?\n   - Gdzie w kodzie: `src/pomocnik.py`:1\n   - Źródło: egzaminator\n"
)


def _map_and_context(
    tmp_path,
) -> tuple:
    """Zwraca (mapa projektu przykładowego z dopasowaniem systemu CRM w `src/pomocnik.py`, kontekst)."""
    ctx = _test_graph._context_for(str(tmp_path))
    project_map = _graph.scan(_test_graph._EXAMPLE, ctx)
    helper = next(entry for entry in project_map.files if entry.path == "src/pomocnik.py")
    helper.knowledge.append(_model.KnowledgeMatch(name="crm.md", patterns=["crm"], lines=[3, 4, 8, 9]))
    result = (project_map, ctx)
    return result


def test_code_questions_from_map(
    tmp_path,
) -> None:
    """Z mapy: punkty wejścia i punkty frameworka (transakcja osobno), system z najwyżej trzema liniami, plik konfiguracyjny; bez technologii i frameworka z wiedzy."""
    project_map, ctx = _map_and_context(tmp_path)

    groups = _questions.code_questions(project_map, ctx.knowledge)

    assert set(groups) == {"pytania_przebieg", "pytania_transakcja", "pytania_systemy", "pytania_ustawienia"}
    assert len(groups["pytania_przebieg"]) == 2 + 4
    assert groups["pytania_przebieg"][0]["gdzie"] == [{"plik": "main.py", "linia": 31}]
    assert groups["pytania_transakcja"] == [{
        "pytanie": "Co robi robot w punkcie frameworka `automation_process` (`" + project_map.hooks[2].unit + "` w `main.py`)?",
        "gdzie": [{"plik": "main.py", "linia": 19}],
        "zrodlo": "kod",
    }]
    assert groups["pytania_systemy"][0]["pytanie"] == "Jak `src/pomocnik.py` korzysta z systemu CRM?"
    assert groups["pytania_systemy"][0]["gdzie"] == [{"plik": "src/pomocnik.py", "linia": line} for line in (3, 4, 8)]
    assert groups["pytania_ustawienia"][0]["gdzie"] == [{"plik": "config.yml", "linia": 1}]


def test_markdown_merges_code_and_examiner_with_numbering(
    tmp_path,
) -> None:
    """Plik: w grupie najpierw pytania z mapy, potem egzaminatora, numeracja od 1 w każdej grupie; źródło egzaminatora zawsze `egzaminator`; pusta odpowiedź bez pytań."""
    project_map, ctx = _map_and_context(tmp_path)
    template = _test_flows._template("pytania_kontrolne")
    examiner = _questions.examiner_questions({"src/pomocnik.py": _EXAMINER_TEXT, "src/raport.py": ""}, _formats.model_part(template))
    examiner["pytania_systemy"] = [{"pytanie": "Jak plik loguje się do CRM?", "gdzie": [{"plik": "src/pomocnik.py", "linia": "3"}], "zrodlo": "egzaminator"}]

    text, from_code, from_examiner = _questions.questions_markdown(
        "python", _questions.code_questions(project_map, ctx.knowledge), examiner, template, "2026-12-03 22:30",
    )

    assert (from_code, from_examiner) == (9, 3)
    assert _formats.check_form(text, template, "") == []
    assert "## Dane\n1. Skąd plik bierze kwotę?\n   - Gdzie w kodzie: `src/pomocnik.py`:5, `src/pomocnik.py`:6\n   - Źródło: egzaminator\n" in text
    assert "\n2. Jak plik loguje się do CRM?\n   - Gdzie w kodzie: `src/pomocnik.py`:3\n   - Źródło: egzaminator\n" in text
    assert "## Systemy\n1. Jak `src/pomocnik.py` korzysta z systemu CRM" in text
    assert "## Błędy\nBrak." in text


def test_write_questions_logs_counts(
    tmp_path,
) -> None:
    """Węzeł zapisuje `pytania_kontrolne.md` i linię z liczbą pytań z mapy, od egzaminatora i plików z odpowiedzią."""
    project_map, ctx = _map_and_context(tmp_path)

    path = _questions.write_questions(project_map, {"src/pomocnik.py": _EXAMINER_TEXT, "src/raport.py": ""}, ctx)

    assert path == os.path.join(str(tmp_path), "pytania_kontrolne.md")
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "questions: pytania_kontrolne.md: pytań z mapy 9, od egzaminatora 2 (plików 1/2)" in file.read()
