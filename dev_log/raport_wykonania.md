# decodagents v2 - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku; zamknięta faza przechodzi do archiwum `dev_log/raport_wykonania_fazy_<litera>.md`. Raport v1: `dev_log/v1/`.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | ✅ (archiwum) |
| B - Model, szablony i prompty (7-11) | ✅ (archiwum) |
| C - Formaty i wiedza (12-14, z 13a) | ✅ (archiwum) |
| D - Skan i graf (15-18) | ✅ (archiwum) |
| E - Notatki (19-26) | ✅ (archiwum) |
| F - Przebiegi, pytania i index (27-31) | ✅ (archiwum) |
| G - Rozszerzalność i porządek (32-34, z 34a) | ✅ (archiwum) |
| H - Wdrożenie i zamknięcie (35-37) | 🟡 (35 przygotowany, czeka na wynik z miasta; 36 ✅) |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model, szablony, prompty (11) ✅ · M3 formaty i wiedza (14) ✅ · M4 skan w grafie (18) ✅ · M5 notatki (26) ✅ · M6 komplet wyników i porównanie z v1 (31) ✅ · M7 rozszerzalność i rozmiar kodu (34) ✅ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Archiwum zamkniętych faz: `dev_log/raport_wykonania_fazy_A-C.md` (kroki 1-14 z 13a, z wpisami kroków i stanem po kroku 13), `dev_log/raport_wykonania_fazy_D.md` (kroki 15-18, ze stanem po kroku 18), `dev_log/raport_wykonania_fazy_E.md` (kroki 19-26, ze stanem po kroku 26), `dev_log/raport_wykonania_fazy_F.md` (kroki 27-31, ze stanem po kroku 31; zestawienie z v1: `dev_log/porownanie_v1_v2.md`), `dev_log/raport_wykonania_fazy_G.md` (kroki 32-34a, ze stanem po kroku 34a).

Stan po ostatnim kroku (krok 34a; kod jak po kroku 34): `python -m pytest tests/unit` → 448 passed, 2 skipped (test kontraktu czeka na projekty `uipath` i `nice`) · **logika pakietu (`python -m tests.logic_lines`) → 2149**; największe moduły: `agents/file_note.py` 253, `formats.py` 146, `scanner.py` 144, `agents/planner.py` 135, `technologies/python.py` 115, `llm.py` 109, `config.py` 101, `graph.py` 101, `tools.py` 92, `agents/index_writer.py` 92, `agents/flow_writer.py` 86, `run.py` 82, `output.py` 81, `technologies/base.py` 74, `prompts.py` 69, `progress.py` 68, `agents/examiner.py` 65, `note_check.py` 60, `generate.py` 59, `knowledge.py` 50, `reports.py` 45, `chunks.py` 37, `context.py` 36, `model.py` 35, `state.py` 10 · cel całości ≤ ok. 2150 (zapas 1 linia); przekroczone budżety: `tools.py` 92/90, `run.py` 82/80 (krok 20a, po kroku 34), `reports.py` 45/40 (krok 25) - za zgodą użytkownika; `flow_writer.py` 86/80 (+7,5%), `examiner.py` 65/60 (+8%), `graph.py` 101/95 (+6,3%), `technologies/base.py` 74/70 (+5,7%) - reguła 10%. Profile w `config.yaml` przywrócone: `medium` dla planner, analyst, editor, reviewer, flow_writer, `small` dla examiner.
---

## Kroki

<!-- Wzór wpisu (15-25 linii; szczegóły są w kodzie i w historii git):
### Krok N. Tytuł - ✅
- Co zrobione (pliki, klasy, najważniejsze metody).
- Przeniesione z v1 (pliki źródłowe) / napisane od nowa.
- Decyzje i odstępstwa od planu (szczegóły w `dev_log/raport_wykonania_decyzje.md`).
- Testy: pliki testowe, wynik pytest.
- Test użytkownika: wynik.
- Propozycja commita: „Krok N: …”
Zamknięta faza przechodzi do `dev_log/raport_wykonania_fazy_<litera>.md`; kopia w projekcie claude.ai tylko przy zamknięciu fazy.
-->

Wpisy faz otwartych dopisujemy poniżej.

(Faza E zamknięta: wpisy kroków 19-26 w `dev_log/raport_wykonania_fazy_E.md`.)

(Faza F zamknięta: wpisy kroków 27-31 w `dev_log/raport_wykonania_fazy_F.md`.)

(Faza G zamknięta: wpisy kroków 32-34a w `dev_log/raport_wykonania_fazy_G.md`.)

### Krok 35. Wdrożenie - 🟡 (przygotowane, wykonanie na mieście)
- **Co zrobione:** `dev_log/wdrozenie_v2.md` - lista dla użytkownika: przed wyjazdem (commity, ZIP gałęzi `v2`, wzorce v1), instalacja (`venv`, `requirements.txt`, sprawdzenie zmiennych `BAZOOKA_KEY`, `BAZOOKA_URL`), konfiguracja (przełączenie 6 par linii profili, `paths.wiedza`, `technologies: [python]`), `probe_llm` na obu profilach z tabelą reakcji na błędy (zmienna, parametr, ucięcie, połączenie), testy, przebieg na robocie docelowym (kopia przy katalogu tylko do odczytu, przeniesienie wyników v1), osiem punktów porównania z v1 i lista tego, co przekazać inżynierowi.
- **`config.yaml`:** przywrócone z v1 zakomentowane linie „na miasto” pod `model`, `api_key_env`, `base_url_env` obu profili i nagłówek z instrukcją przełączania (zasada z `architecture/02_dev-agents/reguly-kodu.md`, pkt 1); w v2 do tej pory ich nie było. `README.md`: akapit o przełączaniu i odsyłacz do listy wdrożenia.
- **Odstępstwo od planu:** lista kroków w osobnym pliku `dev_log/wdrozenie_v2.md` zamiast w raporcie - użytkownik zabiera ją na komputer docelowy.
- **Testy:** bez zmian kodu (448 passed, 2 skipped; logika 2149).
- **Test użytkownika:** wdrożenie i porównanie na mieście - do wykonania; zmiany kodu po wyniku jako kroki 35a….
- Propozycja commita: „Krok 35: lista wdrożenia i linie konfiguracji na miasto”.

