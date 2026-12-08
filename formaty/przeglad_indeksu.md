<!-- dev: ZAKRES EDYCJI
Kto pisze: model, klasa IndexWriter (decodagents/agents/index_writer.py); nagłówka nie ma, tytuł jest tylko nazwą szablonu.
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki (Template, decodagents/formats.py); IndexWriter wstawia je do `index.md` jako podsekcje `###` sekcji `Przegląd`; gotowy `index.md` czyta przyszły model.
Bez zmiany kodu wolno: zmieniać, dodawać, usuwać i przestawiać sekcje oraz ich instrukcje i wymagalność (kod nie czyta nazw sekcji tego szablonu); po zmianie nazw popraw opis sekcji `Przegląd` w szablonie `index.md`, który je wymienia; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy tego szablonu; zmiana poziomu nagłówków sekcji (`## `), bo kod wstawia je do `index.md` jako podsekcje `###`.
Sekcje o stałych nazwach: brak
-->

# Przegląd: <robot>

<!--
Szablon części `index.md` pisanej przez model: trzy sekcje przeglądu robota. Tytuł jest tylko nazwą szablonu, nagłówka z danymi ta część nie ma. Model dostaje tylko sekcje poniżej, razem z komentarzami, a podstawą jest plan, przebieg uruchomienia i przekroje. Kod (`IndexWriter`) wkłada te sekcje do `index.md` jako podsekcje `###` pod `## Przegląd`. Indeks leży w katalogu wyników na górze, więc odsyłacz do notatki pliku ma postać [src/plik.py](notatki/pliki/src/plik.py.md). Przy sprzeczności z notatką rację ma notatka.
-->

## Co robi robot
<!-- wymagane: Trzy do pięciu zdań: cel robota, dane wejściowe i wyjściowe, systemy, z którymi pracuje. Odsyłacze do notatek tam, gdzie wskazujesz konkretny plik. -->

## Przepływ od początku do końca
<!-- wymagane: Lista numerowana: główne etapy uruchomienia robota w kolejności, każdy w jednym zdaniu z odsyłaczem do notatki pliku. Oprzyj ją na opisie przebiegu uruchomienia. -->

## Najważniejsze ryzyka
<!-- wymagane: Lista punktowana: miejsca, w których robot najłatwiej się zepsuje albo wymaga uwagi przy zmianach (zależność od systemu, brak obsługi błędu, kruche ustawienie), każde z odsyłaczem do notatki. -->
