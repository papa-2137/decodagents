<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa FlowWriter (decodagents/agents/flow_writer.py); sekcje od `## Uruchomienie` - model (FlowWriter).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki (Template, decodagents/formats.py); gotowy plik czyta przyszły model po `index.md`.
Bez zmiany kodu wolno: zmieniać, dodawać, usuwać i przestawiać sekcje oraz ich instrukcje i wymagalność (kod nie czyta nazw sekcji tego szablonu); zmieniać listę źródeł w linii `źródła z notatek:` (nazwy sekcji notatek plików, z których model pisze przebieg; muszą być sekcjami `formaty/notatka.md`); zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy tego szablonu albo nazwy pliku wyniku `notatki/przebieg.md`; zmiana zasady wyboru przebiegu (robot bez frameworka dostaje ten plik zamiast dwóch przebiegów frameworka); zmiana linii nagłówka albo znaczników `<robot>`, `<data>`.
Sekcje o stałych nazwach: brak
-->

# Przebieg: <robot>

<!--
Szablon opisu jednego uruchomienia robota bez frameworka, od startu do końca. Powstaje zamiast dwóch plików: `przebieg_frameworku.md` i `przebieg_transakcji.md`. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Uruchomienie` i dostaje tylko je, razem z komentarzami. Pisze z notatek plików robota. Linia `źródła z notatek:` pod nagłówkiem wskazuje sekcje notatek plików (po przecinku), z których kod wycina wycinki dla modelu; model dostaje te wycinki w kolejności czytania. Plik leży w `notatki/`, więc odsyłacz do notatki pliku ma postać [src/plik.py](pliki/src/plik.py.md), a miejsce w kodzie zapisuj tak jak w notatce: `funkcja`:linia.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - FlowWriter (decodagents/agents/flow_writer.py) zapisuje nagłówek przebiegu: tytuł ze znacznikiem `<robot>` i linię `Wygenerowano:` ze znacznikiem `<data>`; zmiana wymaga zmiany stałej w FlowWriter; test_formats.py to wykryje -->

źródła z notatek: Cel, Czynności, Błędy i wyjątki, Systemy i dostępy

## Uruchomienie
<!-- wymagane: Skąd startuje robot: punkty wejścia i pliki uruchamiające w kolejności uruchamiania, każdy z odsyłaczem do notatki i jednym zdaniem o tym, co przekazuje dalej. -->

## Kroki
<!-- wymagane
Lista numerowana kroków jednego uruchomienia w kolejności wykonania. Każdy krok ma pogrubiony tytuł, odsyłacz do notatki pliku z miejscem w kodzie w nawiasie i jedno do trzech zdań: co krok robi i z jakim systemem rozmawia. Opisuj uruchomienie jako całość, bez pojęcia transakcji (to pojęcie frameworka).
Przykład:
1. **Wczytaj ustawienia** ([src/settings.py](pliki/src/settings.py.md), `load_settings`:12) Czyta plik konfiguracyjny i zmienne środowiskowe.
-->

## Pętle i rozgałęzienia
<!-- opcjonalne: Lista punktowana: pętle (po czym iteruje robot) i miejsca, w których uruchomienie idzie różnymi drogami. Dla każdego: warunek, skutek i odsyłacz do notatki z miejscem w kodzie. -->

## Drogi zakończenia
<!-- wymagane: Lista punktowana: jak może zakończyć się uruchomienie (sukces, błąd, przerwanie), jaki kod wyjścia albo komunikat robot wtedy zwraca i co po sobie zostawia. Z odsyłaczami do notatek i miejscami w kodzie. -->
