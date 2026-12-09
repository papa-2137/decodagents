<!-- dev: ZAKRES EDYCJI
Kto pisze: nagłówek (linie `Plik:`, `Rola:`, `Wygenerowano:`) - kod, klasa FileNote (decodagents/agents/file_note.py); sekcje od `## Cel` - model (FileNote).
Kto czyta: model dostaje same sekcje z komentarzami (PromptBuilder, decodagents/prompts.py); kod sprawdza nagłówki i wymagalność (Template, decodagents/formats.py) oraz funkcje i numery linii (LineReferenceCheck, decodagents/note_check.py); wybrane sekcje wycinają FileNote (kontekst kawałków), FlowWriter, IndexWriter i NoteReports; gotową notatkę czyta przyszły model.
Bez zmiany kodu wolno: zmieniać instrukcje w komentarzach sekcji i ich wymagalność (`wymagane`, `opcjonalne`, `wymagane dla: <rola>`); dodawać, usuwać i przestawiać sekcje spoza listy stałych nazw; zmieniać tytuł i opis przed pierwszą sekcją.
Wymaga zmiany kodu: zmiana nazwy sekcji z listy stałych nazw; zmiana składni pozycji w `Funkcje` albo odsyłaczy `funkcja`:linia (kontrola numerów linii); zmiana linii nagłówka albo znaczników `<plik>`, `<rola>`, `<data>`; nowa rola pliku w `wymagane dla:` (role nadaje skaner).
Sekcje o stałych nazwach: Cel, Funkcje, Czynności, Błędy i wyjątki, Systemy i dostępy, Braki wiedzy
-->

# Notatka: <plik>

<!--
Szablon notatki o jednym pliku robota. Nagłówek (trzy linie poniżej) pisze kod, nie model: za <plik> wstawia
ścieżkę względną pliku zapisaną z `/`, za <rola> jedną z ról `kod`, `konfiguracja`, `uruchamianie`, za <data>
dzień wygenerowania (RRRR-MM-DD). Model pisze tylko sekcje od `## Cel` i dostaje tylko je, razem z komentarzami.
Sekcję opcjonalną model może pominąć albo zostawić pustą - kod wpisuje w nią `Brak.`.
-->

Plik: `<plik>`
Rola: <rola>
Wygenerowano: <data>
<!-- dev: STAŁA NAZWA - FileNote (decodagents/agents/file_note.py) zapisuje nagłówek notatki: linie `Plik:`, `Rola:`, `Wygenerowano:` i znaczniki `<plik>`, `<rola>`, `<data>`; zmiana wymaga zmiany stałej w FileNote; test_formats.py to wykryje -->

## Cel
<!-- wymagane: Jedno do trzech zdań: po co ten plik istnieje i co robi robot dzięki niemu. Pisz o roli pliku, nie o jego budowie. -->
<!-- dev: STAŁA NAZWA - FileNote (decodagents/agents/file_note.py), FlowWriter (decodagents/agents/flow_writer.py), IndexWriter (decodagents/agents/index_writer.py) wycinają sekcję po nazwie (FileNote do kontekstu kolejnego kawałka długiego pliku), a IndexWriter bierze z niej pierwsze zdanie do spisu notatek; zmiana wymaga zmiany stałej w FileNote, FlowWriter, IndexWriter; test_formats.py to wykryje -->

## Rola w przepływie
<!-- wymagane: Kiedy i przez co plik jest uruchamiany lub używany: kto go wywołuje, co dzieje się przed nim i po nim. Dla robota z frameworkiem wskaż, gdzie plik wpina się we framework (według pliku wiedzy z planu). Odwołanie do innego pliku zapisz słowami, np. `run.bat` (linia 10), a nie w formie `nazwa`:linia. -->

## Funkcje
<!-- wymagane dla: kod
Każda funkcja, metoda i klasa pliku w osobnej linii, w kolejności z pliku. Składnia jest sztywna, bo kod sprawdza numery linii. Linia pozycji:
- `nazwa` (start-koniec) - opis
Metody zapisuj jako `Klasa.metoda`. Start i koniec to numery linii całego pliku, także gdy widzisz tylko jego fragment. Opis mówi, co robi funkcja, bez przepisywania kodu.
Przykład:
- `OmniPage.login` (15-32) - loguje do OMNI kontem technicznym i zwraca stronę startową.
-->
<!-- dev: STAŁA NAZWA - LineReferenceCheck (decodagents/note_check.py) czyta sekcję po nazwie i pozycje w sztywnej składni `- `nazwa` (start-koniec) - opis`, a z numerami linii sprawdza zakresy w kodzie pliku; zmiana wymaga zmiany stałej w LineReferenceCheck; test_formats.py to wykryje -->

