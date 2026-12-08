"""Testy `decodagents/model.py`: pola klas wymiany i domyślne wartości, które nie są współdzielone między obiektami."""

import decodagents.model as _model


# --- Wartości domyślne ---

def test_default_lists_and_dicts_are_not_shared_between_objects() -> None:
    """Każdy obiekt ma własne listy i słowniki, więc dopisanie do jednego nie zmienia drugiego."""
    # Dwa obiekty każdej klasy wymiany, w których zmieniamy tylko pierwszy.
    first_file = _model.SourceFile("a.py", "kod", 10)
    second_file = _model.SourceFile("b.py", "kod", 10)
    first_file.units_lst.append("jednostka")

    first_files_lst = [first_file]
    second_files_lst = [second_file]
    first_map = _model.ProjectMap("robot", "/robot", "Python", first_files_lst)
    second_map = _model.ProjectMap("robot", "/robot", "Python", second_files_lst)
    first_map.empty_paths_lst.append("a.py")

    first_plan = _model.Plan()
    second_plan = _model.Plan()
    first_plan.hints_dic["a.py"] = "wskazówka"
    first_plan.reading_order_lst.append("a.py")

    first_result = _model.NoteResult("a.py")
    second_result = _model.NoteResult("b.py")
    first_result.problems_lst.append("problem")

    # Drugie obiekty zostały puste.
    assert second_file.units_lst == []
    assert second_map.empty_paths_lst == []
    assert (second_plan.hints_dic, second_plan.reading_order_lst) == ({}, [])
    assert second_result.problems_lst == []
