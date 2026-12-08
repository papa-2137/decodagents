# formaty - szablony wyników decodagents

Szablon opisuje formę jednego pliku Markdown, który pisze model (albo model razem z kodem). To zwykły Markdown: nagłówki `## ` sekcji i pod każdym komentarz `<!-- -->` z wymagalnością oraz krótką instrukcją dla modelu. Kod nie zna nazw sekcji - czyta je z szablonu (`decodagents/formats.py`, klasa `Template`), a ten sam szablon trafia do promptu. Zmiana formatu to zmiana pliku w tym katalogu, nie kodu.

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

## Pliki składane z części

- `pytania_kontrolne.md` opisuje część jednego pliku robota, czyli sekcję „Pytania”. Egzaminator pisze tylko ją, a plik końcowy składa kod: nagłówek z szablonu (tekst przed sekcją, bez komentarza, z podstawionymi `<robot>` i `<data>`), potem dla każdego pliku w kolejności czytania nagłówek `## <ścieżka>` i pytania egzaminatora.
- `index.md` opisuje cały indeks. „Jak czytać ten zestaw” i „Pliki wyników” mają stały tekst, który kod kopiuje z szablonu w całości (`Template.cut_section`); opisy przebiegu są w nim warunkowe (z frameworkiem albo bez), więc nie zależą od tego, które pliki powstały. „Przegląd” składa się z trzech sekcji od modelu (`przeglad_indeksu.md`) wstawionych jako podsekcje `###`. Kolejność czytania, spis notatek, drzewo plików i pokrycie kod składa z planu, notatek i skanu.

## Klasy wymiany

Struktury przekazywane między krokami przebiegu (`SourceFile`, `ProjectMap`, `Plan`, `NoteResult`) będą w `decodagents/model.py` (od kroku 17). Szablony ich nie opisują - opisują tylko pliki Markdown.
