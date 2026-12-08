# Roboforge

Framework do robotów w Pythonie: klasa robota dziedziczy po `_Worker` i jest uruchamiana przez `Launcher` z biblioteki roboforge. W kodzie robota rozpoznasz go po `from roboforge` albo `import roboforge`. Kod frameworka leży w `roboforge/**`; numery linii w tym opisie (np. launcher.py:19) dotyczą kodu frameworka, a nie kodu robota.

Opis powstał ze szkicu kodu frameworka (launcher.py, processing/flow.py, processing/_worker.py, processing/exceptions.py, README.md), 2026-12-03.

## Cykl życia
1. **Inicjalizacja** - punkt: `initialization`
   Uruchomienie zaczyna `Launcher.run` (launcher.py:19): dla każdego workera przekazanego przez `set_worker` wywołuje `Flow.start` (flow.py:117). Framework wykonuje tylko te etapy, których metody są zdefiniowane bezpośrednio w klasie workera (odczyt `__dict__` klasy, launcher.py:24) - metoda odziedziczona po innej klasie robota jest pomijana. Inicjalizacja ma sprawdzić, że systemy działają (logowanie, otwarcie aplikacji).
2. **Pobranie danych** - punkt: `get_data`
   Zwraca listę słowników - każdy słownik to jedna transakcja (flow.py:34-46).
3. **Przetwarzanie transakcji** - punkt: `automation_process`
   Wywoływane osobno dla każdego elementu listy z `get_data`, z ponowieniami przy błędzie technicznym (flow.py:61-95).
4. **Obsługa błędu transakcji** - punkt: `on_error`
   Wywoływane po każdym wyjątku w przetwarzaniu transakcji, z elementem transakcji i obiektem wyjątku (flow.py:108-114).
5. **Zakończenie** - punkt: `end_process`
   Wywoływane raz po wszystkich transakcjach z całą listą danych: zamknięcie aplikacji, sprzątanie, raport (flow.py:98-105).

## Punkty rozszerzenia
- `initialization` - zakres: przebieg - przygotowanie systemów przed pobraniem danych; opcjonalna
- `get_data` - zakres: przebieg - pobranie listy transakcji (lista słowników); opcjonalna
- `automation_process` - zakres: transakcja - logika biznesowa jednej transakcji, argument `transaction_item`; jedyna obowiązkowa (abstrakcyjna w `_Worker`, _worker.py:29)
- `on_error` - zakres: błąd - reakcja na wyjątek w transakcji, argumenty `transaction_item` i `error_instance`; opcjonalna
- `end_process` - zakres: przebieg - zakończenie i sprzątanie, argument `transaction_data` (cała lista); opcjonalna

## Transakcja
Transakcja to jeden słownik z listy zwróconej przez `get_data`; framework przekazuje go do `automation_process` jako `transaction_item` i numeruje transakcje w konsoli (numer, liczba wszystkich, numer próby).
- Gdy `get_data` zwróci coś innego niż listę, framework zapisuje ostrzeżenie i nie przetwarza żadnej transakcji (flow.py:39-42).
- Gdy worker nie ma `get_data`, framework przetwarza jedną sztuczną transakcję (słownik z kluczem `easter`, flow.py:46), więc `automation_process` wykona się raz.
- `_Worker` ma pole `batch_size_limit` (domyślnie 10, _worker.py:16), ale framework go nie używa - nie ogranicza liczby transakcji.

## Wyjątki
- `BusinessRuleException` (exceptions.py:1) - błąd biznesowy: niepełne albo błędne dane, transakcji nie da się dokończyć. Framework wywołuje `on_error` i przechodzi do następnej transakcji bez ponawiania (flow.py:82-86).
- Każdy inny wyjątek w `automation_process` - błąd techniczny: framework wywołuje `on_error` i ponawia transakcję; liczba ponowień to `Flow.max_retry` (domyślnie 1, flow.py:11), czyli najwyżej dwie próby, potem przejście do następnej transakcji (flow.py:87-94).
- `on_error` uruchamia się tylko wtedy, gdy worker ma też zdefiniowaną metodę `end_process` - warunek w kodzie frameworka sprawdza nazwę `end_process` (flow.py:110). Robot z `on_error`, ale bez `end_process`, nie obsłuży błędów.
- Wyjątek w `initialization` kończy uruchomienie: nie ma pobrania danych, transakcji ani `end_process` (flow.py:120-124).
- Wyjątek w `get_data` przerywa robota - framework loguje traceback i rzuca wyjątek dalej (flow.py:126-130).
- Wyjątek w `end_process` jest tylko logowany (flow.py:135-138).
- `ElementNotFoundException` (exceptions.py:10) - zgłaszany przez pomocnika stron `_Webpage`, gdy element strony nie pojawi się w czasie oczekiwania; poza `BusinessRuleException`, więc framework go ponawia.
- Pomocnicy frameworka, z których korzysta robot: `get_config` (odczyt YAML), `set_logger` (logi w katalogu `logs`, plik na dzień, format `%Y%m%d`), `_Webpage` (Selenium, domyślnie przeglądarka Edge), `cron_job` (uruchamianie według wyrażenia cron).
