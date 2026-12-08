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

## Spis szablonów

Szablony oznaczone „(krok 13)” powstają w kolejnym kroku planu. Plik wyniku jest liczony od `<robot>/decodagents_notes/`.

| Szablon | Plik wyniku | Kto pisze |
|---|---|---|
| `notatka.md` | `notatki/pliki/<ścieżka>.md` | nagłówek: kod; sekcje: model (`FileNote`) |
| `plan.md` (krok 13) | `notatki/_robocze/plan.md` | model (`Planner`) |
| `recenzja.md` (krok 13) | nie trafia do wyników; uwagi zbiera `NoteReports` do `notatki/uwagi_recenzji.md` | model (recenzent w `FileNote`) |
| `przebieg_frameworku.md` (krok 13) | `notatki/przebieg_frameworku.md` | model (`FlowWriter`) |
| `przebieg_transakcji.md` (krok 13) | `notatki/przebieg_transakcji.md` | model (`FlowWriter`) |
| `przebieg.md` (krok 13) | `notatki/przebieg.md` (robot bez frameworka) | model (`FlowWriter`) |
| `przekroje.md` (krok 13) | `notatki/przekroje.md` | model (`CrossSectionWriter`) |
| `pytania_kontrolne.md` (krok 13) | `notatki/pytania_kontrolne.md` | części: model (`Examiner`); składanie: kod (`IndexWriter`) |
| `index.md` (krok 13) | `index.md` | sekcja „Przegląd”: model; reszta: kod (`IndexWriter`) |
| `starting_prompt.md` (krok 13) | `starting_prompt.md` | kopia szablonu, bez modelu (`OutputDir`) |

Pliki `notatki/braki_wiedzy.md` i `notatki/uwagi_recenzji.md` składa kod (`NoteReports`) z notatek i wyników recenzji; nie mają szablonów.

## Klasy wymiany

Struktury przekazywane między krokami przebiegu (`SourceFile`, `ProjectMap`, `Plan`, `NoteResult`) będą w `decodagents/model.py` (od kroku 17). Szablony ich nie opisują - opisują tylko pliki Markdown.
