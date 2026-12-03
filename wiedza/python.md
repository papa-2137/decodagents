# Python

Rodzaj: technologia
Kiedy użyć: Każdy plik robota w Pythonie.
Rozpoznanie: `import`, `def`

<!-- Wiedza rdzenia o technologii: jak czytać robota w Pythonie. Zespół może ją zastąpić plikiem o tej samej nazwie w zespol/wiedza/. -->

## Punkty wejścia
- Plik z blokiem `if __name__ == "__main__":` jest uruchamiany bezpośrednio (`python plik.py`, często ze skryptu `.bat` albo `.ps1`).
- `sys.exit(kod)` i `return` z funkcji `main` ustalają kod wyjścia procesu - skrypt uruchamiający może od niego zależeć.

## Ustawienia
- `os.environ[...]`, `os.getenv(...)` - zmienne środowiskowe (rodzaj: zmienna środowiskowa); wartości sekretów nie wpisujemy, tylko nazwę zmiennej.
- Stałe na poziomie modułu pisane wielkimi literami (np. `OUTPUT_DIR`) - stałe w kodzie.
- `sys.argv`, `argparse` - argumenty uruchomienia.
- Odczyt `.yaml`, `.json`, `.ini`, `.env` - plik konfiguracyjny.

## Dane
- `open(...)`, `csv`, `json`, `openpyxl`, `pandas` - odczyt i zapis plików; tryb `"r"` czyta, `"w"`/`"a"` zapisuje.
- `requests`, `httpx` - wywołania API (zasób: adres usługi); `selenium`, `playwright` - strona WWW.

## Błędy
- `try/except` to miejsce obsługi błędu; `raise` to zgłoszenie błędu. Wyjątek nieobsłużony kończy skrypt z tracebackiem.
- `except Exception` albo samo `except:` łapie wszystkie błędy - warto zapisać, co dzieje się dalej (kontynuacja, ponowienie, zakończenie).
