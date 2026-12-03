# formaty - szablony wyników decodagents

Szablony opisują formę każdego pliku Markdown, który pisze model albo kod, oraz plików wiedzy pisanych przez zespół. Kod nie zna nazw sekcji ani składni linii: czyta je z szablonu (`decodagents/formats.py`). Zmiana formatu to zmiana pliku w tym katalogu, nie kodu.

Struktury w pamięci (szablon, wpisy wyciągane z notatek, mapa projektu, plan plannera, baza wiedzy, config, zużycie) są w `decodagents/model.py`, jako `@dataclass`. Ścieżki plików robota w strukturach i w wynikach są względne od katalogu robota, zawsze z `/`.

## Spis szablonów

| Szablon | Plik w wynikach | Kto pisze |
|---|---|---|
| `notatka.md` | `notatki/<ścieżka>.md` | nagłówek: kod; sekcje: analityk |
| `plan.md` | `_robocze/plan.md` | nagłówek: kod; sekcje: planner |
| `recenzja.md` | `_robocze/recenzje/<ścieżka>.md` | nagłówek: kod; sekcja: recenzent |
| `mapa.md` | `_robocze/mapa.md` | kod (mapa projektu ze skanera) |
| `index.md` | `index.md` | kod |
| `dane.md` | `dane.md` | kod (z linii Czyta i Zapisuje notatek) |
| `bledy.md` | `bledy.md` | kod (z błędów w notatkach) |
| `ustawienia.md` | `ustawienia.md` | kod (z ustawień w notatkach) |
| `slowniczek.md` | `slowniczek.md` | kod (z terminów w notatkach) |
| `przebieg_frameworku.md` | `przebieg_frameworku.md` | etapy i przejścia: kod; opisy: flow_writer |
| `przebieg_transakcji.md` | `przebieg_transakcji.md` | pliki i błędy w zasięgu: kod; reszta: flow_writer |
| `przebieg.md` | `przebieg.md` (robot bez frameworka) | kolejność uruchamiania i błędy: kod; przebieg: flow_writer |
| `przeglad.md` | `przeglad.md` | nagłówek: kod; sekcje: overview_writer |
| `pytania_kontrolne.md` | `pytania_kontrolne.md` | kod (pytania z mapy) i egzaminator |
| `wiedza.md` | nie trafia do wyników | zespół: nagłówek każdego pliku bazy wiedzy |
| `wiedza_frameworku.md` | nie trafia do wyników | zespół: sekcje pliku wiedzy o rodzaju framework |

## Zasady ogólne

- Sekcje są zawsze obecne i w kolejności z szablonu. Pusta sekcja opcjonalna zawiera dokładnie `Brak.`; pusta lista w polu to słowo `brak`.
- Separator części w linii to ` - ` (spacja, zwykły myślnik, spacja); opis w środku nie może zawierać takiego ciągu. Nazwy i ścieżki w odwrotnych apostrofach, odsyłacze jako `[plik:linia](notatka)`.
- Notatkę dostają tylko pliki o rolach `source`, `config`, `launch`. Pliki `doc`, `dependency`, `other` są tylko w drzewie `index.md`.
- Sekretów nie wpisujemy nigdzie: tylko nazwa i rodzaj.
- Pliki zbiorcze (mapa, index, agregaty, sekcje kodu w przebiegach) kod składa, wypełniając wzory linii z szablonu (`formats.section_by_lines`, `formats.fill_line`, `formats.render_document`); jego wynik przechodzi tę samą kontrolę formy co odpowiedź modelu.

## Nagłówek (część przed pierwszą sekcją)

Tekst przed pierwszą sekcją `## ` (bez komentarzy) to wzór nagłówka: linie z polami `<x>` kod wypełnia, gdy pisze nagłówek (notatka, index, agregaty), albo dopasowuje, gdy go czyta (plik wiedzy); linie bez pól to stały tekst kopiowany bez zmian. Komentarz w nagłówku może zawierać:

| Linia | Znaczenie |
|---|---|
| `wartości <pole>: a, b, c` | dozwolone wartości pola nagłówka |
| `opcjonalne: <pole>, <pole>` | linie nagłówka, które mogą nie wystąpić (np. `Pliki frameworka` w pliku wiedzy) |
| `wzór elementu listy: ...` | składnia elementu pól nagłówka o rodzaju `lista` |
| `kiedy czytać: ...` | jedno zdanie do spisu plików wyniku w `index.md` |

Pozostałe linie komentarza są opisem dla człowieka. Szablon może nie mieć sekcji, jeśli ma nagłówek (`wiedza.md` - treść pliku wiedzy jest dowolna).

## Atrybuty sekcji (pierwsza linia komentarza pod nagłówkiem sekcji)

Części oddzielone znakiem `|`: najpierw wymagalność, potem atrybuty `klucz: wartość`.

