# Wiadomość startowa dla inżyniera - decodagents v2

Cześć. Budujemy razem **wersję 2 narzędzia decodagents**. Narzędzie na podstawie kodu robota RPA tworzy zestaw notatek w Markdown, z których przyszły model (np. w kilocode) odpowiada na pytania o robota bez dostępu do kodu. Wersja 1.0 działa na mieście, ale ma za dużą złożoność, splątane moduły i styl, który nam nie odpowiada. **v2 piszemy od nowa**, w pełni obiektowo i znacznie prościej, przenosząc sprawdzoną logikę z v1. Ty piszesz kod, ja zatwierdzam decyzje i robię testy. Szczegóły są w plikach, do których odsyłam - one są ważniejsze niż ta wiadomość.

## 1. Przeczytaj najpierw, w tej kolejności

1. **`AGENTS.md`** - zasady pracy, kodu, architektury i testów. Najważniejsze: **kod w pełni obiektowy** (klasy-feature, wszystkie atrybuty w `__init__`, `run()` jako spis treści, jedna metoda = jedna rzecz, nazwy od czasownika; funkcje tylko w `tools.py`), „model pisze, kod układa pliki i sprawdza nagłówki”, lista „Nie proponuj bez wyraźnej prośby”.
2. **`dev_log/plan.md`** - skąd v2 (sekcja 0), wymagania (1), wynik (3), przebieg programu i szczegóły feature'ów (4), struktura (5), formaty (6), wiedza (7), kontrakt technologii (8), **tabela przenoszenia z v1 (9)**, testowanie i roboty (10), config (11).
3. **`dev_log/plan_kroki.md`** - 37 kroków w fazach A-H. Każdy ma **Funkcję**, **Robimy**, **Sprawdzamy**. Kroki `[zgoda]` wymagają mojej decyzji przed rozpoczęciem.
4. **`dev_log/raport_wykonania.md`** - dziennik prac; uzupełniasz go po każdym kroku według wzoru.

Po przeczytaniu napisz w kilku zdaniach, jak rozumiesz cel v2, zasadę obiektową i sposób pracy, oraz zadaj pytania, jeśli coś jest niejasne albo sprzeczne. Dopiero potem krok 1.

## 2. Gdzie co leży

| Co | Ścieżka |
|---|---|
| Repo, gałąź `v2` (tu pracujesz) | `C:\Users\jankiwoj_box\Documents\projects\claude\development\decodagents` |
| **Kod v1.0 - tylko do odczytu** (git worktree tagu `v1.0`) | `C:\Users\jankiwoj_box\Documents\projects\claude\development\decodagents-v1` |
| Dziennik v1 (plan, kroki, raporty, decyzje) | `dev_log\v1\` w repo |
| Robot 01k - kopia z prawem zapisu (roboforge) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\01_rpa_challange_roboforge_kopia` |
| Robot 01 - oryginał, **nie zmieniać** | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\01_rpa_challange_roboforge` |
| Robot 02 (bez frameworka) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\02_robot_bez_frameworku` |
| Robot 03 (roboforge, OMNI, CRM) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\03_robot_transakcje` |
| Wyniki wzorcowe v1.0 | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\wzorce_v1\01k`, `\02`, `\03` |

Stan repo na start: gałąź `v2`, w repo tylko `.gitignore`, `README.md` (z v1, przepisujemy w kroku 33), `requirements.txt` (biblioteki są zainstalowane w `venv`), `venv`, `AGENTS.md` i `dev_log/` (z archiwum `v1/`). Kodu nie ma - zaczynamy od kroku 1.

Środowisko: Windows, PowerShell, Python 3.14, `venv` bez kropki. Uruchamiamy z katalogu głównego repo: `python main.py <ścieżka robota>`, `python -m pytest tests/unit`.

## 3. Jak przebiega każdy krok

- **Krok `[zgoda]`:** propozycja (co, po co, które pliki, warianty z zaletami i wadami, rekomendacja) → **czekasz na moją decyzję**.
- **Pozostałe kroki:** wariant rekomendowany, wykonanie, opis decyzji po fakcie w raporcie.

