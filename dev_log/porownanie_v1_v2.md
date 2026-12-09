# decodagents: porównanie v2 z v1 (krok 31)

Dane z przebiegów z 2026-12-09 (v2) i wzorców v1 z 2026-12-08 (`tests/wzorce_v1/<robot>/_robocze/zuzycie.md`, `run_log.txt`). Roboty: 01k = `01_rpa_challange_roboforge_kopia`, 02 = `02_robot_bez_frameworku`, 03 = `03_robot_transakcje`.

## 1. Konfiguracja przebiegów

| Robot | v1 | v2 |
|---|---|---|
| 03 | analyst, reviewer, flow_writer: sonnet (`medium`); examiner, overview_writer: haiku (`small`) | planner, analyst, reviewer, flow_writer: `medium`; examiner: `small` |
| 01k, 02 | jak wyżej | wszyscy agenci `small` (oszczędność tokenów; limit wyjścia 16000) |

Porównanie czasu, tokenów i jakości z v1 jest rzetelne tylko dla robota 03. Przebiegi 01k i 02 na `small` sprawdzają gałęzie programu (framework `roboforge` z dwoma przebiegami, robot bez frameworka) i formę wyników.

## 2. Robot 03 (ta sama konfiguracja modeli)

| Miara | v1 | v2 | Zmiana |
|---|---|---|---|
| Czas całości | 330,4 s | 199,5 s | -40% |
| Czas modeli (suma wywołań) | 722,9 s | 503,7 s | -30% |
| Wywołania modelu | 32 | 29 | -3 |
| Tokeny wejścia | 330 397 | 289 518 | -12% |
| Tokeny wyjścia | 119 782 | 83 769 | -30% |

Na agenta (wywołania, tokeny wej./wyj., czas modeli):

| Agent | v1 | v2 |
|---|---|---|
| planner | 1, 4 224 / 2 393, 16,4 s | 1, 3 649 / 1 066, 7,7 s |
| analyst | 10, 104 265 / 65 984, 410,1 s | 10, 120 053 / 52 928, 307,7 s |
| reviewer | 10, 116 198 / 12 970, 97,4 s | 8, 96 042 / 8 872, 68,1 s |
| flow_writer | 2, 45 000 / 14 698, 92,1 s | 2, 42 319 / 12 752, 76,8 s |
| overview_writer | 1, 22 427 / 5 136, 21,9 s | nie ma (O5: `index.md` w całości kodem) |
| examiner | 8, 38 283 / 18 601, 84,9 s | 8, 27 455 / 8 151, 43,2 s |

Skąd różnice (część wynika z zaprojektowanych zmian, część to obserwacja): brak ponownej recenzji po poprawce (reviewer 8 zamiast 10), brak modelu przeglądu (overview_writer), dokładnie trzy pytania na plik (examiner), a krótsze odpowiedzi analityka (52 928 zamiast 65 984 tokenów wyjścia) są obserwacją z jednego przebiegu, bez ustalonej przyczyny.

## 3. Roboty 01k i 02 (v2 na `small`, v1 na `medium`; nieporównywalne w czasie i tokenach)

| Robot | v1: wywołania, tokeny wej./wyj., czas całości | v2: wywołania, tokeny wej./wyj., czas całości | Uwaga |
|---|---|---|---|
| 01k | 39, 398 385 / 120 895, 287,8 s | 32, 307 820 / 149 418, 238,0 s | `main.py` bez notatki: odpowiedź ucięta na limicie 16000 tokenów wyjścia (`small`) |
| 02 | 25, 273 241 / 87 250, 279,7 s | 18, 140 786 / 69 722, 107,0 s | `przetwarzanie.py` bez notatki: to samo ograniczenie |

W obu przypadkach plik bez notatki jest w `Pokrycie` z powodem, a przebieg dochodzi do końca (przebiegi i pytania powstają z pozostałych notatek).

## 4. Zestaw wyników (robot 03)

