"""Testy `decodagents/state.py`: reguła łączenia list wyników w stanie grafu i zachowanie pól przy dopisywaniu."""

import operator
import typing

import pytest

from langgraph.graph import END, START, StateGraph

import decodagents.model as _model
import decodagents.state as _state


# --- Reguły łączenia ---

@pytest.mark.parametrize(
    "field_name",
    ["notes_lst", "questions_lst", "problems_lst"],
)
def test_result_lists_are_joined_by_adding(
    field_name: str,
) -> None:
    """Każda lista wyników stanu ma regułę łączenia `operator.add`, więc równoległe węzły dopisują, a nie nadpisują."""
    # Opis pól stanu razem z adnotacjami (reguła łączenia leży w metadanych adnotacji).
    state_hints_dic = typing.get_type_hints(_state.RunState, include_extras=True)
    field_hint = state_hints_dic[field_name]

    # Sprawdzenie, czy jedyną metadaną pola jest dodawanie list.
    assert field_hint.__metadata__ == (operator.add,)


def test_nodes_append_notes_and_keep_other_fields() -> None:
    """Dwa węzły dopisujące do `notes_lst` dają listę z obiema notatkami w kolejności, a pole `project_root` zostaje."""
    # Dwa węzły, z których każdy zwraca jedną notatkę.
    first_note = _model.NoteResult("a.py")
    second_note = _model.NoteResult("b.py")

    def add_first_note(graph_state: _state.RunState) -> dict:
        first_update_dic = {"notes_lst": [first_note]}
        return first_update_dic

    def add_second_note(graph_state: _state.RunState) -> dict:
        second_update_dic = {"notes_lst": [second_note]}
        return second_update_dic

    # Graf start -> pierwszy węzeł -> drugi węzeł -> koniec, uruchomiony ze stanem początkowym z katalogiem robota.
    state_graph = StateGraph(_state.RunState)
    state_graph.add_node("first", add_first_note)
    state_graph.add_node("second", add_second_note)
    state_graph.add_edge(START, "first")
    state_graph.add_edge("first", "second")
    state_graph.add_edge("second", END)
    initial_state = {"project_root": "/robot"}
    final_state = state_graph.compile().invoke(initial_state)

    # Sprawdzenie, czy obie notatki są w stanie końcowym i czy katalog robota się nie zmienił.
    assert final_state["notes_lst"] == [first_note, second_note]
    assert final_state["project_root"] == "/robot"
