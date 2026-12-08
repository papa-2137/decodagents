# Plan: <robot>

<!--
Szablon planu robota, czyli pliku roboczego `_robocze/plan.md`. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Podsumowanie` i dostaje tylko je, razem z komentarzami. Plan czyta kod (`Planner`): linię `Framework`, kolejność plików oraz linie `Wskazówka:` i `Wiedza:` każdego pliku, więc trzymaj się dokładnie opisanej składni.
-->

Wygenerowano: <data>

## Podsumowanie
<!-- wymagane: Trzy do sześciu zdań: co robi robot, z jakimi danymi i systemami pracuje, jak jest zbudowany (framework, punkty wejścia). Tylko to, co wynika z mapy projektu i bazy wiedzy. -->

## Framework
<!-- wymagane
Dokładnie jedna linia. Gdy robot używa frameworka, dla którego spis plików wiedzy ma plik:
<nazwa frameworka> - wiedza: frameworki/<plik>.md
Ścieżka pliku wiedzy dokładnie taka jak w spisie. Gdy robot nie używa frameworka albo w spisie nie ma pliku o jego frameworku, wpisz dokładnie jedno słowo: brak
-->

## Kolejność czytania
<!-- wymagane
Lista numerowana plików robota z mapy projektu, w kolejności, w jakiej najlepiej je czytać: od punktów wejścia wzdłuż odwołań. Tylko pliki, które mają dostać notatkę (kod, konfiguracja i pliki uruchamiające); bez dokumentacji, zależności i sekretów. Ścieżka dokładnie taka jak w mapie, w odwrotnych apostrofach, jedna na linię:
1. `src/main.py`
-->

## Pliki
<!-- wymagane
Dla każdego pliku z sekcji Kolejność czytania osobna podsekcja z nagłówkiem trzeciego poziomu (ścieżka dokładnie taka jak w mapie), a pod nim dokładnie dwie linie:
Wskazówka: jedno do trzech zdań dla autora notatki: na co zwrócić uwagę w tym pliku i z czym on współpracuje.
Wiedza: pliki z bazy wiedzy przydatne przy tym pliku, ścieżki ze spisu rozdzielone przecinkami, albo samo słowo: brak
Pliki wiedzy wybieraj według opisów w spisie; nie wpisuj ścieżek, których w spisie nie ma.
Przykład:
### src/omni_page.py
Wskazówka: Strona systemu OMNI używana przez wszystkie kroki logowania; zwróć uwagę na obsługę błędu logowania.
Wiedza: systemy/omni.md, frameworki/roboforge.md
-->
