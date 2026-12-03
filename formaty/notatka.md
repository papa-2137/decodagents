# Notatka: <plik>

<!-- Nagłówek pisze kod, nie model. Zasięg: czy plik działa raz na przebieg, w każdej transakcji, w obu, czy nie da się tego ustalić (ze skanera). Punkty frameworka: metody tego pliku wpięte we framework, z zakresem, albo brak. Model pisze tylko sekcje od "## Cel". Wszystkie sekcje są zawsze obecne, w tej kolejności. Pusta sekcja opcjonalna zawiera dokładnie: Brak.
wartości rola: source, config, launch
wartości zasieg: przebieg, transakcja, oba, brak
kiedy czytać: Szczegóły jednego pliku robota: co robi krok po kroku, jakie dane czyta i zapisuje, błędy, ustawienia, systemy. -->

Plik: `<plik>`
Rola: <rola>
Zasięg: <zasieg>
Punkty frameworka: <punkty_frameworka>
Wygenerowano: <data>

## Cel
<!-- wymagane | scalanie: cel | linie: cel
Jedno do trzech zdań: po co ten plik istnieje i co robi robot dzięki niemu. Pisz o roli pliku, nie o jego budowie. -->

## Rola w przepływie
<!-- wymagane | scalanie: dopisz | linie: brak
Kiedy i przez co ten plik jest uruchamiany lub używany (kto go wywołuje, co dzieje się przed nim i po nim). Dla robota z frameworkiem wskaż punkt frameworka, w który plik się wpina. -->

## Funkcje
<!-- wymagane (source), opcjonalne (config, launch) | scalanie: dopisz | linie: funkcje
Każda funkcja, metoda i klasa w osobnej linii, w kolejności z pliku. Numery linii dotyczą całego pliku (nawet gdy analizujesz tylko jego fragment). Opis nie zawiera ciągu spacja-myślnik-spacja.
wzór: - `<nazwa>` (<od:liczba>-<do:liczba>) - <opis>
-->

## Czynności
<!-- wymagane | scalanie: dopisz-numeruj | linie: czynnosci
Kroki, które plik wykonuje, w kolejności wykonania. Każdy krok to linia z numerem, pod nią wcięte (trzy spacje) jedno do trzech zdań opisu i cztery wcięte linie: Czyta, Zapisuje, System, Pewność. Numer linii po dwukropku to linia kroku w pliku; dla pliku bez funkcji w miejscu funkcji wpisz nazwę pliku albo etykiety. Czyta i Zapisuje to lista zasobów oddzielona przecinkami albo słowo brak; rodzaj zasobu w nawiasie (plik, zmienna środowiskowa, kolejka, baza, strona WWW, schowek itp.). System to nazwa systemu zewnętrznego albo brak. Nigdy nie wpisuj wartości sekretów (haseł, kluczy, zawartości certyfikatów), tylko ich nazwy i rodzaj.
Przykład:
1. **Zaloguj do OMNI** (`OmniPage.login`:15)
   Otwiera stronę logowania i wpisuje dane konta technicznego.
   - Czyta: `OMNI_USER` (zmienna środowiskowa)
   - Zapisuje: brak
   - System: OMNI
   - Pewność: z kodu
wzór: <nr:liczba>. **<tytul>** (`<funkcja>`:<linia:liczba>)
wzór podrzędny: - Czyta: <czyta:lista>
wzór podrzędny: - Zapisuje: <zapisuje:lista>
wzór podrzędny: - System: <system>
wzór podrzędny: - Pewność: <pewnosc>
wzór elementu listy: `<nazwa>` (<rodzaj>)
wartości pewnosc: z kodu, z bazy wiedzy, domysł
-->

## Ustawienia
<!-- opcjonalne | scalanie: dopisz | linie: ustawienia
Każde ustawienie, od którego zależy działanie pliku: co oznacza i jaką ma wartość domyślną. Bez wartości sekretów.
wzór: - `<nazwa>` (<rodzaj>, linia <linia:liczba>) - <opis>
wartości rodzaj: stała w kodzie, zmienna środowiskowa, plik konfiguracyjny, argument
-->

## Błędy i wyjątki
<!-- opcjonalne | scalanie: dopisz | linie: bledy
Każde miejsce, w którym plik obsługuje awarię lub ją zgłasza: sytuacja i reakcja robota. W opisach nie używaj ciągu spacja-myślnik-spacja (użyj przecinka lub dwukropka).
wzór: - `<funkcja>`:<linia:liczba> - <sytuacja> - <reakcja> - rodzaj: <rodzaj>
wartości rodzaj: techniczny, biznesowy, nieokreślony
-->

## Systemy i dostępy
<!-- opcjonalne | scalanie: unikalne | linie: systemy
Każdy system zewnętrzny, z którym plik rozmawia: jak robot się łączy i czego wymaga. Źródło to: kod albo baza wiedzy, <nazwa pliku wiedzy>. Dostęp z bazy wiedzy wpisz tylko wtedy, gdy dotyczy aspektu, którego plik faktycznie dotyka.
wzór: - `<system>` - <polaczenie> - dostęp: <dostep> - źródło: <zrodlo>
-->

## Wymagania środowiska
<!-- opcjonalne | scalanie: unikalne | linie: brak
Lista punktowana: wersje, biblioteki, programy, uprawnienia do katalogów i inne warunki uruchomienia widoczne w tym pliku. -->

## Terminy
<!-- opcjonalne | scalanie: unikalne | linie: terminy
Pojęcia z domeny lub z kodu, które przyszły czytelnik musi znać, każde wyjaśnione jednym zdaniem.
wzór: - `<termin>` - <opis>
-->

## Uwagi utrzymaniowe
<!-- opcjonalne | scalanie: dopisz | linie: brak
Lista punktowana: co trzeba wiedzieć, zmieniając ten plik (powiązania z innymi plikami, pułapki, rzeczy łatwe do zepsucia). -->

## Niepewne
<!-- opcjonalne | scalanie: dopisz | linie: brak
Lista punktowana: czego nie dało się ustalić z samego kodu i co warto sprawdzić. Nie zgaduj - wpisz tu. -->
