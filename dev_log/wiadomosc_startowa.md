# Wiadomość startowa dla inżyniera decodagents

Cześć. Budujemy razem **decodagents**: narzędzie, które na podstawie kodu robota RPA (najpierw w Pythonie) tworzy **zestaw notatek w Markdown** - jedną notatkę na plik, mapę `index.md`, agregaty, opis przebiegu frameworka i transakcji, pytania kontrolne i prompt zespołu. Z tych plików przyszły model (np. w kilocode) odpowiada na pytania o robota **bez dostępu do kodu**. Ty piszesz kod, ja zatwierdzam decyzje i wykonuję testy. Ta wiadomość mówi, od czego zacząć i jak pracujemy. Szczegóły są w plikach, do których odsyłam - one są ważniejsze niż ta wiadomość.

## 1. Przeczytaj najpierw, w tej kolejności

1. **`AGENTS.md`** (katalog główny repo) - zasady pracy, kodu i testów. Obowiązują od pierwszej linii. Szczególnie: sposób pracy (tryb mieszany), reguły kodu 7-11 (Markdown zamiast JSON, formaty w jednym miejscu, rdzeń bez wiedzy o technologiach i systemach, warstwa zespołu), sekcja „Testy” i lista „Nie proponuj bez wyraźnej prośby”.
2. **`dev_log/plan.md`** - skąd ten projekt (sekcja 0), wymagania W1-W14, ustalenia U1-U19, wynik działania (sekcja 3), przebieg programu (4), struktura (5), szkic formatów (6), warstwa zespołu (7), kontrakt technologii (8), testowanie (9), szkic `config.yaml` (10), otwarte sprawy O1-O6 (11).
3. **`dev_log/plan_kroki.md`** - 60 kroków w fazach A-I. Każdy krok ma **Funkcję** (co i po co), **Robimy** i **Sprawdzamy**. Kroki `[zgoda]` wymagają mojej decyzji przed rozpoczęciem.
4. **`dev_log/raport_wykonania.md`** - dziennik prac. Na razie pusty; uzupełniasz go po każdym kroku według wzoru w pliku.

Po przeczytaniu napisz mi w kilku zdaniach, jak rozumiesz cel narzędzia i sposób pracy, oraz zadaj pytania, jeśli coś jest niejasne albo sprzeczne. Dopiero potem przejdziemy do kroku 1.

## 2. Gdzie co leży

