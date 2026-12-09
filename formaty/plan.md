<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (tytuł z `<robot>` i linia `Wygenerowano:`) - kod, klasa Planner (decodagents/agents/planner.py); sekcje od `## Podsumowanie` - model (Planner).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki i wymagalność (Template, decodagents/formats.py); PlanCheck (decodagents/agents/planner.py) czyta z odpowiedzi podsumowanie, framework i listę plików wiedzy, a Planner składa z tego plan; plan trafia do promptów FileNote i FlowWriter oraz do `index.md` (sekcja `O projekcie` to podsumowanie), a po przebiegu leży w `notatki/_robocze/plan.md` jako diagnostyka.
Bez zmiany kodu wolno: zmieniać instrukcje w komentarzach sekcji i ich wymagalność (`wymagane`, `opcjonalne`, `wymagane dla: <rola>`) oraz treść instrukcji dla modelu; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy którejkolwiek sekcji; zmiana składni linii `Framework` albo listy w `Wiedza`; zmiana linii nagłówka albo znaczników `<robot>`, `<data>`; dodanie sekcji, którą ma czytać kod.
Sekcje o stałych nazwach: Podsumowanie, Framework, Wiedza
-->

# Plan: <robot>

<!--
Szablon planu robota, czyli pliku roboczego `_robocze/plan.md`. Plan jest jeden na robota (nie na plik): kolejność czytania plików liczy skaner, a wskazówki dla plików autorzy notatek biorą z kodu i podsumowania. Nagłówek (tytuł i linia `Wygenerowano:`) pisze kod: za <robot> wstawia nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Podsumowanie` i dostaje tylko je, razem z komentarzami. Plan czyta kod (`Planner`): linię `Framework` i listę z sekcji `Wiedza`, więc trzymaj się dokładnie opisanej składni.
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

## Wiedza
<!-- wymagane
Pliki z bazy wiedzy, które przydadzą się autorom notatek przy opisie plików tego robota (systemy, z którymi robot rozmawia, technologia). Jedna ścieżka ze spisu w linii, z punktorem i w odwrotnych apostrofach:
- `systemy/omni.md`
Plik frameworka z sekcji Framework wpisuje program, więc go tu nie powtarzaj. Wybieraj według opisów w spisie; nie wpisuj ścieżek, których w spisie nie ma. Gdy żaden plik nie pasuje, wpisz dokładnie jedno słowo: brak
-->
<!-- dev: STAŁA NAZWA - PlanCheck (decodagents/agents/planner.py) czyta sekcję po nazwie i listę ścieżek, po jednej w linii; zmiana wymaga zmiany stałej w PlanCheck; test_formats.py to wykryje -->
