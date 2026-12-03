# Notatka: <ścieżka pliku w projekcie>

<!-- Nagłówek poniżej pisze kod, nie model. Model pisze tylko sekcje od "## Cel". Wszystkie sekcje są zawsze obecne, w tej kolejności. Pusta sekcja opcjonalna zawiera dokładnie: Brak. -->

Plik: `<ścieżka pliku w projekcie>`
Rola: <source | config | launch>
Zakres: <przebieg | transakcja | błąd | brak>
Punkty frameworka: <lista punktów frameworka albo brak>
Wygenerowano: <RRRR-MM-DD>

## Cel
<!-- wymagane | scalanie: cel | linie: brak
Jedno do trzech zdań: po co ten plik istnieje i co robi robot dzięki niemu. Pisz o roli pliku, nie o jego budowie. -->

## Rola w przepływie
<!-- wymagane | scalanie: dopisz | linie: brak
Kiedy i przez co ten plik jest uruchamiany lub używany (kto go wywołuje, co dzieje się przed nim i po nim). Dla pliku frameworka lub robota z frameworkiem wskaż punkt, w który się wpina. -->

## Funkcje
<!-- wymagane (source), opcjonalne (config, launch) | scalanie: dopisz | linie: funkcje
Każda funkcja, metoda i klasa w osobnej linii, w kolejności z pliku:
- `Klasa.metoda` (12-48) - jednozdaniowy opis
Numery linii dotyczą całego pliku (nawet gdy analizujesz tylko jego fragment). Opis nie zawiera ciągu spacja-myślnik-spacja. -->

## Czynności
<!-- wymagane | scalanie: dopisz-numeruj | linie: czynnosci
Kroki, które plik wykonuje, w kolejności wykonania. Każdy krok:
1. **Krótki tytuł** (`funkcja`:15)
   Jedno do trzech zdań opisu.
   - Czyta: `zasób` (rodzaj), `zasób` (rodzaj)
   - Zapisuje: `zasób` (rodzaj)
   - System: nazwa systemu
   - Pewność: z kodu
Zasady:
- numer linii po dwukropku to linia kroku w pliku,
- Czyta i Zapisuje: lista zasobów oddzielona przecinkami, każdy w odwrotnych apostrofach z rodzajem w nawiasie (plik, zmienna środowiskowa, kolejka, baza, strona WWW, schowek itp.), albo słowo brak,
- System: nazwa systemu zewnętrznego albo brak,
- Pewność: dokładnie jedno z: z kodu, z bazy wiedzy, domysł,
- nigdy nie wpisuj wartości sekretów (haseł, kluczy, zawartości certyfikatów), tylko ich nazwy i rodzaj. -->

## Ustawienia
<!-- opcjonalne | scalanie: dopisz | linie: ustawienia
Każde ustawienie, od którego zależy działanie pliku:
- `NAZWA` (rodzaj, linia 8) - co oznacza i jaką ma wartość domyślną
Rodzaj to dokładnie jedno z: stała w kodzie, zmienna środowiskowa, plik konfiguracyjny, argument. Bez wartości sekretów. -->

## Błędy i wyjątki
<!-- opcjonalne | scalanie: dopisz | linie: bledy
Każde miejsce, w którym plik obsługuje awarię lub ją zgłasza:
- `funkcja`:40 - sytuacja - reakcja - rodzaj: techniczny
Cztery części oddzielone ciągiem spacja-myślnik-spacja; w opisach nie używaj takiego ciągu (użyj przecinka lub dwukropka). Rodzaj to dokładnie jedno z: techniczny, biznesowy, nieokreślony. -->

## Systemy i dostępy
<!-- opcjonalne | scalanie: unikalne | linie: systemy
Każdy system zewnętrzny, z którym plik rozmawia:
- `OMNI` - jak robot się łączy - dostęp: czego wymaga - źródło: kod
Źródło to: kod albo baza wiedzy, <nazwa pliku wiedzy>. Dostęp pochodzący z bazy wiedzy wpisz tylko wtedy, gdy ta wiedza dotyczy aspektu, którego plik faktycznie dotyka. -->

## Wymagania środowiska
<!-- opcjonalne | scalanie: unikalne | linie: brak
Lista punktowana: wersje, biblioteki, programy, uprawnienia do katalogów i inne warunki uruchomienia widoczne w tym pliku. -->

## Terminy
<!-- opcjonalne | scalanie: unikalne | linie: terminy
Pojęcia z domeny lub z kodu, które przyszły czytelnik musi znać:
- `termin` - wyjaśnienie w jednym zdaniu -->

## Uwagi utrzymaniowe
<!-- opcjonalne | scalanie: dopisz | linie: brak
Lista punktowana: co trzeba wiedzieć, zmieniając ten plik (powiązania z innymi plikami, pułapki, rzeczy łatwe do zepsucia). -->

## Niepewne
<!-- opcjonalne | scalanie: dopisz | linie: brak
Lista punktowana: czego nie dało się ustalić z samego kodu i co warto sprawdzić. Nie zgaduj - wpisz tu. -->
