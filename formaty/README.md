# formaty - szablony wyników decodagents

Szablon opisuje formę jednego pliku Markdown, który pisze model (albo model razem z kodem). To zwykły Markdown: nagłówki `## ` sekcji i pod każdym komentarz `<!-- -->` z wymagalnością oraz krótką instrukcją dla modelu. Nagłówki i wymagalność kod czyta z szablonu (`decodagents/formats.py`, klasa `Template`), a ten sam szablon trafia do promptu. Zmiana formatu to zmiana pliku w tym katalogu, nie kodu - z wyjątkiem nazw i składni, które czyta kod (tabela „Co wymaga zmiany kodu” niżej).

## Jak czytać szablon

- Tekst przed pierwszą sekcją `## ` jest dla ludzi i dla kodu (opis szablonu, wzór nagłówka pisanego przez kod). Do promptu trafiają same sekcje z komentarzami.
- Pierwsza linia komentarza pod nagłówkiem sekcji to wymagalność, reszta komentarza to instrukcja dla modelu:

| Komentarz | Znaczenie |
|---|---|
| `<!-- wymagane: instrukcja -->` | sekcja wymagana dla każdej roli pliku |
| `<!-- opcjonalne: instrukcja -->` | sekcję można pominąć albo zostawić pustą |
| `<!-- wymagane dla: kod, uruchamianie` (instrukcja w kolejnych liniach) | sekcja wymagana tylko dla plików o wymienionych rolach, dla pozostałych opcjonalna |

- Kod sprawdza tylko nagłówki: czy są wymagane sekcje, czy nie ma sekcji spoza szablonu ani powtórzonych, czy kolejność jest zgodna z szablonem i czy sekcja wymagana ma treść. Treści sekcji nie ocenia.
- Sekcję opcjonalną, którą model pominął albo zostawił pustą, uzupełnia kod słowem `Brak.` (w kolejności szablonu). Sekcja wymagana bez treści jest błędem formy i wraca do modelu do poprawki; gdy niczego nie ma do napisania, model wpisuje `Brak.` sam.
- Role plików, z których notatki dostają sekcje wymagane dla roli: `kod`, `konfiguracja`, `uruchamianie` (plik uruchamiający, np. `.bat`). Role przypisuje skaner; pliki innych rodzajów (dokumentacja, zależności, sekrety) nie mają notatek.
- Ścieżki plików robota w wynikach są względne od katalogu robota i zawsze z `/`. Sekretów (haseł, kluczy, zawartości certyfikatów) nie wpisujemy nigdzie - tylko nazwę i rodzaj.

## Konwencje komentarzy

W szablonach występują cztery rodzaje komentarzy i oznaczeń:

| Zapis | Kto czyta | Znaczenie |
|---|---|---|
| `<!-- wymagane: ... -->`, `<!-- opcjonalne: ... -->`, `<!-- wymagane dla: <rola> ... -->` | `Template`, model | wymagalność sekcji i instrukcja dla modelu; trafia do promptu |
| `(wiedza: <plik>)` i odsyłacze do notatek w tekście pisanym przez model | model pisze, człowiek i przyszły model czytają | źródło faktu: baza wiedzy albo notatka; kod sprawdza tylko odsyłacze `` `funkcja`:linia `` (kontrola linii) |
| `<!-- dev: ZAKRES EDYCJI ... -->` na samym początku szablonu | deweloper | kto pisze plik, kto go czyta, co wolno zmienić bez kodu, co wymaga zmiany kodu i lista sekcji o stałych nazwach |
| `<!-- dev: STAŁA NAZWA - <klasa> (<moduł>) ... -->` pod komentarzem wymagalności sekcji (albo pod liniami nagłówka pliku) | deweloper | sekcja albo linia, której nazwę lub składnię czyta kod; wskazuje klasę ze stałą i moduł |

Komentarze `<!-- dev: ... -->` (także wielolinijkowe) są tylko dla osób zmieniających szablon. `Template` pomija je tak, jakby ich nie było: nie trafiają do promptu, nie liczą się jako treść sekcji ani jako komentarz z wymagalnością. Z kopii `starting_prompt.md` w wynikach usuwa je `OutputDir`.

Notka `STAŁA NAZWA` ma stałą postać: `<!-- dev: STAŁA NAZWA - <klasa> (<moduł>) <co kod robi z sekcją>; zmiana wymaga zmiany stałej w <klasa>; test_formats.py to wykryje -->`. Wskazujemy klasę i moduł, bez nazw metod prywatnych. Nazwa sekcji używana przez kod jest stałą w klasie, która jej używa (jedno miejsce na nazwę), a test w `tests/unit/test_formats.py` sprawdza, że każda taka stała istnieje jako sekcja w swoim szablonie. Kod, który zaczyna korzystać z nazwy sekcji, w tym samym kroku dodaje stałą, notkę `dev:` w szablonie i pozycję w tym teście (`AGENTS.md`, zasady architektury, punkt 3).