| Atrybut | Wartości | Znaczenie |
|---|---|---|
| wymagalność | `wymagane`, `opcjonalne`, albo np. `wymagane (source), opcjonalne (config, launch)` | może zależeć od roli pliku; pusta sekcja wymagana to błąd formy, opcjonalna ma mieć `Brak.` |
| `linie` (obowiązkowy) | klucz treści, np. `czynnosci`, `zasoby`, `pytania_dane`, albo `brak` | po tym kluczu kod znajduje sekcję (nie po nazwie): wyciąga z niej wpisy (`formats.extract_entries`, `NoteEntry.kind`) albo ją pisze. Klucz jest unikalny w szablonie; `brak` - sekcji nie czyta ani nie pisze kod |
| `pisze` (domyślnie `model`) | `model`, `kod` | sekcje `kod` nie trafiają do promptu (`formats.template_for_prompt`); w plikach mieszanych kod pilnuje, żeby model ich nie zmienił |

## Wzory linii (dalsze linie komentarza sekcji)

Kod buduje z nich kontrolę formy (`formats.check_form`) i wpisy, a model dostaje je w prompcie. Pozostałe linie komentarza to instrukcja dla modelu.

| Linia | Znaczenie |
|---|---|
| `wzór: ...` | linia pozycji, pisana bez wcięcia; każda linia bez wcięcia w sekcji musi pasować do jednego ze wzorów |
| `wzór podrzędny: ...` | wcięta linia `- ...` pod pozycją; każda pozycja ma każdą linię podrzędną dokładnie raz; inne wcięte linie (opis) są wolne |
| `wzór elementu listy: ...` | składnia elementu pola o rodzaju `lista`; elementy oddzielone przecinkami albo słowo `brak` |
| `wartości <pole>: a, b, c` | dozwolone wartości pola |

Pola we wzorze: `<nazwa>` - dowolny tekst, `<nazwa:liczba>` - same cyfry, `<nazwa:lista>` - lista według `wzór elementu listy`. Nazwy pól to identyfikatory bez polskich znaków (np. `pewnosc`) i są nazwami pól wpisów (`NoteEntry.fields`). Reszta wzoru to tekst dosłowny.

### Przejścia (dane do diagramów)

Diagramów (np. Mermaid) nie generujemy. Przebiegi (`przebieg_frameworku.md`, `przebieg_transakcji.md`) mają sekcję `Przejścia`: graf jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>`. Węzły to numery etapów albo kroków z tego samego pliku oraz `start` i `koniec`; rodzaj: `zwykłe`, `warunek`, `wyjątek`, `ponowienie`, `pętla`. Rozgałęzienie to kilka krawędzi z jednego węzła, złączenie - kilka krawędzi do jednego węzła. Z takiej listy kod albo inne narzędzie zrobi później dowolny diagram (decyzja z kroku 45). W `przebieg_transakcji.md` przejścia pisze model (sekcja wymagana, krok 47), a kod sprawdza graf: kroki numerowane od 1 bez luk, węzły istnieją, dokładnie jedna krawędź ze `start`, nic do `start` i nic z `koniec`, każdy krok ma wyjście, co najmniej jedna krawędź do `koniec`.

## Notatka - skrót składni (źródłem prawdy są wzory w `notatka.md`)

| Sekcja | Składnia |
|---|---|
| Funkcje | ``- `Klasa.metoda` (12-48) - opis`` |
| Czynności | ``1. **Tytuł** (`funkcja`:15)``, niżej wcięte linie `- Czyta:`, `- Zapisuje:`, `- System:`, `- Pewność:` |
| Czyta, Zapisuje | ``` `zasób` (rodzaj), `zasób` (rodzaj) ``` albo `brak` |
| Pewność | `z kodu`, `z bazy wiedzy` albo `domysł` |
| Ustawienia | ``- `NAZWA` (rodzaj, linia 8) - opis``; rodzaj: `stała w kodzie`, `zmienna środowiskowa`, `plik konfiguracyjny`, `argument` |
| Błędy i wyjątki | ``- `funkcja`:40 - sytuacja - reakcja - rodzaj: techniczny``; rodzaj: `techniczny`, `biznesowy`, `nieokreślony` |
| Systemy i dostępy | ``- `OMNI` - jak robot się łączy - dostęp: czego wymaga - źródło: kod`` (albo `źródło: baza wiedzy, <plik>`) |
| Terminy | ``- `termin` - wyjaśnienie`` |

Lokalizacja wpisu w agregatach (plik:linia) to numer linii z nagłówka czynności lub błędu.

## Notatka wzorcowa

`tests/przyklady/notatki/raport.py.md` - ręcznie napisana notatka dla `raport.py` robota 02 (bez frameworka). Służy do testów `formats.py` i jako wzór dla promptu analityka.
