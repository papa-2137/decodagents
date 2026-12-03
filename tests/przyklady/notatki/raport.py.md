# Notatka: raport.py

Plik: `raport.py`
Rola: source
Zasięg: brak
Punkty frameworka: brak
Wygenerowano: 2026-12-03

## Cel
Z wyniku przetwarzania zamówień (plik JSON) buduje dzienny raport w Excelu z czterema arkuszami: podsumowanie, klienci, kraje, odrzucone pliki.

## Rola w przepływie
Drugi krok robota: uruchamiany po `przetwarzanie.py`, które zapisuje plik wyników czytany tutaj (wg komentarza w `przetwarzanie.py`). Nie przetwarza zamówień, tylko formatuje gotowe sumy. Robot nie ma frameworka, więc plik jest samodzielnym skryptem z punktem wejścia `main`.

## Funkcje
- `main` (13-71) - wczytuje wyniki, buduje skoroszyt z czterema arkuszami i zapisuje go; zwraca kod wyjścia 0 albo 1

## Czynności
1. **Wczytaj plik wyników z dzisiejszą datą** (`main`:14)
   Składa nazwę pliku z bieżącej daty, sprawdza czy plik istnieje i wczytuje go jako JSON. Gdy pliku nie ma, kończy z komunikatem i kodem 1.
   - Czyta: `dane/wyjscie/wyniki_<RRRRMMDD>.json` (plik)
   - Zapisuje: brak
   - System: brak
   - Pewność: z kodu
2. **Zbuduj cztery arkusze** (`main`:23)
   Z wczytanych sum tworzy arkusze: Podsumowanie (łączne liczby i tabela przetworzonych plików), Klienci i Kraje (posortowane po nazwie), Odrzucone (plik i powód).
   - Czyta: brak
   - Zapisuje: brak
   - System: brak
   - Pewność: z kodu
3. **Pogrub wiersze nagłówkowe** (`main`:59)
   W każdym arkuszu pierwszy wiersz dostaje pogrubioną czcionkę.
   - Czyta: brak
   - Zapisuje: brak
   - System: brak
   - Pewność: z kodu
4. **Zapisz raport** (`main`:64)
   Zapisuje skoroszyt jako raport z dzisiejszą datą. Gdy plik jest zablokowany (np. otwarty w Excelu), kończy z komunikatem i kodem 1.
   - Czyta: brak
   - Zapisuje: `dane/wyjscie/raport_<RRRRMMDD>.xlsx` (plik)
   - System: brak
   - Pewność: z kodu

## Ustawienia
- `OUTPUT_DIR` (stała w kodzie, linia 10) - katalog wyników, domyślnie `dane/wyjscie`; tu czytany plik wyników i zapisywany raport

## Błędy i wyjątki
- `main`:16 - brak pliku wyników z dzisiejszą datą - komunikat z poleceniem uruchomienia przetwarzania i kod wyjścia 1 - rodzaj: techniczny
- `main`:67 - PermissionError przy zapisie raportu (plik otwarty w Excelu) - komunikat z prośbą o zamknięcie pliku i kod wyjścia 1 - rodzaj: techniczny

## Systemy i dostępy
Brak.

## Wymagania środowiska
- Biblioteka `openpyxl` (Workbook, Font).
- Skrypt uruchamiany z katalogu głównego robota (ścieżka względna `dane/wyjscie`).
- Plik wyników z dzisiejszą datą musi już istnieć.

## Terminy
- `wyniki_<data>.json` - plik z sumami zamówień zapisany przez `przetwarzanie.py`, wejście raportu

## Uwagi utrzymaniowe
- Klucze pliku wyników (`data`, `zamowien`, `bledne_wiersze`, `duplikaty`, `suma_wartosc`, `suma_rabatow`, `suma_do_zaplaty`, `pliki_przetworzone`, `klienci`, `kraje`, `pliki_odrzucone`) muszą zgadzać się z tym, co zapisuje `przetwarzanie.py`; zmiana po jednej stronie psuje drugą.
- Data w nazwie pliku to dzień uruchomienia, więc raport uruchomiony po północy nie znajdzie wyników z poprzedniego dnia.

## Niepewne
- Brak obsługi uszkodzonego JSON i brakujących kluczy: wyjątek (`JSONDecodeError`, `KeyError`) nie jest łapany, robot zakończy się błędem Pythona.