### Krok 36. Dokumentacja HTML - ✅
- **Co zrobione:** `docs/decodagents-dokumentacja.html` (jeden plik, ok. 50 KB, bez zależności zewnętrznych) w systemie wizualnym dokumentacji v1 (te same kolory, krój, menu boczne z zakładkami, układ na telefon, wydruk wszystkich zakładek). Zakładki: Przegląd (wejście i wyjście, 5 kroków uruchomienia, kody wyjścia, katalog wyników, kilocode, pojęcia, różnice v1/v2), Struktura (drzewo repozytorium z rolą każdego modułu, warstwy), Przepływ (graf 6 węzłów w SVG, krok po kroku: czyta / węzeł / zwraca), Konfiguracja (każdy klucz `config.yaml` z wartością domyślną, szablony ze stałymi nazwami, prompty, baza wiedzy, dom → miasto), Rozszerzenia (system i framework, format, prompt, model, technologia, nowy agent), Przewodnik dewelopera (pięć zdań, zasady architektury, kod obiektowy z odsyłaczem do `general_coding_standards.md`, kolejność czytania kodu, testy, tabela diagnozy błędów, gdzie co zmienić, znane ograniczenia).
- **Sprawdzone:** wszystkie odsyłacze wewnętrzne mają cel, HTML bez niezamkniętych znaczników, render w przeglądarce bez błędów konsoli (zrzuty zakładek Przegląd i Przepływ); fakty porównane z kodem (stałe nazwy szablonów z bloków `ZAKRES EDYCJI`, komunikaty błędów z `llm.py`, nazwy etapów logu, kody wyjścia z `main.py` i `run.py`).
- **Bez zmian kodu:** logika 2149, testy 448 passed, 2 skipped.
- **Test użytkownika:** otwarcie pliku w przeglądarce - do potwierdzenia.
- Propozycja commita: „Krok 36: dokumentacja HTML v2”.

### Krok 36a. Dokumentacja HTML w pełnym układzie v1 - ✅
- **Uwagi użytkownika:** animacja z czerwoną kropką i pokazanie równoległych agentów jak w poprzednich dokumentacjach, podpowiedzi po najechaniu na węzły grafu i na elementy struktury, kliknięcie węzła przenosi do opisu kroku, pełne opisowe zdania, bez sekcji „dom → miasto” i bez wskazywania, gdzie leży repozytorium.
- **Co zrobione:** `docs/decodagents-dokumentacja.html` napisany od nowa (ok. 108 KB): styl w całości z dokumentacji v1; graf przepływu rysowany skryptem jak w v1 (czerwona kropka przechodzi przez sześć węzłów, `file_note` i `examiner` jako wachlarze trzech gałęzi z podpisem `Send`, układ pionowy na telefonie), podpowiedź przy każdym węźle (co robi, lista kroków, wynik), kliknięcie albo Enter przewija do kroku; „Krok po kroku” w układzie v1 (czyta / co się dzieje z wołanymi metodami / zapisuje) dla startu, sześciu węzłów i podsumowania; struktura jako drzewa z podpowiedziami „Czym jest” i „Rola w projekcie” dla każdego pliku i katalogu (także `formaty/`, `prompts/`, `wiedza/`, `tests/`, `dev_log/`, katalog wyników), przypinanie kliknięciem, Esc zamyka; dłuższe, pełne opisy w Przeglądzie, Konfiguracji, Rozszerzeniach i Przewodniku.
- **Bez „miasta” i GitHuba:** sekcja „Dom → miasto” usunięta; w Przeglądzie nowa część „Uruchomienie na nowym komputerze albo z innym serwerem modeli” (pobranie kodu z repozytorium bez wskazania miejsca, środowisko, zmienne, profile, wiedza, sprawdzenie, pierwszy przebieg). To samo w `config.yaml` (komentarz o „drugim serwerze modeli”), `README.md` i `dev_log/wdrozenie_v2.md` (komputer docelowy, pobranie kodu z repozytorium).
- **Sprawdzone w przeglądarce:** brak błędów konsoli, 10 węzłów-przycisków i kropka w grafie, podpowiedź węzła i elementu struktury, kliknięcie węzła `examiner` przewija do jego kroku, układ na telefonie; wszystkie odsyłacze i cele kliknięć istnieją, HTML bez niezamkniętych znaczników.
- **Bez zmian kodu:** logika 2149, testy 448 passed, 2 skipped.
- **Test użytkownika:** przejrzenie dokumentacji w przeglądarce - do potwierdzenia.
- Propozycja commita: „Krok 36a: dokumentacja HTML z animowanym grafem i podpowiedziami jak w v1”.

---

## Decyzje

Tabela decyzji faz otwartych (wiersze po każdym kroku) jest w `dev_log/raport_wykonania_decyzje.md`; decyzje zamkniętych faz w `dev_log/raport_wykonania_decyzje_fazy_<litera>.md` (A-C, D, E, F, G).
