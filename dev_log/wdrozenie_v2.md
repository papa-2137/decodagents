# decodagents v2 - wdrożenie na komputerze docelowym (krok 35)

> Lista do wykonania przez użytkownika na docelowym komputerze. Wynik (linie podsumowania, uwagi z porównania) wraca do inżyniera; poprawki tylko konfiguracyjne, zmiany kodu jako kroki 35a, 35b… Instalacja od zera jest też opisana w `README.md`.

## 1. Przygotowanie

1. Wszystkie commity wypchnięte (`git status -u` → `nothing to commit, working tree clean`, gałąź `v2`).
2. Pobierz kod z repozytorium (gałąź `v2`) albo przygotuj jego archiwum.
3. Upewnij się, że na komputerze docelowym są też `tests\wzorce_v1\` do porównania i prawdziwe pliki wiedzy zespołu, jeśli są poza repozytorium.

## 2. Instalacja

1. Umieść kod w nowym katalogu, np. `...\decodagents_v2`. **Nie nadpisuj katalogu v1** - zostaje do porównania.
2. W PowerShellu, w katalogu głównym rozpakowanego repozytorium:

   ```powershell
   python --version
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   Oczekiwane: Python 3.14 (sprawdzony; inna wersja 3.1x najpewniej też zadziała, ale zgłoś ją). Gdy `pip` nie przechodzi przez sieć firmową, użyj tych samych ustawień `pip` (proxy, indeks), co przy instalacji v1.
3. Zmienne środowiskowe modelu (te same co dla v1): sprawdź, czy są ustawione.

   ```powershell
   echo $env:BAZOOKA_URL
   if ($env:BAZOOKA_KEY) { "klucz ustawiony" } else { "BRAK KLUCZA" }
   ```

## 3. Konfiguracja (`config.yaml`)

1. **Przełącz profile na serwer modeli tego komputera:** w profilach `small` i `medium` zakomentuj linie `model`, `api_key_env`, `base_url_env` i odkomentuj linie pod nimi (razem 6 par linii). Po zmianie profil wygląda tak:

   ```yaml
   small:
     provider: openai_compatible
     # model: claude-haiku-5-5
     model: azure/genai4all/gpt-5-no-filter
     # api_key_env: LLM_API_KEY
     api_key_env: BAZOOKA_KEY
     # base_url_env: LLM_BASE_URL
     base_url_env: BAZOOKA_URL
     params: { max_tokens: 16000 }
   ```

2. **Wiedza:** jeśli baza wiedzy zespołu jest poza repozytorium, ustaw `paths.wiedza` na jej ścieżkę bezwzględną. Jeśli korzystasz z `wiedza/` w repozytorium, uzupełnij puste pliki tym, co zespół wie (np. `systemy/omni.md`, `systemy/crm_*.md`, frameworki), i dopisz nowe pliki do `wiedza/index.md` z jednym zdaniem, czego dotyczą.
3. **Technologie:** zostaw `technologies: [python]` (UiPath i NICE są jeszcze puste; włączenie ich zatrzyma program komunikatem „brak metody detect”).

## 4. Sprawdzenie modelu i testów

```powershell
python -m tests.probe_llm --profile small
python -m tests.probe_llm --profile medium
python -m pytest tests/unit
```

Oczekiwane: oba sprawdzenia modelu kończą się `OK`; testy `448 passed, 2 skipped` (testy nie łączą się z siecią).

Gdy `probe_llm` zgłasza błąd:
- **zmienna środowiskowa / brak klucza** - wróć do punktu 2.3;
- **błąd parametru** (np. serwer nie przyjmuje `max_tokens`) - program przekazuje `params` z profilu bez zmian, więc zmień nazwę albo wartość parametru w `params` według komunikatu serwera i powtórz;
- **odpowiedź ucięta** - zwiększ `max_tokens` w profilu;
- **brak połączenia** - sprawdź `BAZOOKA_URL` i sieć; ten sam adres działa w v1.

## 5. Przebieg na robocie docelowym

1. Program zapisuje wyniki w katalogu robota (`<robot>\decodagents_notes\`). Jeśli katalog robota jest tylko do odczytu albo jest oryginałem, którego nie wolno ruszać, skopiuj robota do katalogu roboczego i uruchamiaj na kopii.
2. Jeśli w katalogu robota są wyniki v1 (`decodagents_notes` z v1), program odmówi ich nadpisania - przenieś ten katalog w inne miejsce (to też materiał do porównania).
3. Uruchom:

   ```powershell
   python main.py C:\sciezka\do\robota
   ```

4. Zapisz linie `podsumowanie:` z końca wypisu (technologia i pliki, notatki, framework, wywołania i tokeny, miejsce wyników).

## 6. Porównanie z v1

Dla robota docelowego porównaj wyniki v2 z wynikami v1 (z tego samego robota) według punktów:

| # | Co sprawdzić | Gdzie |
|---|---|---|
| 1 | Każdy plik kodu, konfiguracji i uruchamiający ma notatkę; `Pokrycie` wymienia tylko sekrety i puste pliki (inaczej: powód braku notatki) | `index.md`, sekcja `Pokrycie`; linia `podsumowanie: notatki` |
| 2 | Notatka największego pliku: czy czynności, błędy i ustawienia są nie gorsze niż w v1 | `notatki/pliki/<plik>.md` wobec notatki v1 |
| 3 | Przebieg: etapy frameworka i kroki transakcji (albo kroki robota bez frameworka), błędy biznesowe i techniczne | `notatki/przebieg*.md` |
| 4 | Braki wiedzy wskazują rzeczy, których naprawdę nie ma w `wiedza/` | `notatki/braki_wiedzy.md` |
| 5 | Trzy losowe pytania kontrolne: miejsce `plik:linia` wskazuje w kodzie odpowiedź | `notatki/pytania_kontrolne.md` |
| 6 | Uwagi recenzji naniesione (brak dopisku „poprawka nie naniesiona”) | `notatki/uwagi_recenzji.md` |
| 7 | Czas, liczba wywołań i tokeny wobec v1 | linia `podsumowanie: wywołania modelu`; v1: `_robocze/zuzycie.md` |
| 8 | Test w kilocode: otwórz sam `decodagents_notes`, wklej `starting_prompt.md`, zadaj pytania z `pytania_kontrolne.md` i kilka przekrojowych (np. „jakie systemy i z jakimi dostępami”, „co się dzieje przy błędzie biznesowym”) | kilocode |

Na domowych robotach testowych v2 zużywa mniej wywołań i tokenów niż v1 i jest szybsza (`dev_log/raport_wykonania_fazy_G.md`, krok 34); na innym modelu liczby będą inne.

## 7. Co przekazać inżynierowi

- Linie `podsumowanie:` z przebiegu.
- Treść sekcji `Pokrycie` z `index.md`, jeśli nie jest „Brak.” albo zawiera coś poza sekretami i pustymi plikami.
- Przy błędzie: komunikat z ekranu i początek `notatki\_robocze\run_log.txt` (linie z `BŁĄD`).
- Ocenę punktów 1-8 z porównania (wystarczy: OK / gorzej niż v1 / uwaga).

## Znane ograniczenia

- Profil o małym limicie wyjścia może uciąć notatkę dużego pliku (błąd w `Pokrycie` z podpowiedzią o `max_tokens`); wtedy przypisz agentów notatek do profilu z większym limitem.
- Pliki danych w formatach configu (np. wynikowe `*.json`) dostają notatkę jako konfiguracja; jeśli to szum, dopisz ich katalog do `scan.ignore`.
