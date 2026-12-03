"""Testy logu przebiegu (`decodagents/progress.py`)."""

import os
import re

import pytest

import decodagents.progress as _progress


# --- Dane testowe ---

def _make_log(
    tmp_path,
) -> _progress.RunLog:
    """Tworzy log w `_robocze/run_log.txt` bez wypisywania na ekran."""
    path = os.path.join(str(tmp_path), "_robocze", "run_log.txt")
    run_log = _progress.RunLog(path, show_on_screen=False)
    return run_log


def _read_lines(
    run_log: _progress.RunLog,
) -> list[str]:
    """Zwraca linie pliku logu."""
    with open(run_log.path, encoding="utf-8") as file:
        lines = file.read().splitlines()
    return lines


# --- Linie postępu ---

def test_write_creates_log_with_formatted_line(
    tmp_path,
) -> None:
    """Pierwsza linia tworzy katalog i plik logu w formacie `[gg:mm:ss] etap: tekst`."""
    run_log = _make_log(tmp_path)

    run_log.write("scan", "znaleziono 12 plików")

    lines = _read_lines(run_log)
    assert len(lines) == 1
    assert re.fullmatch(r"\[\d\d:\d\d:\d\d\] scan: znaleziono 12 plików", lines[0])


def test_lines_are_in_file_immediately_and_in_order(
    tmp_path,
) -> None:
    """Każda linia jest w pliku od razu po zapisie, w kolejności zapisu."""
    run_log = _make_log(tmp_path)

    run_log.write("scan", "pierwsza")
    first_read = _read_lines(run_log)
    run_log.write("planner", "druga")

    assert len(first_read) == 1
    assert [line.split("] ", 1)[1] for line in _read_lines(run_log)] == ["scan: pierwsza", "planner: druga"]


# --- Etapy ---

def test_stage_writes_start_and_duration(
    tmp_path,
) -> None:
    """Etap zapisuje linię początku i linię końca z czasem trwania."""
    run_log = _make_log(tmp_path)

    with run_log.stage("scan"):
        run_log.write("scan", "praca")

    lines = _read_lines(run_log)
    assert lines[0].endswith("scan: start")
    assert lines[1].endswith("scan: praca")
    assert re.search(r"scan: koniec \(\d+\.\d s\)$", lines[2])


def test_interrupted_stage_leaves_log_and_passes_exception(
    tmp_path,
) -> None:
    """Przerwany etap zostawia w pliku wszystko do chwili błędu i przepuszcza wyjątek."""
    run_log = _make_log(tmp_path)

    with pytest.raises(RuntimeError):
        with run_log.stage("analyst"):
            run_log.write("analyst", "plik 1 gotowy")
            raise RuntimeError("awaria")

    lines = _read_lines(run_log)
    assert lines[1].endswith("analyst: plik 1 gotowy")
    assert re.search(r"analyst: przerwany po \d+\.\d s$", lines[2])


# --- Błędy ---

def _raise_value_error() -> None:
    """Rzuca wyjątek, żeby test miał prawdziwy traceback."""
    raise ValueError("zły plik")


def test_error_writes_summary_line_and_traceback(
    tmp_path,
) -> None:
    """Błąd daje linię z typem i treścią, a pod nią traceback z miejscem wyjątku."""
    run_log = _make_log(tmp_path)

    try:
        _raise_value_error()
    except ValueError as error:
        run_log.error("main", error)

    lines = _read_lines(run_log)
    assert lines[0].endswith("main: BŁĄD: ValueError: zły plik")
    assert lines[1].startswith("Traceback")
    assert any("_raise_value_error" in line for line in lines)
    assert lines[-1] == "ValueError: zły plik"
