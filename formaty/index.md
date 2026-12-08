# Indeks: <robot>

<!--
Szablon `index.md`, od którego przyszły model zaczyna pracę. Cały plik składa kod (`IndexWriter`), a model pisze tylko trzy podsekcje przeglądu. Nagłówek (tytuł i trzy linie poniżej) pisze kod: za <robot> wstawia nazwę katalogu robota, za <technologia> technologię ze skanu, za <framework> nazwę frameworka z planu albo `brak`, za <data> dzień wygenerowania (RRRR-MM-DD). Sekcje „Jak czytać ten zestaw” i „Pliki wyników” mają stały tekst pod komentarzem: kod kopiuje go z tego szablonu w całości, bez dopasowywania do tego, które pliki powstały (opisy przebiegu są warunkowe: z frameworkiem albo bez). Pozostałe sekcje kod składa z planu, notatek i skanu, według opisów w ich komentarzach. Odsyłacze do notatek mają postać [src/plik.py](notatki/pliki/src/plik.py.md).
-->

Technologia: <technologia>
Framework: <framework>
Wygenerowano: <data>

## Przegląd
<!-- wymagane: Składa kod. Trzy podsekcje (###) napisane przez model według szablonu `przeglad_indeksu.md`: Co robi robot, Przepływ od początku do końca, Najważniejsze ryzyka. Kod wstawia je bez zmian. -->

## Jak czytać ten zestaw
<!-- wymagane: Stały tekst, który kod kopiuje bez zmian. -->

Ten katalog zawiera notatki o robocie RPA; kodu robota w nim nie ma. Czytaj po kolei: najpierw ten plik, potem opis przebiegu uruchomienia, potem notatki plików w kolejności czytania. Przy sprzeczności między plikami rację ma notatka pliku (`notatki/pliki/`); przebiegi, przekroje i ten indeks są streszczeniami. Pliki w `_robocze/` to diagnostyka programu - pomiń je przy odpowiadaniu na pytania.

## Kolejność czytania
<!-- wymagane: Składa kod z planu: lista numerowana notatek w kolejności czytania, każda jako odsyłacz do notatki pliku. -->

## Spis notatek
<!-- wymagane: Składa kod: lista punktowana, w każdej pozycji odsyłacz do notatki pliku i pierwsze zdanie jej sekcji Cel. -->

## Pliki wyników
<!-- wymagane: Stały tekst, który kod kopiuje bez zmian. -->

- `starting_prompt.md` - instrukcja odpowiadania na pytania o robota; przeczytaj ją, zanim zaczniesz odpowiadać.
- `notatki/pliki/<ścieżka pliku robota>.md` - notatka jednego pliku robota: cel, funkcje z numerami linii, czynności, dane, ustawienia, błędy, systemy; czytaj, gdy pytanie dotyczy konkretnego pliku.
- `notatki/przebieg_frameworku.md` i `notatki/przebieg_transakcji.md` (robot z frameworkiem) albo `notatki/przebieg.md` (robot bez frameworka) - przebieg jednego uruchomienia krok po kroku; czytaj, gdy pytanie dotyczy działania robota jako całości. W katalogu jest tylko jedna z tych dwóch wersji.
- `notatki/przekroje.md` - dane, błędy, ustawienia, systemy i terminy zebrane ze wszystkich notatek; czytaj, gdy pytanie dotyczy całego robota, a nie jednego pliku.
- `notatki/braki_wiedzy.md` - czego autorzy notatek nie znaleźli w bazie wiedzy; czytaj, gdy w notatkach brakuje odpowiedzi.
- `notatki/uwagi_recenzji.md` - uwagi recenzenta do notatek, które po poprawce zostały; czytaj, gdy masz wątpliwość co do notatki.
- `notatki/pytania_kontrolne.md` - pytania sprawdzające dla człowieka; pomiń przy odpowiadaniu na pytania.

## Drzewo plików
<!-- wymagane: Składa kod ze skanu: wszystkie pliki robota w bloku kodu, każdy z rolą przypisaną przez skaner. -->

## Pokrycie
<!-- opcjonalne: Składa kod: pliki robota bez notatki, notatki z problemami formy lub zgodności z kodem i pliki pominięte (np. sekrety), każdy z powodem. Gdy wszystko jest pokryte, kod wpisuje Brak. -->