## Czynności
<!-- wymagane dla: kod, uruchamianie
Numerowana lista kroków w kolejności wykonania. Każdy krok ma pogrubiony tytuł, odsyłacz do miejsca w kodzie w nawiasie i jedno do trzech zdań zwykłego tekstu: co krok robi, co czyta, co zapisuje i z jakim systemem rozmawia (nazwy zasobów w odwrotnych apostrofach). Nie wpisuj wartości sekretów (haseł, kluczy, zawartości certyfikatów), tylko ich nazwy i rodzaj. Fakt z bazy wiedzy, a nie z kodu, oznacz (wiedza: <plik>); wątpliwości wpisz do sekcji Niepewne.
Odsyłacz ma postać `funkcja`:linia albo `funkcja`:start-koniec, a metoda `Klasa.metoda`:linia. Numery linii dotyczą całego pliku. Dla pliku bez funkcji wpisz w miejscu funkcji nazwę pliku. Kod sprawdza, czy odsyłacze mieszczą się w pliku i w zakresie wskazanej funkcji.
Przykład:
1. **Zaloguj do OMNI** (`OmniPage.login`:15) Otwiera stronę logowania i wpisuje dane konta technicznego z `OMNI_USER` (zmienna środowiskowa).
-->
<!-- dev: STAŁA NAZWA - FileNote (decodagents/agents/file_note.py), FlowWriter (decodagents/agents/flow_writer.py), LineReferenceCheck (decodagents/note_check.py) wycinają sekcję po nazwie (FileNote do kontekstu kolejnego kawałka długiego pliku, FlowWriter do opisu przebiegu, LineReferenceCheck do kontroli odsyłaczy `funkcja`:linia); zmiana wymaga zmiany stałej w FileNote, FlowWriter, LineReferenceCheck; test_formats.py to wykryje -->

## Dane
<!-- opcjonalne: Dane, które plik czyta, tworzy i zapisuje: nazwa, rodzaj (plik, kolejka, baza, strona WWW, zmienna środowiskowa), kierunek, kształt (kolumny, klucze) oraz skąd dokąd płyną. Bez wartości sekretów. -->

## Ustawienia
<!-- opcjonalne: Każde ustawienie, od którego zależy działanie pliku: nazwa w odwrotnych apostrofach, skąd pochodzi (stała w kodzie, zmienna środowiskowa, plik konfiguracyjny, argument), linia w kodzie, znaczenie i wartość domyślna. Bez wartości sekretów. -->

## Błędy i wyjątki
<!-- opcjonalne: Każde miejsce, w którym plik obsługuje awarię albo ją zgłasza, także miejsca, gdzie obsługi brakuje, choć można się jej spodziewać (nieobsłużony wyjątek kończy skrypt tracebackiem). Dla każdego: odsyłacz `funkcja`:linia, sytuacja, reakcja robota i rodzaj błędu: techniczny, biznesowy albo nieokreślony. -->
<!-- dev: STAŁA NAZWA - FileNote (decodagents/agents/file_note.py), FlowWriter (decodagents/agents/flow_writer.py), LineReferenceCheck (decodagents/note_check.py) wycinają sekcję po nazwie (FileNote do kontekstu kolejnego kawałka długiego pliku, FlowWriter do opisu przebiegu, LineReferenceCheck do kontroli odsyłaczy `funkcja`:linia); zmiana wymaga zmiany stałej w FileNote, FlowWriter, LineReferenceCheck; test_formats.py to wykryje -->

## Systemy i dostępy
<!-- opcjonalne: Każdy system zewnętrzny, z którym plik rozmawia: jak robot się łączy i czego wymaga (konto, uprawnienia, adres). Dostęp z bazy wiedzy wpisz tylko wtedy, gdy dotyczy aspektu, którego plik faktycznie dotyka, i oznacz źródło (wiedza: <plik>). Bez wartości sekretów. -->
<!-- dev: STAŁA NAZWA - FlowWriter (decodagents/agents/flow_writer.py) wycina sekcję po nazwie do opisu przebiegu; zmiana wymaga zmiany stałej w FlowWriter; test_formats.py to wykryje -->

## Wymagania środowiska
<!-- opcjonalne: Lista punktowana: wersje, biblioteki, programy, uprawnienia do katalogów i inne warunki uruchomienia widoczne w tym pliku. -->

## Terminy
<!-- opcjonalne: Pojęcia z domeny lub z kodu, które przyszły czytelnik musi znać, każde wyjaśnione jednym zdaniem. Nazwę z kodu wpisz w odwrotnych apostrofach, pojęcie z domeny zwykłym tekstem. -->

## Braki wiedzy
<!-- wymagane
Czego nie znalazłeś w bazie wiedzy, a co było potrzebne do opisania tego pliku (np. opis systemu, frameworka albo dostępu). Wpisuj tylko wiedzę, której ten plik sam potrzebował (system lub framework, z którym jego kod pracuje); pusty plik wiedzy o systemie, którego ten plik nie dotyka, nie jest brakiem. Jedna pozycja na plik wiedzy: gdy pliku brakuje albo jest pusty, wystarczy go wskazać; gdy istnieje, ale nie obejmuje użytego aspektu, nazwij ten aspekt. Każda pozycja to linia:
- <czego brakuje> (szukane w: wiedza/<plik>)
Gdy niczego nie brakowało, wpisz dokładnie: Brak.
-->
<!-- dev: STAŁA NAZWA - NoteReports (decodagents/reports.py) wycina sekcję po nazwie do `notatki/braki_wiedzy.md` i pomija ją, gdy jej treść to `Brak.`; zmiana wymaga zmiany stałej w NoteReports; test_formats.py to wykryje -->

## Uwagi utrzymaniowe
<!-- opcjonalne: Lista punktowana: co trzeba wiedzieć, zmieniając ten plik (powiązania z innymi plikami, pułapki, rzeczy łatwe do zepsucia). -->

## Niepewne
<!-- opcjonalne: Lista punktowana: czego nie dało się ustalić z samego kodu i co warto sprawdzić. Nie zgaduj - wpisz tu. -->
