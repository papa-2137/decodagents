# Notatka: raport.py

Plik: `raport.py`
Rola: kod
Wygenerowano: 2026-12-08

## Cel
Plik buduje dzienny raport Excel (XLSX) z wyników przetwarzania zamówień zapisanych w pliku JSON z bieżącego dnia. Raport ma cztery arkusze: podsumowanie, klienci, kraje i odrzucone pliki.

## Rola w przepływie
Jest to drugi punkt wejścia robota. Uruchamia go `run.bat` (linia 10) po `przetwarzanie.py` (`run.bat`, linia 5) i tylko wtedy, gdy przetwarzanie zakończyło się sukcesem. Plik wymaga, żeby `przetwarzanie.py` wcześniej zapisał `dane/wyjscie/wyniki_<RRRRMMDD>.json` z dzisiejszą datą; gdy go brak, kończy się kodem 1 z komunikatem. Wynikowy raport jest końcowym artefaktem w `dane/wyjscie/`.

## Funkcje
- `main` (13-71) - czyta dzisiejszy plik wyników JSON, buduje skoroszyt z czterema arkuszami, pogrubia nagłówki i zapisuje raport XLSX. Zwraca 0 przy sukcesie, 1 przy braku pliku wyników albo błędzie zapisu.

## Czynności
1. **Ustal dzisiejszą datę i ścieżkę pliku wyników** (`main`:14-15)
   Pobiera datę systemową w formacie `RRRRMMDD` i składa z niej oraz z `OUTPUT_DIR` ścieżkę `dane/wyjscie/wyniki_<RRRRMMDD>.json`. Data pochodzi z zegara systemowego, a nie z danych.
2. **Sprawdź, czy plik wyników istnieje** (`main`:16-18)
   Gdy pliku nie ma, wypisuje komunikat z poleceniem uruchomienia `przetwarzanie.py` i kończy działanie kodem 1.
3. **Wczytaj wyniki z JSON** (`main`:19-21)
   Otwiera `dane/wyjscie/wyniki_<RRRRMMDD>.json` w UTF-8 i wczytuje go do słownika `w`. Dalej używa kluczy: `data`, `zamowien`, `bledne_wiersze`, `duplikaty`, `suma_wartosc`, `suma_rabatow`, `suma_do_zaplaty`, `pliki_przetworzone`, `klienci`, `kraje`, `pliki_odrzucone`.
4. **Zbuduj arkusz „Podsumowanie”** (`main`:23-39)
   Tworzy skoroszyt i nazywa pierwszy arkusz „Podsumowanie”. Wpisuje tytuł z datą (linia 26), sześć liczb: zamówienia, błędne wiersze, duplikaty, wartość, rabaty i kwota do zapłaty (linie 29-34), a pod nimi tabelę przetworzonych plików z klucza `pliki_przetworzone`. W linii 27 ustawia czcionkę tytułu na pogrubioną o rozmiarze 14, ale krok 8 ją nadpisuje. Kolumna A ma szerokość 32.
5. **Zbuduj arkusz „Klienci”** (`main`:41-46)
   Dodaje arkusz z nagłówkiem i wierszem na każdego klienta z klucza `klienci`, posortowanych po kluczu: zamówienia, wartość, rabaty i kwota do zapłaty. Kolumna A ma szerokość 28.
6. **Zbuduj arkusz „Kraje”** (`main`:48-51)
   Dodaje arkusz z wierszem na każdy kraj z klucza `kraje`, posortowany po kluczu: liczba zamówień i kwota do zapłaty.
7. **Zbuduj arkusz „Odrzucone”** (`main`:53-57)
   Dodaje arkusz z listą odrzuconych plików i powodem odrzucenia z klucza `pliki_odrzucone`. Kolumna A ma szerokość 32.
8. **Pogrub nagłówki** (`main`:59-62)
   We wszystkich czterech arkuszach ustawia `Font(bold=True)` dla niepustych komórek pierwszego wiersza. Ta czcionka zastępuje wcześniejszą, także w A1 (tytuł traci rozmiar 14 z linii 27) i w B1 z datą.