## Składnia w notatce

Notatka jest zwykłym tekstem poza dwiema rzeczami, które sprawdza kod (kontrola numerów linii):

- w sekcji „Funkcje” każda pozycja to linia ``- `nazwa` (start-koniec) - opis``, metody jako `Klasa.metoda`,
- odsyłacze do miejsc w kodzie pliku mają postać `` `funkcja`:linia `` albo `` `funkcja`:start-koniec ``; numery linii dotyczą całego pliku.

Fakt z bazy wiedzy, którego nie widać w kodzie, ma oznaczone źródło: `(wiedza: systemy/omni.md)`. Czego nie ma ani w kodzie, ani w wiedzy, model wpisuje do „Niepewne” albo „Braki wiedzy”.

## Składnia w pozostałych szablonach

Poza notatką kod czyta w wynikach modelu tylko to, co opisują komentarze szablonów:

- `plan.md`: sekcja „Framework” to jedna linia ``<nazwa> - wiedza: frameworki/<plik>.md`` albo samo `brak` (framework bez pliku wiedzy też jest `brak`: robot dostaje wtedy `przebieg.md`); „Kolejność czytania” to lista numerowana ścieżek w odwrotnych apostrofach; w „Pliki” każdy plik ma podsekcję `### <ścieżka>` z liniami `Wskazówka:` i `Wiedza:` (ścieżki z `wiedza/` po przecinku albo `brak`),
- `recenzja.md`: uwagi to linie ``- [<sekcja notatki>] <opis>``, a brak uwag to dokładnie `Brak uwag.` (kod uznaje za brak uwag także samo `Brak.`),
- `pytania_kontrolne.md`: pod każdym z trzech pytań stoi linia ``Gdzie w kodzie: `<plik>`:<linia>``,
- odsyłacze do notatek: z plików w `notatki/` (przebiegi, przekroje) `[src/plik.py](pliki/src/plik.py.md)`, z `index.md` `[src/plik.py](notatki/pliki/src/plik.py.md)`; miejsce w kodzie zawsze tak jak w notatce, `` `funkcja`:linia ``.

## Spis szablonów

Plik wyniku jest liczony od `<robot>/decodagents_notes/`. W każdym szablonie tekst przed pierwszą sekcją (tytuł, komentarz dla ludzi, linie nagłówka) jest dla kodu i dla ludzi, a model dostaje same sekcje.

| Szablon | Plik wyniku | Kto pisze |
|---|---|---|
| `notatka.md` | `notatki/pliki/<ścieżka>.md` | nagłówek: kod; sekcje: model (`FileNote`) |
| `plan.md` | `notatki/_robocze/plan.md` | nagłówek: kod; sekcje: model (`Planner`) |
| `recenzja.md` | nie trafia do wyników; uwagi zbiera `NoteReports` do `notatki/uwagi_recenzji.md` | model (recenzent w `FileNote`) |
| `przebieg_frameworku.md` | `notatki/przebieg_frameworku.md` (robot z frameworkiem) | nagłówek: kod; sekcje: model (`FlowWriter`) |
| `przebieg_transakcji.md` | `notatki/przebieg_transakcji.md` (robot z frameworkiem) | nagłówek: kod; sekcje: model (`FlowWriter`) |
| `przebieg.md` | `notatki/przebieg.md` (robot bez frameworka, zamiast dwóch powyższych) | nagłówek: kod; sekcje: model (`FlowWriter`) |
| `przekroje.md` | `notatki/przekroje.md` | nagłówek: kod; sekcje: model (`CrossSectionWriter`) |
| `pytania_kontrolne.md` | `notatki/pytania_kontrolne.md` | część jednego pliku: model (`Examiner`); plik końcowy: kod (`IndexWriter`) |
| `przeglad_indeksu.md` | sekcja „Przegląd” w `index.md` | model (`IndexWriter`) |
| `index.md` | `index.md` | kod (`IndexWriter`); przegląd od modelu, stałe teksty z szablonu, reszta ze skanu, planu i notatek |
| `starting_prompt.md` | `starting_prompt.md` | kopia bez zmian i bez modelu (`OutputDir`, wołana z `DecodagentsRun`) |

Pliki `notatki/braki_wiedzy.md` i `notatki/uwagi_recenzji.md` składa kod (`NoteReports`) z notatek i wyników recenzji; nie mają szablonów.

## Co wymaga zmiany kodu

