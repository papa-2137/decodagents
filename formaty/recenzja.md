<!-- dev: ZAKRES EDYCJI
Kto pisze: model (recenzent w klasie FileNote, decodagents/agents/file_note.py); nagłówka nie ma, tytuł jest tylko nazwą szablonu.
Kto czyta: model dostaje samą sekcję `Uwagi` z komentarzem; kod (FileNote) rozpoznaje brak uwag i przekazuje uwagi do poprawy notatki; NoteReports (decodagents/reports.py) zbiera uwagi, które zostały, do `notatki/uwagi_recenzji.md`; sama recenzja nie trafia do wyników.
Bez zmiany kodu wolno: zmieniać kryteria uwag, przykład i instrukcję w komentarzu sekcji; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy sekcji `Uwagi`; zmiana zapisu braku uwag (`Brak uwag.` albo samo `Brak.`).
Sekcje o stałych nazwach: Uwagi
-->

# Recenzja: <plik>

<!--
Szablon uwag recenzenta do notatki jednego pliku robota. Tytuł jest tylko nazwą szablonu: recenzent pisze samą sekcję `## Uwagi` i dostaje tylko ją. Recenzja nie trafia do wyników. Kod (`FileNote`) odczytuje uwagi i przekazuje je do poprawy notatki, a `NoteReports` zbiera te, które zostały, do `notatki/uwagi_recenzji.md`. Sekcja złożona z samego `Brak uwag.` (albo `Brak.`) znaczy, że uwag nie ma.
-->

## Uwagi
<!-- wymagane
Tylko braki i błędy merytoryczne notatki względem kodu: pominięta czynność, wyjątek, ustawienie, zasób albo system, zły numer linii, opis niezgodny z kodem. Bez uwag o stylu i o rzeczach, których nie widać ani w kodzie, ani w bazie wiedzy. Każda uwaga to osobna linia z nazwą sekcji notatki w nawiasie kwadratowym:
- [<sekcja notatki>] <co jest źle albo czego brakuje>
Przykład:
- [Błędy i wyjątki] Pominięty wyjątek `OSError` przy zapisie pliku w `Report.save` (linie 40-48).
Gdy notatka jest kompletna i zgodna z kodem, wpisz dokładnie jedną linię: Brak uwag.
-->
<!-- dev: STAŁA NAZWA - FileNote (decodagents/agents/file_note.py) czyta sekcję po nazwie i rozpoznaje w niej brak uwag po treści `Brak uwag.` albo `Brak.`; zmiana wymaga zmiany stałej w FileNote; test_formats.py to wykryje -->
