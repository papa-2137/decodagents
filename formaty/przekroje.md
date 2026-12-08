<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa CrossSectionWriter (decodagents/agents/cross_writer.py); sekcje od `## Dane i łańcuchy` - model (CrossSectionWriter, przy wielu grupach notatek także scalanie części).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki (Template, decodagents/formats.py); IndexWriter (decodagents/agents/index_writer.py) bierze gotowy plik jako wejście przeglądu; gotowy plik czyta przyszły model.
Bez zmiany kodu wolno: zmieniać, dodawać, usuwać i przestawiać sekcje oraz ich instrukcje i wymagalność (kod nie czyta nazw sekcji tego szablonu); po zmianie sekcji popraw opis `notatki/przekroje.md` w sekcji `Pliki wyników` szablonu `index.md`; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy tego szablonu albo nazwy pliku wyniku `notatki/przekroje.md`; zmiana linii nagłówka albo znaczników `<robot>`, `<data>`; zmiana zestawu sekcji notatek, z których powstają przekroje (to dotyczy szablonu notatki).
Sekcje o stałych nazwach: brak
-->

# Przekroje: <robot>

<!--
Szablon wątków przekrojowych: informacje z wielu notatek zebrane tematycznie, żeby odpowiedzieć na pytanie o cały robot bez czytania wszystkich plików. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Dane i łańcuchy` i dostaje tylko je, razem z komentarzami. Wszystkie sekcje są opcjonalne: model może pominąć albo zostawić pustą sekcję, o której nic nie ma w notatkach, a kod wpisuje w nią `Brak.`. Tę samą formę mają przekroje częściowe (dla dużych robotów) i końcowe scalenie. Plik leży w `notatki/`, więc odsyłacz do notatki pliku ma postać [src/plik.py](pliki/src/plik.py.md), a miejsce w kodzie zapisuj tak jak w notatce: `funkcja`:linia.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - CrossSectionWriter (decodagents/agents/cross_writer.py) zapisuje nagłówek przekrojów: tytuł ze znacznikiem `<robot>` i linię `Wygenerowano:` ze znacznikiem `<data>`; zmiana wymaga zmiany stałej w CrossSectionWriter; test_formats.py to wykryje -->

## Dane i łańcuchy
<!-- opcjonalne: Dane robota i drogi, jakimi płyną: skąd pochodzą, w którym pliku powstają, przez jakie pliki i kroki przechodzą i gdzie trafiają (łańcuch: źródło, kroki pośrednie, miejsce docelowe). Każdy element z odsyłaczem do notatki. Bez wartości sekretów. -->

## Błędy
<!-- opcjonalne: Błędy ze wszystkich notatek w jednym miejscu. Jeśli występują oba rodzaje, podziel je na podsekcje: biznesowe i techniczne. Każdy błąd: sytuacja, reakcja robota i odsyłacz do notatki z miejscem w kodzie. Dopisz miejsca, w których obsługi brakuje, choć można się jej spodziewać. -->

## Ustawienia
<!-- opcjonalne: Ustawienia zebrane ze wszystkich notatek: nazwa w odwrotnych apostrofach, skąd pochodzi, znaczenie, wartość domyślna i odsyłacz do notatki. Ustawienie używane w kilku plikach opisz raz i wskaż wszystkie pliki. Bez wartości sekretów. -->

## Systemy i dostępy
<!-- opcjonalne: Każdy system zewnętrzny opisany raz: jak robot się z nim łączy, czego wymaga (konto, uprawnienia, adres) i które pliki z nim rozmawiają. Dostęp z bazy wiedzy wpisz tylko z oznaczeniem źródła (wiedza: <plik>). Bez wartości sekretów. -->

## Terminy
<!-- opcjonalne: Pojęcia z kodu i z dziedziny procesu zebrane ze wszystkich notatek, każde wyjaśnione jednym zdaniem. To samo pojęcie z kilku notatek opisz raz. -->