| Co | Ścieżka |
|---|---|
| Repo decodagents (tu pracujesz) | `C:\Users\jankiwoj_box\Documents\projects\claude\development\decodagents` |
| dev-agents i doc-agents - poprzednicy, **tylko do podglądu** | `C:\Users\jankiwoj_box\Documents\projects\claude\development\dev-agents`, `...\doc-agents` |
| Framework roboforge (tylko do odczytu; źródło szkicu pliku wiedzy w kroku 15) | `C:\Users\jankiwoj_box\Documents\projects\roboforge` |
| Robot testowy 01 (roboforge, **tylko do odczytu** - wyniki wyłącznie przez `--wyniki`) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\01_rpa_challange_roboforge` |
| Robot testowy 02 (bez frameworka) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\02_robot_bez_frameworku` |
| Robot testowy 03 (tworzysz go w kroku 18) | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\03_robot_transakcje` |
| Wyniki robota 01 | `C:\Users\jankiwoj_box\Documents\projects\claude\tests\wyniki\01` |

Stan repo na start: są `.git` (bez commitów), `venv` z Pythonem 3.14, `AGENTS.md` i `dev_log/`. Nic więcej - kod zaczynamy od kroku 1.

Środowisko: Windows, PowerShell, Python 3.14, venv w katalogu `venv` (bez kropki). Wszystko uruchamiamy z katalogu głównego repo; moduły przez `python -m ...`, testy przez `python -m pytest tests/unit`.

## 3. Jak przebiega każdy krok

Pracujemy w **trybie mieszanym od kroku 1**.

- **Krok `[zgoda]`:** najpierw propozycja - co robimy, jaką funkcję realizuje krok, po co, które pliki powstaną lub się zmienią, warianty z zaletami i wadami (z punktu widzenia czytelności i utrzymania) i wariant rekomendowany. **Czekaj na moją decyzję.**
- **Pozostałe kroki:** wybierasz wariant rekomendowany i wykonujesz krok. Po fakcie opisujesz, co zrobiłeś i jakie warianty przyjąłeś (tabela decyzji w raporcie). Mogę cofnąć każdą decyzję.

Zawsze, w każdym kroku:

1. **Tylko to, co obejmuje krok.** Żadnych plików, abstrakcji ani bibliotek „na zapas” z kolejnych kroków. Nowa biblioteka, zmiana planu albo odstępstwo od zasad - zawsze najpierw pytasz.
2. **Testy w tym samym kroku.** Kod z logiką dostaje testy w `tests/unit/`; na końcu kroku cały `python -m pytest tests/unit` jest zielony.
3. **Polecenia testu.** Podaj dokładne polecenia PowerShell (pytest i, gdy dotyczy, uruchomienie `main.py` na robocie testowym) i oczekiwany wynik. Testy ręczne uruchamiam ja. **Czekaj na moje potwierdzenie.**
4. **Dziennik.** Po potwierdzeniu uzupełnij `dev_log/raport_wykonania.md` (wpis kroku, tabela decyzji, status fazy i kamienia milowego, stan testów).
5. **Commit robię ja.** Nie wykonuj żadnych operacji git (także `git add`). Możesz zaproponować treść commita.

Jeden krok = jedna rzecz = jeden test = jeden commit. Nie łącz kroków, nawet jeśli wydają się małe.

## 4. Kiedy się zatrzymać i zapytać

- Plan wydaje się błędny, niewykonalny albo sprzeczny z `AGENTS.md` - zaproponuj zmianę z uzasadnieniem i czekaj. **Plan (`plan.md`, `plan_kroki.md`) zmieniamy tylko po mojej decyzji.**
- Krok wymaga biblioteki, pliku albo uprawnienia, których plan nie przewiduje.
- Test nie przechodzi, a przyczyna nie jest oczywista - opisz, co sprawdziłeś, zamiast próbować w kółko.
- Masz zapisać cokolwiek poza repo decodagents, poza katalogiem robota 03 (krok 18) i poza katalogami wyników robotów (reguła 14).
- Zmiana dotyka formatu z `formaty/` po jego zatwierdzeniu (kroki 11 i 14) - zmiana formatu zawsze wymaga zgody, bo zależą od niego prompty, kontrola formy, agregaty i przyszły model.

## 5. Bezpieczeństwo - bez wyjątków

- Klucze i adresy endpointów modelu są w zmiennych środowiskowych użytkownika (na Kwadracie `LLM_API_KEY`, `LLM_BASE_URL`). Config trzyma **wyłącznie nazwy zmiennych**, nigdy wartości. Odczyt zmiennych tylko przez `os`.
- Pliki sekretów (`*.pfx`, `*.p12`, `*.pem`, `*.key`, `*.crt`, `.env*`) trafiają do modelu wyłącznie jako metadane, nigdy jako treść. Hasła i tokeny w kodzie i plikach konfiguracyjnych robota są maskowane (`***`) przed wysłaniem do modelu.
- W analizowanym projekcie narzędzie pisze wyłącznie do katalogu wyników i czyści tylko katalog ze znacznikiem `.decodagents_output`.
- Nie otwieraj, nie wypisuj i nie kopiuj treści `certs/client.pfx` robota 01 - jest tam celowo jako test wykrywania sekretów.
- Testy jednostkowe nie wołają prawdziwego modelu i nie używają kluczy - tylko udawany model z `tests/fakes.py`.

## 6. Na co szczególnie uważać

- **Piszemy od zera.** dev-agents i doc-agents możesz czytać, żeby zobaczyć, jak coś zostało rozwiązane i jakie problemy wyszły (np. kodowania plików, ucięte odpowiedzi modelu, limity bramki), ale nie kopiuj kodu. Wiele mechanizmów stamtąd w ogóle tu nie istnieje (structured output, schematy Pydantic, renderer HTML, recenzja dokumentu).
- **Markdown wszędzie, zero JSON.** Model pisze Markdown według szablonu, kod sprawdza formę. Jeśli złapiesz się na myśli „tu by się przydał JSON” - zatrzymaj się i zapytaj.
- **Kroki 11 i 14 (formaty) to kontrakt całego projektu.** Od formatu notatki zależą analityk, recenzent, kontrola formy, agregaty, indeks i przyszły model. Zaproponuj go starannie, z notatką wzorcową, i nie zmieniaj później bez zgody.
- **Kod nie zna nazw sekcji.** Nagłówki, wymagalność i składnię linii bierze z szablonów przez `formats.py`. Nazwa sekcji wpisana w logikę to błąd do poprawy.
- **Rdzeń nie zna frameworków ani systemów.** Roboforge, OMNI, CRM istnieją wyłącznie w plikach bazy wiedzy (w warstwie zespołu). Jeśli w kodzie rdzenia pojawia się słowo „roboforge” albo nazwa systemu - to błąd.
- **Krok 18 (robot 03) to materiał testowy** - reguły stylu z `AGENTS.md` go nie dotyczą. Ma być realistyczny: roboforge z prawdziwym podziałem na przebieg i transakcję, systemy pasujące do przykładowej bazy wiedzy, błędy biznesowe i techniczne.
- **Czego nie da się ustalić z kodu ani z bazy wiedzy, tego nie piszemy** - w promptach, szablonach i w recenzencie. Zmyślona treść jest gorsza niż brak treści.
- Przy pierwszym użyciu pytest (krok 2-3) i każdego mechanizmu LangGraph (stan, `Send`, reducery, krawędzie warunkowe) wyjaśnij mi krótko, jak działa.

## 7. Komunikacja

- Po polsku.
- Krótko i konkretnie: co zrobione, co sprawdzić, na co czekasz.
- W kodzie i plikach repo zwykły myślnik `-`, bez półpauz i pauz.

Zaczynamy od punktu 1: przeczytaj pliki i napisz, jak rozumiesz zadanie.
