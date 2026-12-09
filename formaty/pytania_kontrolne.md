<!-- dev: ZAKRES EDYCJI
Kto pisze: część dla jednego pliku (sekcja `## Pytania`) - model, klasa Examiner (decodagents/agents/examiner.py); plik końcowy `notatki/pytania_kontrolne.md` składa kod, klasa IndexWriter (decodagents/agents/index_writer.py), z tekstu przed sekcją, z podstawionymi `<robot>` i `<data>`, oraz z nagłówków `## <ścieżka>` w kolejności czytania.
Kto czyta: model dostaje samą sekcję `Pytania` z komentarzem i kod pliku; kod (Examiner) sprawdza, czy pod pytaniami stoją linie `Gdzie w kodzie:` ze ścieżką i linią z badanego pliku; plik końcowy czyta człowiek sprawdzający notatki w kilocode (przyszły model go pomija).
Bez zmiany kodu wolno: zmieniać kryteria pytań, przykład i instrukcję w komentarzu sekcji, opis przed nagłówkiem oraz stały tekst nagłówka pliku końcowego (linia `Zadaj pytania ...`).
Wymaga zmiany kodu: zmiana nazwy sekcji `Pytania`; zmiana składni linii `Gdzie w kodzie: <plik>:<linia>`; zmiana linii `Wygenerowano:` albo znaczników `<robot>`, `<data>`.
Sekcje o stałych nazwach: Pytania
-->

# Pytania kontrolne: <robot>

<!--
Szablon części pytań kontrolnych dla jednego pliku robota. Egzaminator pisze tylko sekcję `## Pytania` i dostaje tylko ją oraz kod pliku z numerami linii; pytania powstają z kodu, nie z notatek. Plik końcowy `notatki/pytania_kontrolne.md` składa kod (`IndexWriter`): bierze z tego szablonu tekst sprzed sekcji (bez tego komentarza), podstawia za <robot> nazwę katalogu robota, za <data> dzień wygenerowania (RRRR-MM-DD), a potem dla każdego pliku w kolejności czytania dopisuje nagłówek `## <ścieżka pliku>` i pytania egzaminatora. Pytania są dla człowieka: zadaje je przyszłemu modelowi i porównuje odpowiedzi z kodem we wskazanym miejscu.
-->

Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - IndexWriter (decodagents/agents/index_writer.py) składa nagłówek pliku końcowego z tekstu przed sekcją `Pytania` i podstawia `<robot>` oraz `<data>`; zmiana wymaga zmiany stałej w IndexWriter; test_formats.py to wykryje -->

Zadaj pytania przyszłemu modelowi i porównaj odpowiedzi z kodem we wskazanym miejscu.

## Pytania
<!-- wymagane
Dokładnie trzy pytania o ten plik, na które odpowiedź wynika z samego kodu i da się ją sprawdzić w jednym miejscu: co plik robi i w jakiej kolejności, jakie dane, ustawienia albo systemy wykorzystuje, jak reaguje na błąd. Pytania bez odwołań do notatek. Każde pytanie to linia numerowana, a pod nią (wcięcie trzy spacje) miejsce odpowiedzi w kodzie:
1. <pytanie>
   Gdzie w kodzie: `<plik>`:<linia>
Plik wpisz ze ścieżką dokładnie taką, jak w danych, a linię z zakresu linii tego pliku.
-->
<!-- dev: STAŁA NAZWA - QuestionCheck (decodagents/agents/examiner.py) czyta sekcję po nazwie i sprawdza pod pytaniami linie `Gdzie w kodzie: <plik>:<linia>`; zmiana wymaga zmiany stałej w QuestionCheck; test_formats.py to wykryje -->
