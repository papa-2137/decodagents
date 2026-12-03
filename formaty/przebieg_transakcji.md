# Przebieg transakcji: <robot>

<!-- Sekcje kodu (pliki i błędy w zasięgu transakcji) składa kod; resztę pisze model.
kiedy czytać: Droga jednej transakcji: czym jest, kroki, decyzje, systemy, błędy i stany końcowe. -->

Framework: <framework>
Wygenerowano: <data>

## Czym jest transakcja
<!-- wymagane | linie: definicja
Skąd pochodzi transakcja (np. element listy z etapu pobrania danych), jakie ma pola i co oznacza w procesie biznesowym. Tylko to, co wynika z notatek i pliku wiedzy frameworka. -->

## Pliki w zasięgu transakcji
<!-- wymagane | linie: pliki_transakcji | pisze: kod
Pliki, których kod działa w transakcji (zasięg transakcja albo oba).
wzór: - [<plik>](<notatka>) - zasięg: <zasieg>
wartości zasieg: transakcja, oba
-->

## Kroki
<!-- wymagane | linie: kroki
Kroki jednej transakcji w kolejności wykonania, każdy z miejscem w kodzie; pod krokiem (wcięcie trzy spacje) jedno do trzech zdań opisu.
wzór: <nr:liczba>. **<tytul>** ([<plik>:<linia:liczba>](<notatka>))
-->

## Decyzje
<!-- opcjonalne | linie: decyzje
Lista punktowana: miejsca, w których transakcja idzie różnymi drogami (warunek i skutek), z odsyłaczami do notatek. -->

## Błąd biznesowy a techniczny
<!-- wymagane | linie: rodzaje_bledow
Kiedy transakcja kończy się błędem biznesowym, a kiedy technicznym, i co framework robi w każdym przypadku (ponowienie, pominięcie, zatrzymanie). -->

## Błędy w zasięgu transakcji
<!-- opcjonalne | linie: bledy_transakcji | pisze: kod
Błędy z plików w zasięgu transakcji.
wzór: - <rodzaj> - [<plik>:<linia:liczba>](<notatka>) - <sytuacja> - <reakcja>
-->

## Stany końcowe
<!-- wymagane | linie: stany
Lista punktowana: w jakich stanach może zakończyć się transakcja i co robot wtedy zapisuje lub zgłasza. -->

## Diagram
<!-- opcjonalne | linie: diagram
Diagram Mermaid kroków transakcji w bloku mermaid (decyzja o diagramie: krok 47, O3). -->
