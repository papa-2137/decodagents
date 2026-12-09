"""Testy `decodagents/progress.py`: linie logu, etapy, błędy, zapisy z wielu wątków i sumy zużycia modeli."""

import os
import re
import threading

import pytest

import decodagents.progress as _progress


def make_run_log(
    tmp_path,
) -> _progress.RunLog:
    """Tworzy `RunLog` zapisujący w katalogu `tmp_path` i niewypisujący niczego na ekran."""
    run_log = _progress.RunLog(str(tmp_path), show_on_screen=False)
    return run_log


def read_log_lines(
    run_log: _progress.RunLog,
) -> list:
    """Zwraca linie pliku `run_log.txt` danego `RunLog` jako listę napisów bez końców linii."""
    with open(run_log.log_file_path, encoding="utf-8") as log_file:
        log_lines_lst = log_file.read().splitlines()

    return log_lines_lst


def capture_printed_lines(
    monkeypatch,
) -> list:
    """Podmienia funkcję `print` na funkcję zbierającą wypisane linie i zwraca listę, do której te linie trafiają.

    Podmiana trwa do końca testu. Zastępuje `capsys`, bo wystarcza do sprawdzenia, co `RunLog` wypisuje na ekran.
    """
    # Lista na linie wypisane na ekran w czasie testu
    printed_lines_lst = []

    # Funkcja zastępująca `print`: odkłada wypisaną linię na liście zamiast pokazać ją na ekranie
    def collect_printed_line(printed_line, flush):
        printed_lines_lst.append(printed_line)

    # Podmiana `print` na tę funkcję
    monkeypatch.setattr("builtins.print", collect_printed_line)

    return printed_lines_lst


def raise_value_error() -> None:
    """Zgłasza błąd `ValueError`, żeby test miał prawdziwy traceback z nazwą tej funkcji."""
    raise ValueError("zły plik")


# --- Linie postępu ---

def test_write_creates_log_file_on_first_line(tmp_path):
    # Przygotowanie logu, który jeszcze nic nie zapisał.
    run_log = make_run_log(tmp_path)
    log_existed_before_write = os.path.exists(run_log.log_file_path)

    # Zapis pierwszej linii.
    run_log.write("scan", "znaleziono 12 plików")

    # Sprawdzenie, czy plik i katalog roboczy powstały dopiero przy zapisie, a linia ma format `[gg:mm:ss] etap: tekst`.
    log_lines_lst = read_log_lines(run_log)
    assert log_existed_before_write is False
    assert len(log_lines_lst) == 1
    assert re.fullmatch(r"\[\d\d:\d\d:\d\d\] scan: znaleziono 12 plików", log_lines_lst[0])


def test_lines_are_in_file_immediately_and_in_order(tmp_path):
    # Zapis pierwszej linii i odczyt pliku zaraz po nim.
    run_log = make_run_log(tmp_path)
    run_log.write("scan", "pierwsza")
    lines_after_first_write_lst = read_log_lines(run_log)

    # Zapis drugiej linii.
    run_log.write("planner", "druga")

    # Sprawdzenie, czy pierwsza linia była w pliku od razu, a obie są w kolejności zapisu.
    messages_lst = [log_line.split("] ", 1)[1] for log_line in read_log_lines(run_log)]
    assert len(lines_after_first_write_lst) == 1
    assert messages_lst == ["scan: pierwsza", "planner: druga"]


@pytest.mark.parametrize("show_on_screen, expected_printed_count", [(True, 1), (False, 0)])
def test_write_prints_line_on_screen_only_when_enabled(tmp_path, monkeypatch, show_on_screen, expected_printed_count):
    # Zbieranie linii wypisywanych na ekran.
    printed_lines_lst = capture_printed_lines(monkeypatch)

    # Zapis jednej linii w logu z włączonym albo wyłączonym ekranem.
    run_log = _progress.RunLog(str(tmp_path), show_on_screen=show_on_screen)
    run_log.write("scan", "praca")

    # Sprawdzenie, czy na ekran trafiła ta sama linia co do pliku (albo żadna) i czy plik jest zapisany zawsze.
    log_lines_lst = read_log_lines(run_log)
    assert len(printed_lines_lst) == expected_printed_count
    assert printed_lines_lst == log_lines_lst[:expected_printed_count]
    assert len(log_lines_lst) == 1


# --- Etapy ---

def test_measure_stage_writes_start_and_duration(tmp_path):
    # Log, w którym etap zostanie zmierzony.
    run_log = make_run_log(tmp_path)

    # Wykonanie etapu, który zapisuje jedną własną linię.
    with run_log.measure_stage("scan"):
        # Linia zapisana w środku etapu.
        run_log.write("scan", "praca")

    # Sprawdzenie, czy log ma linię początku, linię z etapu i linię końca z czasem trwania.
    log_lines_lst = read_log_lines(run_log)
    assert log_lines_lst[0].endswith("scan: start")
    assert log_lines_lst[1].endswith("scan: praca")
    assert re.search(r"scan: koniec \(\d+\.\d s\)$", log_lines_lst[2])