9. **Zapisz raport XLSX** (`main`:64-71)
   Zapisuje skoroszyt jako `dane/wyjscie/raport_<RRRRMMDD>.xlsx`. Przy `PermissionError` (np. plik otwarty w Excelu) wypisuje komunikat i zwraca 1, przy sukcesie wypisuje „zapisano raport” i zwraca 0.

## Dane
- `dane/wyjscie/wyniki_<RRRRMMDD>.json` (plik, czyta) - zagregowane wyniki przetwarzania zamówień z dnia: liczniki, sumy, tabele przetworzonych plików, klientów, krajów i odrzuconych plików. Klucze są wymienione w kroku 3.
- `dane/wyjscie/raport_<RRRRMMDD>.xlsx` (plik, zapisuje) - raport z czterema arkuszami, nadpisywany przy ponownym uruchomieniu tego samego dnia.

## Ustawienia
- `OUTPUT_DIR` (stała w kodzie, linia 10) - katalog wyjściowy `dane/wyjscie`, liczony od katalogu uruchomienia. Z niego plik czyta wyniki JSON i do niego zapisuje raport.

## Błędy i wyjątki
- `main`:16-18 - brak pliku `wyniki_<RRRRMMDD>.json` z dzisiejszą datą: komunikat na standardowe wyjście i zwrot kodu 1. Rodzaj: techniczny.
- `main`:20 - uszkodzony albo niepoprawny JSON (`JSONDecodeError`): wyjątek nie jest łapany, więc skrypt kończy się tracebackiem. Rodzaj: nieokreślony.
- `main`:26 - brakujący klucz we wczytanym JSON (`KeyError`; pierwszy odczyt dotyczy klucza `data`, kolejne odczyty `w[...]` są w liniach 26-56): wyjątek nie jest łapany, więc skrypt kończy się tracebackiem. Rodzaj: nieokreślony.
- `main`:66-69 - `PermissionError` przy zapisie raportu (np. plik otwarty w Excelu): komunikat z prośbą o zamknięcie pliku i zwrot kodu 1. Rodzaj: techniczny.

## Systemy i dostępy
Brak.

## Wymagania środowiska
- Python z pakietem `openpyxl` (import `Workbook` i `Font`).
- Uruchomienie z katalogu robota, bo `OUTPUT_DIR` jest ścieżką względną.
- Prawo odczytu i zapisu w `dane/wyjscie/`.
- Wcześniejsze uruchomienie `przetwarzanie.py` tego samego dnia, które tworzy plik wyników.

## Terminy
- `wyniki_<RRRRMMDD>.json` - plik z zagregowanymi wynikami przetwarzania zamówień z danego dnia, wejście dla raportu.
- `raport_<RRRRMMDD>.xlsx` - dzienny raport Excel, wynik działania pliku.
- `<RRRRMMDD>` - dzisiejsza data systemowa w formacie `%Y%m%d`.

## Braki wiedzy
Brak.

## Uwagi utrzymaniowe
- Struktura JSON jest ukryta w kluczach używanych w `main`:26-56. Zmiana formatu w `przetwarzanie.py` wymaga zmiany tutaj.
- Data w nazwie pliku pochodzi z zegara systemowego. Jeśli przetwarzanie zakończy się po północy albo raport będzie uruchomiony innego dnia, plik wyników nie zostanie znaleziony.
- Raport dla danej daty jest nadpisywany przy ponownym uruchomieniu. Otwarty w Excelu plik blokuje zapis.
- Formatowanie tytułu w `main`:27 (rozmiar 14) jest bez efektu, bo pętla w `main`:59-62 nadpisuje czcionkę w A1. Żeby zachować większy tytuł, trzeba zmienić pętlę albo kolejność.

## Niepewne
- Nie wiadomo, czy `przetwarzanie.py` rzeczywiście zapisuje `dane/wyjscie/wyniki_<RRRRMMDD>.json` w takim formacie i z takimi kluczami. Plik tego nie potwierdza, wynika to tylko z komunikatu w linii 17 i z nazw kluczy.
- Typy wartości (liczby czy teksty) w JSON nie są widoczne w kodzie.
