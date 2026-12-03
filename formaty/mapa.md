# <robot> - mapa projektu

<!-- Plik składa kod po skanie, przed pierwszym wywołaniem modelu. Plik roboczy: _robocze/mapa.md.
Do przeglądu przez człowieka: czy skaner dobrze widzi projekt, zanim zapłacimy za model.
kiedy czytać: Plik roboczy: mapa projektu ze skanera (role plików, punkty, zasięgi, dopasowania wiedzy) - do sprawdzenia przed analizą. -->

Wygenerowano: <data>
Katalog: `<katalog>`
Technologia: <technologia>
Framework: <framework>

## Drzewo plików
<!-- wymagane | linie: drzewo | pisze: kod
Wszystkie pliki projektu po pominięciu katalogów z `scan.ignore`, środowisk wirtualnych i katalogów wyników, w bloku kodu: ścieżka, rola, rozmiar, zasięg. -->

## Punkty wejścia
<!-- opcjonalne | linie: punkty_wejscia | pisze: kod
Miejsca, od których zaczyna się uruchomienie robota.
wzór: - `<plik>`:<linia:liczba> - <powod>
-->

## Punkty frameworka
<!-- opcjonalne | linie: punkty_frameworka | pisze: kod
Metody robota wpięte we framework: zakres z pliku wiedzy frameworka i pliki robota używane przez samą metodę.
wzór: - `<punkt>` - zakres: <zakres> - `<plik>`:<linia:liczba> - `<jednostka>` - używa: <uzywa:lista>
wzór elementu listy: `<uzywany>`
wartości zakres: przebieg, transakcja, błąd
-->

## Zasięgi
<!-- opcjonalne | linie: zasiegi | pisze: kod
Zasięg każdego pliku kodu robota: raz na przebieg, w każdej transakcji, w obu albo nieustalony.
wzór: - `<plik>` - <zasieg>
wartości zasieg: przebieg, transakcja, oba, brak
-->

## Kolejność czytania
<!-- opcjonalne | linie: kolejnosc | pisze: kod
Pliki kodu robota od punktów wejścia wzdłuż odwołań; pliki nieosiągalne na końcu.
wzór: <nr:liczba>. `<plik>`
-->

## Odwołania
<!-- opcjonalne | linie: odwolania | pisze: kod
Pliki robota i pakiety zewnętrzne, do których odwołuje się każdy plik kodu.
wzór: - `<plik>` - pliki: <pliki:lista> - pakiety: <pakiety:lista>
wzór elementu listy: `<nazwa>`
-->

## Dopasowania wiedzy
<!-- opcjonalne | linie: wiedza | pisze: kod
Pliki bazy wiedzy, których wzorce z `Rozpoznanie` kod znalazł w pliku robota, z numerami linii.
wzór: - `<plik>` - `<plik_wiedzy>` (<rodzaj>) - linie: <linie:lista>
wzór elementu listy: <linia:liczba>
-->

## Pominięte i sekrety
<!-- opcjonalne | linie: pominiete | pisze: kod
Pliki, których treść nie trafia do analizy: pliki frameworka i sekrety (tylko nazwa i rozmiar).
wzór: - `<plik>` - <powod>
-->