Bez zmiany kodu wolno zmieniać instrukcje w komentarzach, wymagalność sekcji oraz (poza sekcjami z tabeli) dodawać, usuwać i przestawiać sekcje. Zmiana nazwy albo składni z tabeli wymaga zmiany stałej w wymienionej klasie i szablonie w tym samym kroku. Nazwy klas i modułów pochodzą z `dev_log/plan.md`, sekcja 5; klasy, które jeszcze nie powstały, są tam tylko zapowiedziane. Pełny zakres edycji każdego szablonu opisuje jego blok `ZAKRES EDYCJI`.

| Szablon | Co czyta kod | Klasa (moduł) |
|---|---|---|
| `notatka.md` | nagłówek: linie `Plik:`, `Rola:`, `Wygenerowano:`, znaczniki `<plik>`, `<rola>`, `<data>` | `FileNote` (`agents/file_note.py`) |
| | sekcja `Cel`, w tym jej pierwsze zdanie do spisu notatek | `FlowWriter`, `CrossSectionWriter`, `IndexWriter` |
| | sekcja `Funkcje` i składnia pozycji ``- `nazwa` (start-koniec) - opis`` | `LineReferenceCheck` (`note_check.py`) |
| | sekcje `Czynności`, `Błędy i wyjątki`, `Systemy i dostępy` | `FlowWriter` (`agents/flow_writer.py`) |
| | sekcje `Dane`, `Ustawienia`, `Błędy i wyjątki`, `Systemy i dostępy`, `Terminy` | `CrossSectionWriter` (`agents/cross_writer.py`) |
| | sekcja `Braki wiedzy` i treść `Brak.` | `NoteReports` (`reports.py`) |
| `plan.md` | nagłówek (`<robot>`, `Wygenerowano:`) | `Planner` (`agents/planner.py`) |
| `plan.md` | sekcje `Podsumowanie`, `Framework`, `Kolejność czytania`, `Pliki`; linie `Wskazówka:` i `Wiedza:` | `PlanCheck` (`agents/planner.py`) |
| `recenzja.md` | sekcja `Uwagi` i zapis braku uwag (`Brak uwag.`, `Brak.`) | `FileNote` (`agents/file_note.py`) |
| `przebieg_frameworku.md`, `przebieg_transakcji.md`, `przebieg.md` | tylko nagłówek (`<robot>`, `Wygenerowano:`) i nazwa szablonu; nazw sekcji kod nie czyta | `FlowWriter` (`agents/flow_writer.py`) |
| `przekroje.md` | tylko nagłówek (`<robot>`, `Wygenerowano:`) i nazwa szablonu; nazw sekcji kod nie czyta | `CrossSectionWriter` (`agents/cross_writer.py`) |
| `pytania_kontrolne.md` | sekcja `Pytania`, linia `Gdzie w kodzie: <plik>:<linia>`; tekst przed sekcją z `<robot>` i `<data>` | `Examiner` (`agents/examiner.py`), `IndexWriter` |
| `przeglad_indeksu.md` | nic poza nazwą szablonu i poziomem nagłówków (sekcje wchodzą do `index.md` jako `###`) | `IndexWriter` (`agents/index_writer.py`) |
| `index.md` | nagłówek (`<robot>`, `<technologia>`, `<framework>`, `<data>`) i wszystkie sekcje: `Przegląd`, `Jak czytać ten zestaw`, `Kolejność czytania`, `Spis notatek`, `Pliki wyników`, `Drzewo plików`, `Pokrycie` | `IndexWriter` (`agents/index_writer.py`) |
| `starting_prompt.md` | tylko nazwa pliku i brak znaczników do podstawienia; nazwy plików wyników w treści muszą zgadzać się z układem wyników | `OutputDir` (`output.py`) |

## Pliki składane z części

- `pytania_kontrolne.md` opisuje część jednego pliku robota, czyli sekcję „Pytania”. Egzaminator pisze tylko ją, a plik końcowy składa kod: nagłówek z szablonu (tekst przed sekcją, bez komentarza, z podstawionymi `<robot>` i `<data>`), potem dla każdego pliku w kolejności czytania nagłówek `## <ścieżka>` i pytania egzaminatora.
- `index.md` opisuje cały indeks. „Jak czytać ten zestaw” i „Pliki wyników” mają stały tekst, który kod kopiuje z szablonu w całości (`Template.cut_section`); opisy przebiegu są w nim warunkowe (z frameworkiem albo bez), więc nie zależą od tego, które pliki powstały. „Przegląd” składa się z trzech sekcji od modelu (`przeglad_indeksu.md`) wstawionych jako podsekcje `###`. Kolejność czytania, spis notatek, drzewo plików i pokrycie kod składa z planu, notatek i skanu.

## Klasy wymiany

Struktury przekazywane między krokami przebiegu (`SourceFile`, `ProjectMap`, `Plan`, `NoteResult`) będą w `decodagents/model.py` (od kroku 17). Szablony ich nie opisują - opisują tylko pliki Markdown.
