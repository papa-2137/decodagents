# decodagents v2 - decyzje, faza H (archiwum)

> Wiersze tabeli decyzji z kroków 35-37 (z 36a); wpisy kroków: `dev_log/raport_wykonania_fazy_H.md`.

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| 35 | Lista wdrożenia w osobnym `dev_log/wdrozenie_v2.md` (zabierana na miasto), a w raporcie tylko wpis kroku | lista w treści raportu (plan) | tryb mieszany |
| 35 | Zakomentowane linie „na miasto” w `config.yaml` jak w v1 (model `azure/genai4all/gpt-5-no-filter`, `BAZOOKA_KEY`, `BAZOOKA_URL`) | ręczne przepisywanie wartości na miejscu | tryb mieszany |
| 36 | Dokumentacja jako jeden statyczny plik HTML w systemie wizualnym v1, bez podpowiedzi po najechaniu i animowanego grafu z v1 (graf liniowy, prosty SVG) | pełna kopia interaktywnych elementów v1 (więcej kodu w dokumencie, graf v2 tego nie wymaga) | tryb mieszany |
| 36a | Pełny układ dokumentacji v1: graf rysowany skryptem z czerwoną kropką i wachlarzami gałęzi `Send`, podpowiedzi na węzłach i w strukturze, kliknięcie węzła przewija do kroku; styl skopiowany z v1 | statyczny SVG bez interakcji (krok 36) | użytkownik |
| 36a | Bez wzmianek o „mieście” i bez wskazania repozytorium w dokumentacji, `README.md`, `config.yaml` i liście wdrożenia; zamiast tego ogólna instrukcja uruchomienia na nowym komputerze albo z innym serwerem modeli; zakomentowane wartości drugiego serwera w configu zostają | usunięcie zakomentowanych linii z configu | użytkownik |
| 37 | Projekt zamknięty po potwierdzeniu wdrożenia przez użytkownika bez szczegółowych liczb z komputera docelowego (liczby porównawcze z przebiegu kontrolnego, krok 34) | czekanie na pełne porównanie 8 punktów | użytkownik |
