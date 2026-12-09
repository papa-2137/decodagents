<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa FlowWriter (decodagents/agents/flow_writer.py); sekcje od `## Framework` - model (FlowWriter).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki (Template, decodagents/formats.py); gotowy plik czyta przyszły model po `index.md`.
Bez zmiany kodu wolno: zmieniać, dodawać, usuwać i przestawiać sekcje oraz ich instrukcje i wymagalność (kod nie czyta nazw sekcji tego szablonu); zmieniać listę źródeł w linii `źródła z notatek:` (nazwy sekcji notatek plików, z których model pisze przebieg; muszą być sekcjami `formaty/notatka.md`); zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy tego szablonu albo nazwy pliku wyniku `notatki/przebieg_frameworku.md`; zmiana zasady wyboru przebiegu (framework z planu: dwa przebiegi, `brak`: jeden plik `przebieg.md`); zmiana linii nagłówka albo znaczników `<robot>`, `<data>`.
Sekcje o stałych nazwach: brak
-->

# Przebieg frameworka: <robot>

<!--
Szablon opisu jednego uruchomienia robota napisanego we frameworku: etapy cyklu życia frameworka i kod robota podpięty w każdym z nich. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Framework` i dostaje tylko je, razem z komentarzami. Pisze z notatek plików robota i z pliku wiedzy frameworka z planu. Linia `źródła z notatek:` pod nagłówkiem wskazuje sekcje notatek plików (po przecinku), z których kod wycina wycinki dla modelu; model dostaje te wycinki w kolejności czytania. Plik leży w `notatki/`, więc odsyłacz do notatki pliku ma postać [src/plik.py](pliki/src/plik.py.md), a miejsce w kodzie zapisuj tak jak w notatce: `funkcja`:linia.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - FlowWriter (decodagents/agents/flow_writer.py) zapisuje nagłówek przebiegu: tytuł ze znacznikiem `<robot>` i linię `Wygenerowano:` ze znacznikiem `<data>`; zmiana wymaga zmiany stałej w FlowWriter; test_formats.py to wykryje -->

źródła z notatek: Cel, Czynności, Błędy i wyjątki, Systemy i dostępy

## Framework
<!-- wymagane: Nazwa frameworka, plik wiedzy, z którego korzystasz (`frameworki/<plik>.md`), i dwa do czterech zdań o tym, jak framework uruchamia robota i woła jego kod. Tylko to, co wynika z pliku wiedzy i z notatek. -->

## Etapy
<!-- wymagane
Lista numerowana etapów cyklu życia frameworka w kolejności wykonania, według pliku wiedzy. Każdy etap ma: pogrubioną nazwę, punkt rozszerzenia frameworka (w odwrotnych apostrofach), odsyłacz do notatki pliku robota z kodem tego etapu razem z miejscem w kodzie, systemy, z którymi robot rozmawia w tym etapie (z notatek), oraz dwa do czterech zdań: co robot robi w tym etapie. Etap bez kodu robota opisz jednym zdaniem z pliku wiedzy i zaznacz, że robot niczego w nim nie dodaje.
Przykład:
1. **Przygotowanie** - punkt: `setup` - [src/setup.py](pliki/src/setup.py.md), `Setup.run`:20. Systemy: brak. Robot sprawdza dostęp do katalogu roboczego i ładuje ustawienia.
-->

## Ponowienia i błędy
<!-- wymagane: Jak framework i robot reagują na błędy: ponowienia (ile razy i po jakim błędzie), różnica między błędem biznesowym a technicznym, co kończy uruchomienie. Z odsyłaczami do notatek i miejscami w kodzie. Czego nie wiesz z notatek ani z pliku wiedzy, tego nie zgaduj - napisz to wprost. -->
