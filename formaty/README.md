# formaty - szablony wyników decodagents

Szablony opisują formę plików, które powstają w katalogu wyników. Kod nie zna nazw sekcji: czyta je z szablonu (`decodagents/formats.py`, kroki 12-13). Zmiana formatu to zmiana pliku w tym katalogu, nie kodu.

## Spis szablonów

| Szablon | Kto pisze plik | Status |
|---|---|---|
| `notatka.md` | nagłówek: kod; sekcje: analityk (`analyst`) | krok 11 |
| pozostałe (`plan.md`, `recenzja.md`, `index.md`, agregaty, przebiegi, `przeglad.md`, `pytania_kontrolne.md`, `wiedza.md`, `wiedza_frameworku.md`) | zgodnie z `dev_log/plan.md`, sekcja 6.2 | krok 14 |

Struktury w pamięci (wpisy wyciągane z notatek, config, zużycie) są w `decodagents/model.py`, jako `@dataclass`.

## Notatka - zasady ogólne

- Nagłówek (`Plik`, `Rola`, `Zakres`, `Punkty frameworka`, `Wygenerowano`) pisze kod. `Rola` to rola pliku ze skanu: `source`, `config` albo `launch`. `Zakres` ma wartości `przebieg`, `transakcja`, `błąd` albo `brak`.
- Sekcje są zawsze obecne i w kolejności z szablonu. Pusta sekcja opcjonalna zawiera dokładnie `Brak.`.
- Notatkę dostają tylko pliki o rolach `source`, `config`, `launch`. Pliki `doc`, `dependency`, `other` są tylko w drzewie `index.md`.
- Sekretów nie wpisujemy: tylko nazwa i rodzaj.

## Atrybuty sekcji (pierwsza linia komentarza pod nagłówkiem sekcji)

Linia ma trzy części oddzielone znakiem `|`; reszta komentarza to instrukcja dla modelu.

| Atrybut | Wartości | Znaczenie |
|---|---|---|
| wymagalność | `wymagane`, `opcjonalne`, albo np. `wymagane (source), opcjonalne (config, launch)` | zależna od roli pliku; sekcja pusta wymagana to błąd formy, opcjonalna ma mieć `Brak.` |
| `scalanie` | `cel`, `dopisz`, `dopisz-numeruj`, `unikalne` | jak scalić notatki kawałków tego samego pliku: cel złożony z celów kawałków; listy dopisane; czynności dopisane z ciągłą numeracją; listy bez powtórzeń |
| `linie` | `funkcje`, `czynnosci`, `ustawienia`, `bledy`, `systemy`, `terminy`, `brak` | typ wpisów w sekcji, które czyta kod (agregaty, indeks); `brak` - sekcja tylko dla człowieka i modelu |

## Wzory linii (dalsze linie komentarza)

Składnię linii czytanych przez kod zapisujemy w komentarzu sekcji, po linii atrybutów. Kod buduje z nich kontrolę formy (`formats.check_form`), a model dostaje je w prompcie (`formats.template_for_prompt`). Pozostałe linie komentarza to instrukcja dla modelu.

| Linia | Znaczenie |
|---|---|
| `wzór: ...` | linia pozycji, pisana bez wcięcia; każda linia bez wcięcia w sekcji musi pasować do jednego ze wzorów |
| `wzór podrzędny: ...` | wcięta linia `- ...` pod pozycją; każda pozycja ma każdą linię podrzędną dokładnie raz; inne wcięte linie (opis) są wolne |
| `wzór elementu listy: ...` | składnia elementu pola o rodzaju `lista`; elementy oddzielone przecinkami albo słowo `brak` |
| `wartości <pole>: a, b, c` | dozwolone wartości pola |

Pola we wzorze: `<nazwa>` - dowolny tekst, `<nazwa:liczba>` - same cyfry, `<nazwa:lista>` - lista według `wzór elementu listy`. Nazwy pól to identyfikatory bez polskich znaków (np. `pewnosc`); w kroku 13 staną się polami wpisów wyciąganych z notatek. Reszta wzoru to tekst dosłowny.

## Składnia linii czytanych przez kod

Wzory w `notatka.md` są źródłem prawdy; tabela niżej to skrót dla człowieka. Separator części w linii to ` - ` (spacja, zwykły myślnik, spacja); opis w środku nie może zawierać takiego ciągu. Nazwy i ścieżki w odwrotnych apostrofach.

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

`tests/przyklady/notatki/raport.py.md` - ręcznie napisana notatka dla `raport.py` robota 02 (bez frameworka). Służy do testów `formats.py` (kroki 12-13) i jako wzór dla promptu analityka.