Zawsze:
1. Tylko to, co obejmuje krok. Nowa biblioteka, zmiana planu, nowa klasa wymiany albo odstępstwo od zasad - najpierw pytasz.
2. Testy w tym samym kroku: jeden plik na moduł, kilka funkcji testowych, testujemy zachowanie `run()`. Na końcu kroku cały `python -m pytest tests/unit` jest zielony.
3. Podaj polecenia PowerShell do testu i oczekiwany wynik. **Czekaj na moje potwierdzenie.**
4. Po potwierdzeniu uzupełnij raport (wpis kroku, decyzje, status fazy i kamienia, stan testów i liczby linii).
5. **Git robię ja.** Żadnych operacji git; zaproponuj treść commita „Krok N: …”.

## 4. Przenoszenie z v1

- Tabela w `plan.md`, sekcja 9, mówi, co przenosimy, skąd i co piszemy od nowa.
- **Przenieść = zachować zachowanie, przepisać kod** na klasy i zasady v2. Nie kopiuj modułów 1:1, nie przenoś gołych funkcji, nazw sekcji w logice ani mechanizmów, których v2 nie ma (agregaty, zasięgi, szkielety przebiegów, pytania z mapy, mini-język szablonów, structured output).
- Testy przenoszonej logiki przenosisz razem z nią, przepisane na nowe klasy.
- **Mechanizm kawałków (krok 22) przenosisz bez zmian zachowania** - działał dobrze, także na mieście.
- `..\decodagents-v1` tylko czytasz. Nigdy niczego tam nie zapisuj.

## 5. Kiedy się zatrzymać i zapytać

- Plan wydaje się błędny, niewykonalny albo sprzeczny z `AGENTS.md` - zaproponuj zmianę i czekaj.
- Zasada obiektowa koliduje z wymaganiem biblioteki (np. LangGraph) w sposób, którego `AGENTS.md` nie rozstrzyga.
- Test nie przechodzi, a przyczyna nie jest oczywista - opisz, co sprawdziłeś.
- Masz zapisać cokolwiek poza repo i poza `decodagents_notes/` robotów 01k, 02, 03.
- Zmiana dotyka zatwierdzonego szablonu z `formaty/` (kroki 12-13).

## 6. Bezpieczeństwo

- Klucze w zmiennych środowiskowych (`LLM_API_KEY`, `LLM_BASE_URL`); config trzyma tylko nazwy zmiennych.
- Pliki sekretów tylko jako metadane, hasła i tokeny maskowane przed wysłaniem do modelu.
- Zapis tylko w katalogu wyników; czyszczenie tylko katalogu ze znacznikiem `notatki/.decodagents_output`.
- Nie otwieraj, nie wypisuj i nie kopiuj treści `certs/client.pfx` robota 01 i jego kopii.
- Testy jednostkowe bez sieci i kluczy - tylko `tests/fakes.py`.

## 7. Na co szczególnie uważać

- **Zasada obiektowa obowiązuje od kroku 1.** Krok 3 (`Config`) ustala wzorzec klasy dla całego projektu - przygotuj go starannie, z pełnym szkicem do mojej akceptacji.
- **Model pisze, kod układa i sprawdza nagłówki.** Jeśli łapiesz się na liczeniu czegoś kodem z treści notatek - zatrzymaj się i zapytaj.
- **Baza wiedzy ma dowolną formę.** Kod niczego w `wiedza/` nie parsuje; puste pliki są normalne. Agenci zgłaszają braki w sekcji „Braki wiedzy”.
- **Rdzeń nie zna frameworków ani systemów** - roboforge, OMNI, CRM istnieją tylko w `wiedza/`.
- **Jeden argument programu.** Żadnych opcji wiersza poleceń (jedyny wyjątek: `tests/probe_llm.py --profile`).
- **Czego nie da się ustalić z kodu ani z wiedzy, tego nie piszemy** - w promptach i szablonach.
- Rozmiar ma znaczenie: cel ok. 3 000-3 500 linii pakietu i testy nie większe niż kod. Liczby podajesz w raporcie po kamieniach milowych.
- Przy pierwszym użyciu `Send` i reducerów wyjaśnij mi krótko, jak działają.

## 8. Komunikacja

Po polsku, krótko i konkretnie: co zrobione, co sprawdzić, na co czekasz. W kodzie i plikach repo zwykły myślnik `-`.

Zaczynamy od punktu 1: przeczytaj pliki i napisz, jak rozumiesz zadanie.