| Element v1 | v2 | Ocena |
|---|---|---|
| `index.md` (mapa notatek: O projekcie, Punkty wejścia, Punkty frameworka, Kolejność czytania, ...) | `index.md`: O projekcie, Jak czytać, Kolejność czytania, Spis notatek, Pliki wyników, Drzewo plików, Pokrycie | zamierzone (O5), z brakiem sekcji `Punkty wejścia` i `Punkty frameworka` - do decyzji |
| agregaty `dane.md`, `bledy.md`, `slowniczek.md`, `ustawienia.md`, `przeglad.md` | brak | zamierzone (odchudzenie, przekroje liczy przyszły model z notatek) |
| notatki plików w `notatki/` | `notatki/pliki/` z odsyłaczami `plik`:linia | zamierzone |
| notatka: Cel, Rola w przepływie, Funkcje, Czynności, Ustawienia, Błędy i wyjątki, Systemy i dostępy, Wymagania środowiska, Terminy, Uwagi utrzymaniowe, Niepewne | te same sekcje plus Dane i Braki wiedzy | zamierzone |
| `przebieg_frameworku.md`: Etapy, Przejścia, Opis etapów, Ponowienia i błędy | Framework, Etapy, Ponowienia i błędy | zamierzone (szablon uproszczony) |
| `przebieg_transakcji.md`: Czym jest transakcja, Pliki w zasięgu transakcji, Kroki, Decyzje, Błąd biznesowy a techniczny, Błędy w zasięgu transakcji, Stany końcowe, Przejścia | Czym jest transakcja, Kroki, Decyzje i rozgałęzienia, Błędy biznesowe i techniczne, Stany końcowe | zamierzone; kroki mają odsyłacze `funkcja`:linie |
| `pytania_kontrolne.md` (6,5 KB) | `notatki/pytania_kontrolne.md` (3,4 KB): trzy pytania na plik z miejscem `plik`:linia | zamierzone (dokładnie trzy, miejsce sprawdzane kodem) |
| brak odpowiednika | `notatki/braki_wiedzy.md`, `notatki/uwagi_recenzji.md` | zamierzone (nowe) |
| podsumowanie v1: `notatki: 8/8, recenzje: 10, poprawki: 2, z uwagami po ostatniej recenzji: brak` | podsumowanie v2: framework, wywołania i tokeny | do poprawy (drobne): brak linii z liczbą notatek i plików bez notatki |

## 5. Treść (robot 03)

- Rozmiary notatek plików zbliżone do v1 (np. `main.py` 16 388 / 16 230 znaków, `crm_api.py` 9 390 / 9 551).
- Przebieg transakcji w v2 ma konkretne odsyłacze (`automation_process`:59-61, `waliduj`:16-26) i listę dozwolonych typów zgłoszeń; v1 zaznaczał, że pełnej listy typów w notatkach nie ma.
- `braki_wiedzy.md` wskazuje puste `wiedza/systemy/omni.md` i dwa warianty CRM, których notatka nie umie rozróżnić (pliki wiedzy `crm_fix.md` i `crm_mobile.md`).
- `uwagi_recenzji.md`: dwie notatki z uwagami, w obu poprawka naniesiona.
- „O projekcie” to podsumowanie planisty z samej mapy, więc zawiera zastrzeżenia („prawdopodobnie”); v1 miał to samo. Spis notatek jest dokładniejszy.
- Spis notatek bierze pierwsze zdanie `Celu`; dla `main.py` wypada ono ogólnikowo („Plik `main.py` jest głównym plikiem robota ...”). Do poprawy w szablonie `notatka.md` (instrukcja sekcji `Cel`), bez zmiany kodu.

## 6. Błąd znaleziony w kroku

`IndexWriter`: wielolinijkowy komunikat błędu modelu (ucięta odpowiedź z końcówką tekstu) rozbijał `Pokrycie` na pozycje udające pliki. Poprawione: powód w jednej linii, do 200 znaków (test, 2 mutacje).

## 7. Test w kilocode (do wykonania później, poza krokiem)

Otworzyć sam katalog `decodagents_notes` robota 03, wkleić `starting_prompt.md`, zadać pytania z `notatki/pytania_kontrolne.md` i kilka pytań przekrojowych (np. „jakie dane wejściowe czyta robot”, „jakie systemy odpytuje”); porównać odpowiedzi z kodem we wskazanych miejscach.
