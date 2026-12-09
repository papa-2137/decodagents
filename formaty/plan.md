<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa Planner (decodagents/agents/planner.py); sekcje od `## Podsumowanie` - model (Planner).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki i wymagalność (Template, decodagents/formats.py); PlanCheck (decodagents/agents/planner.py) czyta z odpowiedzi podsumowanie, framework, kolejność plików oraz wskazówkę i wiedzę każdego pliku, a Planner składa z tego plan; plan trafia do promptów FileNote, FlowWriter i IndexWriter, a po przebiegu leży w `notatki/_robocze/plan.md` jako diagnostyka.
Bez zmiany kodu wolno: zmieniać instrukcje w komentarzach sekcji i ich wymagalność (`wymagane`, `opcjonalne`, `wymagane dla: <rola>`) oraz treść instrukcji dla modelu; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy którejkolwiek sekcji; zmiana składni linii `Framework`, listy w `Kolejność czytania`, podsekcji `### <ścieżka>` albo linii `Wskazówka:` i `Wiedza:` w `Pliki`; zmiana linii nagłówka albo znaczników `<robot>`, `<data>`; dodanie sekcji, którą ma czytać kod.
Sekcje o stałych nazwach: Podsumowanie, Framework, Kolejność czytania, Pliki
-->

# Plan: <robot>

<!--
Szablon planu robota, czyli pliku roboczego `_robocze/plan.md`. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Podsumowanie` i dostaje tylko je, razem z komentarzami. Plan czyta kod (`Planner`): linię `Framework`, kolejność plików oraz linie `Wskazówka:` i `Wiedza:` każdego pliku, więc trzymaj się dokładnie opisanej składni.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - Planner (decodagents/agents/planner.py) zapisuje nagłówek planu: tytuł ze znacznikiem `<robot>` i linię `Wygenerowano:` ze znacznikiem `<data>`; zmiana wymaga zmiany stałej w Planner; test_formats.py to wykryje -->

## Podsumowanie
<!-- wymagane: Trzy do sześciu zdań: co robi robot, z jakimi danymi i systemami pracuje, jak jest zbudowany (framework, punkty wejścia). Tylko to, co wynika z mapy projektu i bazy wiedzy. -->
<!-- dev: STAŁA NAZWA - PlanCheck (decodagents/agents/planner.py) czyta sekcję po nazwie jako podsumowanie robota dla analityka notatek i dla indeksu; zmiana wymaga zmiany stałej w PlanCheck; test_formats.py to wykryje -->

## Framework
<!-- wymagane
Dokładnie jedna linia. Gdy robot używa frameworka, dla którego spis plików wiedzy ma plik:
<nazwa frameworka> - wiedza: frameworki/<plik>.md
Ścieżka pliku wiedzy dokładnie taka jak w spisie. Gdy robot nie używa frameworka albo w spisie nie ma pliku o jego frameworku, wpisz dokładnie jedno słowo: brak
-->
<!-- dev: STAŁA NAZWA - PlanCheck (decodagents/agents/planner.py) czyta sekcję po nazwie i jej jedną linię `<nazwa> - wiedza: frameworki/<plik>.md` albo słowo `brak`; zmiana wymaga zmiany stałej w PlanCheck; test_formats.py to wykryje -->

## Kolejność czytania
<!-- wymagane
Lista numerowana plików robota z mapy projektu, w kolejności, w jakiej najlepiej je czytać: od punktów wejścia wzdłuż odwołań. Tylko pliki, które mają dostać notatkę (kod, konfiguracja i pliki uruchamiające); bez dokumentacji, zależności i sekretów. Ścieżka dokładnie taka jak w mapie, w odwrotnych apostrofach, jedna na linię:
1. `src/main.py`
-->
<!-- dev: STAŁA NAZWA - PlanCheck (decodagents/agents/planner.py) czyta sekcję po nazwie i listę numerowaną ścieżek w odwrotnych apostrofach; zmiana wymaga zmiany stałej w PlanCheck; test_formats.py to wykryje -->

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
<!-- dev: STAŁA NAZWA - PlanCheck (decodagents/agents/planner.py) czyta sekcję po nazwie, podsekcje `### <ścieżka>` oraz w każdej linie `Wskazówka:` i `Wiedza:`; zmiana wymaga zmiany stałej w PlanCheck; test_formats.py to wykryje -->
