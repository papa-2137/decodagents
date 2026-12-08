<!-- dev: ZAKRES EDYCJI
Kto pisze: cały plik składa kod, klasa IndexWriter (decodagents/agents/index_writer.py); model pisze tylko trzy podsekcje sekcji `Przegląd` (szablon `przeglad_indeksu.md`); stały tekst sekcji `Jak czytać ten zestaw` i `Pliki wyników` pochodzi z tego szablonu.
Kto czyta: IndexWriter kopiuje stałe teksty przez Template.cut_section (decodagents/formats.py), a resztę składa z planu, notatek i skanu; gotowy plik czyta przyszły model jako pierwszy.
Bez zmiany kodu wolno: zmieniać stały tekst w sekcjach `Jak czytać ten zestaw` i `Pliki wyników` (kod kopiuje go bez zmian), komentarze i opis przed nagłówkiem; stały tekst musi zgadzać się z układem wyników (OutputDir, decodagents/output.py) i z listą szablonów w `formaty/`.
Wymaga zmiany kodu: zmiana nazwy, dodanie albo usunięcie którejkolwiek sekcji (kod składa każdą z nich sam); zmiana linii nagłówka (`Technologia:`, `Framework:`, `Wygenerowano:`) albo znaczników `<robot>`, `<technologia>`, `<framework>`, `<data>`.
Sekcje o stałych nazwach: Przegląd, Jak czytać ten zestaw, Kolejność czytania, Spis notatek, Pliki wyników, Drzewo plików, Pokrycie
-->

# Indeks: <robot>

<!--
Szablon `index.md`, od którego przyszły model zaczyna pracę. Cały plik składa kod (`IndexWriter`), a model pisze tylko trzy podsekcje przeglądu. Nagłówek (tytuł i trzy linie poniżej) pisze kod: za <robot> wstawia nazwę katalogu robota, za <technologia> technologię ze skanu, za <framework> nazwę frameworka z planu albo `brak`, za <data> dzień wygenerowania (RRRR-MM-DD). Sekcje „Jak czytać ten zestaw” i „Pliki wyników” mają stały tekst pod komentarzem: kod kopiuje go z tego szablonu w całości, bez dopasowywania do tego, które pliki powstały (opisy przebiegu są warunkowe: z frameworkiem albo bez). Pozostałe sekcje kod składa z planu, notatek i skanu, według opisów w ich komentarzach. Odsyłacze do notatek mają postać [src/plik.py](notatki/pliki/src/plik.py.md).
-->

Technologia: <technologia>
Framework: <framework>
Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) zapisuje nagłówek indeksu: tytuł ze znacznikiem `<robot>` i linie `Technologia:`, `Framework:`, `Wygenerowano:` ze znacznikami `<technologia>`, `<framework>`, `<data>`; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

## Przegląd
<!-- wymagane: Składa kod. Trzy podsekcje (###) napisane przez model według szablonu `przeglad_indeksu.md`: Co robi robot, Przepływ od początku do końca, Najważniejsze ryzyka. Kod wstawia je bez zmian. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i wstawia do niej trzy podsekcje `###` napisane przez model; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

## Jak czytać ten zestaw
<!-- wymagane: Stały tekst, który kod kopiuje bez zmian. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i kopiuje jej stały tekst z szablonu przez Template.cut_section; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

Ten katalog zawiera notatki o robocie RPA; kodu robota w nim nie ma. Czytaj po kolei: najpierw ten plik, potem opis przebiegu uruchomienia, potem notatki plików w kolejności czytania. Przy sprzeczności między plikami rację ma notatka pliku (`notatki/pliki/`); przebiegi, przekroje i ten indeks są streszczeniami. Pliki w `_robocze/` to diagnostyka programu - pomiń je przy odpowiadaniu na pytania.

## Kolejność czytania
<!-- wymagane: Składa kod z planu: lista numerowana notatek w kolejności czytania, każda jako odsyłacz do notatki pliku. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i składa ją z planu; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

## Spis notatek
<!-- wymagane: Składa kod: lista punktowana, w każdej pozycji odsyłacz do notatki pliku i pierwsze zdanie jej sekcji Cel. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i składa ją z notatek (odsyłacz i pierwsze zdanie sekcji `Cel`); zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

## Pliki wyników
<!-- wymagane: Stały tekst, który kod kopiuje bez zmian. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i kopiuje jej stały tekst z szablonu przez Template.cut_section; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

- `starting_prompt.md` - instrukcja odpowiadania na pytania o robota; przeczytaj ją, zanim zaczniesz odpowiadać.
- `notatki/pliki/<ścieżka pliku robota>.md` - notatka jednego pliku robota: cel, funkcje z numerami linii, czynności, dane, ustawienia, błędy, systemy; czytaj, gdy pytanie dotyczy konkretnego pliku.
- `notatki/przebieg_frameworku.md` i `notatki/przebieg_transakcji.md` (robot z frameworkiem) albo `notatki/przebieg.md` (robot bez frameworka) - przebieg jednego uruchomienia krok po kroku; czytaj, gdy pytanie dotyczy działania robota jako całości. W katalogu jest tylko jedna z tych dwóch wersji.
- `notatki/przekroje.md` - dane, błędy, ustawienia, systemy i terminy zebrane ze wszystkich notatek; czytaj, gdy pytanie dotyczy całego robota, a nie jednego pliku.
- `notatki/braki_wiedzy.md` - czego autorzy notatek nie znaleźli w bazie wiedzy; czytaj, gdy w notatkach brakuje odpowiedzi.
- `notatki/uwagi_recenzji.md` - uwagi recenzenta do notatek, które po poprawce zostały; czytaj, gdy masz wątpliwość co do notatki.
- `notatki/pytania_kontrolne.md` - pytania sprawdzające dla człowieka; pomiń przy odpowiadaniu na pytania.

## Drzewo plików
<!-- wymagane: Składa kod ze skanu: wszystkie pliki robota w bloku kodu, każdy z rolą przypisaną przez skaner. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i składa ją ze skanu (pliki robota z rolami); zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

## Pokrycie
<!-- opcjonalne: Składa kod: pliki robota bez notatki, notatki z problemami formy lub zgodności z kodem i pliki pominięte (np. sekrety), każdy z powodem. Gdy wszystko jest pokryte, kod wpisuje Brak. -->
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) tworzy sekcję po nazwie i składa ją ze skanu i notatek (pliki bez notatki, problemy, pominięte); zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->