def test_interrupted_stage_leaves_log_and_passes_exception(tmp_path):
    # Log, w którym etap zostanie przerwany.
    run_log = make_run_log(tmp_path)

    # Przerwanie etapu błędem w jego środku; błąd musi wyjść z `with` na zewnątrz.
    with pytest.raises(RuntimeError):
        with run_log.measure_stage("analyst"):
            # Linia zapisana przed błędem i sam błąd.
            run_log.write("analyst", "plik 1 gotowy")
            raise RuntimeError("awaria")

    # Sprawdzenie, czy w logu zostało wszystko do chwili błędu i linia o przerwaniu z czasem.
    log_lines_lst = read_log_lines(run_log)
    assert log_lines_lst[1].endswith("analyst: plik 1 gotowy")
    assert re.search(r"analyst: przerwany po \d+\.\d s$", log_lines_lst[2])


# --- Błędy ---

def test_write_error_writes_summary_line_and_traceback(tmp_path):
    # Log, w którym zostanie zapisany błąd.
    run_log = make_run_log(tmp_path)

    # Złapanie prawdziwego błędu i zapisanie go w logu.
    try:
        raise_value_error()
    except ValueError as raised_error:
        run_log.write_error("main", raised_error)

    # Sprawdzenie, czy log ma linię z typem i treścią błędu, a pod nią traceback z miejscem wyjątku.
    log_lines_lst = read_log_lines(run_log)
    assert log_lines_lst[0].endswith("main: BŁĄD: ValueError: zły plik")
    assert log_lines_lst[1].startswith("Traceback")
    assert any("raise_value_error" in log_line for log_line in log_lines_lst)
    assert log_lines_lst[-1] == "ValueError: zły plik"


def test_write_error_prints_only_summary_line_on_screen(tmp_path, monkeypatch):
    # Zbieranie linii wypisywanych na ekran.
    printed_lines_lst = capture_printed_lines(monkeypatch)

    # Log z włączonym ekranem.
    run_log = _progress.RunLog(str(tmp_path), show_on_screen=True)

    # Złapanie prawdziwego błędu i zapisanie go w logu.
    try:
        raise_value_error()
    except ValueError as raised_error:
        run_log.write_error("main", raised_error)

    # Sprawdzenie, czy na ekranie jest jedna linia bez tracebacku, a plik ma ich więcej.
    log_lines_lst = read_log_lines(run_log)
    assert len(printed_lines_lst) == 1
    assert printed_lines_lst[0].endswith("main: BŁĄD: ValueError: zły plik")
    assert len(log_lines_lst) > 2


# --- Zapisy z wielu wątków ---

def test_parallel_writes_keep_every_line_whole(tmp_path):
    # Log i liczba linii zapisywanych przez jeden wątek.
    run_log = make_run_log(tmp_path)
    lines_per_thread = 25

    # Funkcja wątku: zapisuje w logu serię długich linii z numerem wątku.
    def write_many_lines(thread_number):
        # Każda linia jest długa, żeby ewentualne mieszanie się zapisów było widać.
        for line_number in range(lines_per_thread):
            run_log.write(f"thread{thread_number}", f"linia {line_number} " + "x" * 200)

    # Przygotowanie ośmiu wątków z tą funkcją.
    threads_lst = []
    for thread_number in range(8):
        # Numer wątku jest przekazywany funkcji jako argument.
        thread_arguments = (thread_number,)
        new_thread = threading.Thread(target=write_many_lines, args=thread_arguments)
        threads_lst.append(new_thread)

    # Uruchomienie wszystkich wątków naraz.
    for started_thread in threads_lst:
        started_thread.start()

    # Poczekanie na koniec wszystkich wątków.
    for started_thread in threads_lst:
        started_thread.join()

    # Sprawdzenie, czy w pliku jest 200 linii i każda jest cała, nie pomieszana z inną.
    log_lines_lst = read_log_lines(run_log)
    assert len(log_lines_lst) == 8 * lines_per_thread
    assert all(re.fullmatch(r"\[\d\d:\d\d:\d\d\] thread\d: linia \d+ x{200}", log_line) for log_line in log_lines_lst)


# --- Zużycie modeli ---

def test_write_usage_logs_sums_of_recorded_calls(tmp_path):
    # Zapisanie dwóch wywołań modeli i zapis sum zużycia.
    run_log = make_run_log(tmp_path)
    run_log.record_usage(2_000_000, 500_000, 3.0)
    run_log.record_usage(1_000_000, 1_000_000, 5.5)
    run_log.write_usage()

    # Sprawdzenie, czy ostatnia linia logu podsumowuje zużycie.
    log_lines_lst = read_log_lines(run_log)
    assert log_lines_lst[-1].endswith("podsumowanie: wywołania modelu: 2, tokeny wej./wyj.: 3000000/1500000, czas modeli: 8.5 s")


def test_write_usage_without_calls_logs_zeros(tmp_path):
    # Zapis zużycia w logu, w którym nie zapisano żadnego wywołania modelu.
    run_log = make_run_log(tmp_path)
    run_log.write_usage()

    # Sprawdzenie, czy log pokazuje zera, a nie ukrywa linii.
    log_lines_lst = read_log_lines(run_log)
    assert log_lines_lst[-1].endswith("podsumowanie: wywołania modelu: 0, tokeny wej./wyj.: 0/0, czas modeli: 0.0 s")
