# Przebieg: <robot>

<!--
Szablon opisu jednego uruchomienia robota bez frameworka, od startu do końca. Powstaje zamiast dwóch plików: `przebieg_frameworku.md` i `przebieg_transakcji.md`. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Uruchomienie` i dostaje tylko je, razem z komentarzami. Pisze z notatek plików robota. Plik leży w `notatki/`, więc odsyłacz do notatki pliku ma postać [src/plik.py](pliki/src/plik.py.md), a miejsce w kodzie zapisuj tak jak w notatce: `funkcja`:linia.
-->

Wygenerowano: <data>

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
