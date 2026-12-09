<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa FlowWriter (decodagents/agents/flow_writer.py); sekcje od `## Czym jest transakcja` - model (FlowWriter).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki (Template, decodagents/formats.py); gotowy plik czyta przyszły model po `index.md`.
Bez zmiany kodu wolno: zmieniać, dodawać, usuwać i przestawiać sekcje oraz ich instrukcje i wymagalność (kod nie czyta nazw sekcji tego szablonu); zmieniać listę źródeł w linii `źródła z notatek:` (nazwy sekcji notatek plików, z których model pisze przebieg; muszą być sekcjami `formaty/notatka.md`); zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy tego szablonu albo nazwy pliku wyniku `notatki/przebieg_transakcji.md`; zmiana zasady wyboru przebiegu (framework z planu: dwa przebiegi, `brak`: jeden plik `przebieg.md`); zmiana linii nagłówka albo znaczników `<robot>`, `<data>`.
Sekcje o stałych nazwach: brak
-->

# Przebieg transakcji: <robot>

<!--
Szablon opisu drogi jednej transakcji w robocie napisanym we frameworku: czym jest transakcja, kroki, decyzje, błędy i stany końcowe. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Czym jest transakcja` i dostaje tylko je, razem z komentarzami. Pisze z notatek plików robota i z pliku wiedzy frameworka z planu. Linia `źródła z notatek:` pod nagłówkiem wskazuje sekcje notatek plików (po przecinku), z których kod wycina wycinki dla modelu; model dostaje te wycinki w kolejności czytania. Plik leży w `notatki/`, więc odsyłacz do notatki pliku ma postać [src/plik.py](pliki/src/plik.py.md), a miejsce w kodzie zapisuj tak jak w notatce: `funkcja`:linia.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - FlowWriter (decodagents/agents/flow_writer.py) zapisuje nagłówek przebiegu: tytuł ze znacznikiem `<robot>` i linię `Wygenerowano:` ze znacznikiem `<data>`; zmiana wymaga zmiany stałej w FlowWriter; test_formats.py to wykryje -->

źródła z notatek: Cel, Czynności, Błędy i wyjątki, Systemy i dostępy

## Czym jest transakcja
<!-- wymagane: Skąd pochodzi transakcja (np. element listy z etapu pobrania danych), jakie ma pola i co oznacza w procesie, który robot obsługuje. Tylko to, co wynika z notatek i pliku wiedzy frameworka. -->

## Kroki
<!-- wymagane
Lista numerowana kroków jednej transakcji w kolejności wykonania. Każdy krok ma pogrubiony tytuł, odsyłacz do notatki pliku z miejscem w kodzie w nawiasie i jedno do trzech zdań: co krok robi i z jakim systemem rozmawia.
Przykład:
1. **Otwórz kartę** ([src/card.py](pliki/src/card.py.md), `Card.open`:30) Otwiera kartę elementu w systemie i odczytuje jej status.
-->

## Decyzje i rozgałęzienia
<!-- opcjonalne: Lista punktowana: miejsca, w których transakcja idzie różnymi drogami. Dla każdego: warunek, skutek każdej drogi i odsyłacz do notatki z miejscem w kodzie. -->

## Błędy biznesowe i techniczne
<!-- wymagane: Kiedy transakcja kończy się błędem biznesowym, a kiedy technicznym, i co framework oraz robot robią w każdym przypadku (ponowienie, pominięcie, zatrzymanie). Z odsyłaczami do notatek i miejscami w kodzie. Czego nie wiesz z notatek ani z pliku wiedzy, tego nie zgaduj - napisz to wprost. -->

## Stany końcowe
<!-- wymagane: Lista punktowana: w jakich stanach może zakończyć się transakcja i co robot wtedy zapisuje, zgłasza albo zostawia w systemie. Z odsyłaczami do notatek. -->
