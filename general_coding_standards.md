# Ogólne standardy kodowania

> Dokument zespołu, wspólny dla wszystkich projektów. Opisuje, **jak myślimy o kodzie** (zasady logiczne i obiektowe) i **jak go zapisujemy** (styl, komentarze, docstringi, testy). Przykłady są w Pythonie, ale zasady logiczne obowiązują w każdym języku.
> Projekt może te zasady **rozszerzyć** w swoim `AGENTS.md` (zasady specyficzne dla projektu: struktura katalogów, biblioteki, budżety rozmiaru), ale **nie osłabia ich** bez zgody zespołu. Przy rozbieżności w danym projekcie obowiązuje jego `AGENTS.md`, a rozbieżność zgłaszamy, żeby ją rozstrzygnąć tutaj.
> Dokument jest żywy: rozwijamy go razem z zespołem i z modelami AI, które piszą z nami kod (sekcja 15).

Spis treści: 1 Zasady nadrzędne · 2 Kod obiektowy · 3 Moduły i ich zależności · 4 Układ pliku · 5 Definicje funkcji i metod · 6 Nazwy · 7 Słowniki i literały · 8 Bloki logiczne i komentarze · 9 Docstringi · 10 Błędy · 11 Konfiguracja, sekrety, pliki · 12 Testy · 13 Rozmiar kodu · 14 Dokumentacja i punkty rozszerzeń · 15 Praca z modelem AI i rozwój tego dokumentu · 16 Lista kontrolna · Historia ustaleń

---

## 1. Zasady nadrzędne

Te zasady rozstrzygają wątpliwości, gdy szczegółowe reguły niczego nie mówią.

1. **Prostota zamiast formalizmów.** Piszemy konstrukcje, które zrozumie każdy programista znający język, bez znajomości naszego projektu. Sprawdzenia robimy zwykłym kodem (`if`, czytelny komunikat), bez bibliotek do walidacji, metaklas, dekoratorów z logiką i sprytnych skrótów. Formalizm dopuszczamy tylko tam, gdzie bez niego grozi wyciek sekretu, utrata danych albo kosztowny, trudny do wykrycia błąd - i wtedy go proponujemy z uzasadnieniem.
2. **Liniowość.** Kod czyta się z góry na dół, w kolejności, w jakiej się wykonuje. Przebieg programu jest widoczny w jednym miejscu (metoda „spis treści”, sekcja 2), bez ukrytych skoków: bez wywołań zwrotnych tam, gdzie wystarczy zwykłe wywołanie, bez rejestrów i automatycznego wykrywania „magicznych” nazw, bez sterowania przebiegiem przez wyjątki. Jeśli przebieg się rozgałęzia, rozgałęzienie jest jednym, nazwanym miejscem, a nie rozsiane po kodzie.
3. **Jedna odpowiedzialność (single responsibility).** Moduł odpowiada za jeden obszar, klasa za jeden przebieg albo jedną usługę, metoda robi jedną rzecz. Test: odpowiedzialność da się opisać jednym zdaniem bez „i” łączącego dwie niezależne sprawy. Gdy opis wymaga „oraz”, dzielimy.
4. **Niezależność modułów.** Moduł wie o innych modułach tak mało, jak się da: zna ich klasy wymiany danych i metody publiczne, nigdy ich stanu wewnętrznego. Rdzeń programu nie zna szczegółów rzeczy wymiennych (języka, dostawcy, formatu) - te siedzą w osobnych, wymiennych klasach za kontraktem (sekcja 3.4).
5. **Oddzielenie stanu od pomocników.** Kod, który ma stan albo kroki albo zna pojęcia projektu, jest klasą w swoim module. Funkcje bez stanu i bez wiedzy o projekcie (odczyt pliku z rozpoznaniem kodowania, numerowanie linii) siedzą osobno, w module pomocniczym. Nigdy nie mieszamy obu w jednym miejscu.
6. **Tekst i konfiguracja przed kodem.** Zanim dopiszesz logikę, sprawdź, czy tej samej rzeczy nie da się osiągnąć wartością w configu, szablonem albo instrukcją dla modelu. Tekst jest tańszy w utrzymaniu niż kod, a zmienia go także osoba, która nie programuje.
7. **Bez kodu na zapas.** Nie piszemy plików, abstrakcji, parametrów ani zależności „na przyszłość”. Miejsce na przyszłą rozbudowę zostawiamy przez czytelny kontrakt i opis, a nie przez gotowy, nieużywany kod.
8. **Jawność zamiast domysłów.** Program nie zgaduje: brak danych zgłasza wprost, zły parametr zatrzymuje go czytelnym komunikatem zanim zacznie kosztowną pracę. Czego nie da się ustalić z danych, tego nie wymyślamy - zmyślona treść jest gorsza niż brak treści.
9. **Czytelność dla następnej osoby.** Kod piszemy dla utrzymaniowca, który zobaczy go pierwszy raz za rok. Dłuższa nazwa, dodatkowa zmienna z opisową nazwą albo komentarz nad blokiem są lepsze niż krótki, sprytny zapis.

## 2. Kod obiektowy

Zasada nadrzędna dla kodu z logiką: **każdy przebieg jest klasą, która go reprezentuje** (klasa-feature). Dotyczy całego programu (klasa przebiegu zamiast funkcji `main()`), wczytania konfiguracji, skanowania, każdego agenta, zapisu wyników, logu.

1. **Wszystkie atrybuty są zdefiniowane w `__init__`.** Wartości z zewnątrz przypisujemy od razu, wartości powstające w trakcie przebiegu dostają `None`, pustą listę albo pusty słownik. Czytając `__init__`, widać cały stan obiektu. Atrybuty grupujemy (np. „dane wejściowe”, „wyniki kroków”) i każdą grupę opisujemy komentarzem.
2. **`__init__` nie wykonuje operacji wejścia-wyjścia.** Nie czyta plików, nie łączy się z siecią, nie woła modelu. Tworzenie obiektu jest tanie i bezpieczne; praca zaczyna się w `run()`.
3. **`run()` jest spisem treści klasy.** Woła po kolei metody prywatne i nie zawiera szczegółów - czytając samo `run()`, widać cały przebieg w kilku linijkach. Wynik przebiegu jest wartością zwracaną przez `run()` (zwykle klasą wymiany danych).
4. **Jedyną metodą publiczną klasy-feature jest `run()`.** Pozostałe metody mają nazwę z podłogą. Wyjątki: klasy usługowe używane przez wiele klas-feature (klient modelu, szablon, log, katalog wyników) i klasy kontraktu (sekcja 3.4) - mają kilka metod publicznych, z których każda robi jedną rzecz.
5. **Metody odwołują się do stanu przez `self`.** Nie przekazujemy między metodami tej samej klasy wartości, które są atrybutami. Metoda prywatna czyta potrzebne atrybuty i wypełnia swoje; docstring mówi które (sekcja 9).
6. **Jedna metoda robi jedną rzecz**, a jej nazwa zaczyna się od czasownika i mówi co: `_read_code`, `_select_knowledge`, `_write_note`, `_check_line_references`, `_save_note`.
7. **Atrybutów obiektu nie czytamy z zewnątrz przed zakończeniem `run()`.** Inna klasa dostaje wynik `run()`, a nie zagląda do środka.
8. **Klasy z samymi danymi tylko jako klasy wymiany.** Między klasami-feature przepływa kilka małych klas danych (np. `@dataclass`) zebranych w jednym module. To jedyne, co jedna klasa-feature wie o drugiej. Nie przekazujemy całych obiektów feature'ów. Nowa klasa wymiany to decyzja projektowa i wymaga zgody.
9. **Równoległość:** przy przetwarzaniu wielu elementów naraz każdy element dostaje własny obiekt klasy-feature. Obiektów ze stanem nie współdzielimy między wątkami ani gałęziami.
10. **Warstwa orkiestracji jest cienka.** Węzeł grafu, handler zdarzenia albo endpoint tworzy obiekt klasy-feature, woła `run()` i przekazuje wynik dalej. Logika nie siedzi w węźle.
11. **Układ klasy:** `__init__`, potem `run()` w ramce z linii-komentarzy (żeby wyróżniało się w pliku), potem metody prywatne **w kolejności ich wywołania w `run()`** (metoda pomocnicza stoi zaraz po metodzie, która ją woła), na końcu sprawdzenia używane przez wiele metod.

```python
class FileNote:
    """Notatka jednego pliku robota: analiza, recenzja, poprawka, kontrola linii i zapis.

    Po co: notatka pliku to podstawowy produkt narzędzia - z notatek przyszły model odpowiada na pytania o robota.
    """

    def __init__(
        self,
        context: _context.RunContext,
        source_file: _model.SourceFile,
    ) -> None:
        # Dane wejściowe
        self.context = context
        self.source_file = source_file

        # Wyniki kolejnych kroków (wypełnia run())
        self.code_text = None
        self.note_text = None
        self.problems_lst = []

    # ------------------------------------------------------------------
    # Punkt wejścia: spis treści klasy
    # ------------------------------------------------------------------

    def run(
        self,
    ) -> _model.NoteResult:
        """Tworzy notatkę pliku: czyta kod, pisze notatkę, recenzuje ją, sprawdza linie i zapisuje; zwraca wynik."""
        self._read_code()
        self._write_note()
        self._review_note()
        self._check_line_references()
        self._save_note()

        note_result = self._build_result()
        return note_result

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody w kolejności ich wywołania w run()
    # ------------------------------------------------------------------
```

## 3. Moduły i ich zależności

1. **Jeden moduł - jeden obszar.** Moduł zawiera klasę-feature (albo klasę usługową) i to, czego tylko ona potrzebuje (np. własny wyjątek). Moduł z kilkoma niezależnymi klasami dzielimy.
2. **Moduł pomocniczy (`tools.py`) jest jedynym miejscem na funkcje.** Są tam tylko funkcje bezstanowe, bez wiedzy o projekcie, każda do kilkunastu linii. Coś, co ma stan, kroki albo zna pojęcia projektu, jest klasą w swoim module.
3. **Kierunek zależności jest jeden:** orkiestracja zna klasy-feature, klasy-feature znają klasy usługowe, klasy wymiany i moduł pomocniczy; nigdy odwrotnie. Moduł pomocniczy i klasy wymiany nie importują niczego z projektu poza sobą nawzajem. Cykliczne importy są błędem projektu, a nie problemem do obejścia.
4. **Rzeczy wymienne za kontraktem.** Gdy coś ma kilka wariantów (język analizowanego kodu, dostawca modelu, format pliku), rdzeń zna tylko klasę bazową z kontraktem, a każdy wariant to jedna klasa w osobnym pliku, włączana wpisem w configu. Klasa bazowa: metody wymagane zgłaszają `NotImplementedError` z nazwą klasy i metody, metody opcjonalne mają rozsądne zachowanie domyślne („brak danych”). Nowy wariant nie wymaga zmian w rdzeniu - to sprawdzamy testem z przykładową implementacją.
5. **Jedno miejsce na każdą wiedzę.** Biblioteka zewnętrzna do danej rzeczy (np. klient modeli) jest importowana tylko w jednym module; nazwa sekcji szablonu, której używa kod, jest stałą w jednej klasie; reguła biznesowa ma jedno miejsce. Zmiana wymaga wtedy zmiany w jednym pliku.

## 4. Układ pliku

1. **Docstring modułu** na górze: co moduł robi, **dlaczego istnieje** (jaki problem rozwiązuje) i jaka jest jego rola w warstwie (np. „rdzeń, używany przez agentów”). Bez listy konkretnych wywołujących plików i funkcji - taka lista starzeje się przy każdej refaktoryzacji.
2. **Plik podzielony na sekcje** komentarzami-nagłówkami: `# --- Odczyt ---`, `# --- Wywołanie modelu ---`, `# --- Zapis ---`, w kolejności od podstaw (wyjątki, klasy wymiany) do punktu wejścia.
3. **Podłoga = „nie jest częścią interfejsu”.** Funkcje, klasy, metody i stałe używane tylko wewnątrz modułu albo klasy mają nazwę zaczynającą się od `_`. Gdy rzecz z podłogą okazuje się potrzebna gdzie indziej, usuwamy podłogę - to świadoma zmiana interfejsu, nie obejście reguły.
4. **Moduły własnego projektu importujemy w całości, z aliasem z podłogą**, i wołamy przez nazwę modułu: `import projekt.tools as _tools`, potem `_tools.read_text_safe(file_path)`. Nie importujemy pojedynczych nazw z modułów projektu. Adnotacje typów też przez alias (`_model.SourceFile`). Biblioteki standardowe i zewnętrzne importujemy normalnie. Każde wywołanie mówi, skąd pochodzi, i nie ma kolizji nazw.
5. **Stałe:** stała używana tylko przez jedną metodę jest zmienną lokalną tej metody. Stała współdzielona przez klasę jest atrybutem klasy z komentarzem nad nią. Stałych modułu używamy tylko wtedy, gdy korzysta z nich kilka klas.
6. **Moduły uruchamiamy przez `python -m pakiet.modul`** z katalogu głównego repozytorium; pakietu nie instalujemy, jeśli projekt nie ustala inaczej.
7. **Ścieżki przez `os.path`**, jako `str`, bez `pathlib`; zmienne środowiskowe przez `os`.

## 5. Definicje funkcji i metod

1. **Każdy parametr definicji w osobnej linii**, także gdy jest jeden i także `self` / `cls`. Po każdym parametrze przecinek (także po ostatnim), nawias zamykający z typem wyniku w osobnej linii. Metoda bez parametrów poza `self` też: `self,` w osobnej linii. Zwykła funkcja bez parametrów może zostać w jednej linii. Dotyczy tylko **definicji** - wywołania piszemy normalnie.

   ```python
   def number_lines(
       text_to_number: str,
       first_line_number: int = 1,
   ) -> str:
   ```

2. **Adnotacje typów** przy każdym parametrze i wyniku.
3. **Wynik przed `return` przypisany do zmiennej o opisowej nazwie** (`numbered_text = ...`, potem `return numbered_text`). Wyjątek: zwracanie parametru bez zmiany.
4. **Funkcja i metoda są krótkie.** Gdy metoda przestaje się mieścić na ekranie albo ma więcej niż kilka bloków, wydzielamy z niej metody pomocnicze (stoją zaraz po niej).

## 6. Nazwy

1. **Kod po angielsku** (moduły, klasy, metody, zmienne, atrybuty). Docstringi, komentarze, komunikaty dla użytkownika, dane, szablony i prompty w języku zespołu (u nas po polsku), chyba że projekt ustala inaczej.
2. **Wszystkie nazwy są deskryptywne**, nawet jeśli wychodzą dłuższe: atrybuty, parametry, zmienne, zmienne w pętlach, wyrażeniach listowych i lambdach, stałe i funkcje testowe. Dobre: `config_content_dic`, `profile_name`, `required_keys_lst`, `file_bytes`, `line_text`.
3. **Zabronione nazwy ogólne i jednoliterowe:** `data`, `value`, `item`, `text`, `path`, `name`, `key`, `line`, `result`, `tmp`, `x`, `d`, `n`, `i`. Zawsze mówimy, czego dotyczą (`checked_value`, `config_path`, `role_name`, `text_to_mask`). Wyjątki: nazwy narzucone przez bibliotekę (`self`, `tmp_path`, `monkeypatch`).
4. **Sufiksy typów kolekcji:** słownik ma na końcu nazwy `_dic`, lista `_lst` (także atrybuty i stałe: `self.llm_profiles_dic`, `SECTION_BUILDERS_DIC`). Wartość, której typ jest jeszcze nieznany (świeżo wczytana z pliku, przed sprawdzeniem), sufiksu nie dostaje; dostaje go zmienna po sprawdzeniu.
5. **Nazwa metody zaczyna się od czasownika** i mówi, co metoda robi; nazwa klasy jest rzeczownikiem i mówi, co klasa reprezentuje (`ProjectScanner`, `NoteResult`).
6. **W kodzie i plikach repozytorium zwykły myślnik `-`**, bez półpauz i pauz. Pliki w UTF-8, bez spacji na końcach linii.

## 7. Słowniki i literały

1. **Każde pobranie wartości ze słownika po kluczu jest osobnym przypisaniem** do zmiennej o opisowej nazwie (`<słownik>_<klucz>`); dopiero tej zmiennej używamy dalej. Nie piszemy `funkcja(slownik["klucz"])` ani `slownik["a"]["b"]`. Wyjątki: zapis do słownika, pętla po `.items()`, tabele przypadków w testach.

   ```python
   # Dobrze
   llm_section_agents = llm_section_dic["agents"]
   agents_section_dic = self._check_mapping(llm_section_agents, "llm.agents")

   # Źle
   agents_section_dic = self._check_mapping(llm_section_dic["agents"], "llm.agents")
   ```

2. **Listy, krotki i słowniki nie wchodzą do wywołania jako literały.** Najpierw zapisujemy je w zmiennej lokalnej o opisowej nazwie w linii nad wywołaniem. Dotyczy też pustej listy (nazwa mówi, czemu jest pusta, np. `no_optional_keys_lst`) i listy w nagłówku pętli `for`. Pojedynczy napis może zostać w wywołaniu. Wyjątek: tabele przypadków w testach parametryzowanych.

   ```python
   required_llm_keys_lst = ["profiles", "agents", "max_concurrency"]
   no_optional_keys_lst = []
   self._check_keys(llm_section_dic, required_llm_keys_lst, no_optional_keys_lst, "llm")
   ```

3. **Dane sterujące jako tabela.** Gdy kod wybiera zachowanie według nazwy (sekcja szablonu → metoda, rodzaj przebiegu → szablon), mapowanie jest jednym słownikiem-stałą klasy, a nie łańcuchem `if/elif`. Nowy przypadek to nowy wiersz tabeli.

## 8. Bloki logiczne i komentarze

1. **Kod w metodzie dzielimy na bloki logiczne.** Blok to grupa instrukcji robiących jedną rzecz. Zmienne przygotowane pod wywołanie (listy kluczy, pobrane wartości) i samo wywołanie, które z nich korzysta, należą do jednego bloku. `return` zostaje w bloku, który buduje zwracany wynik.
2. **Bloki oddziela jedna pusta linia.** W pustych liniach nie zostawiamy spacji.
3. **Nad każdym blokiem komentarz, który mówi rzeczowo, co blok robi** - czego efektem jest, a nie jak jest zapisany. Dobrze: „Sprawdzenie, czy `chunk_lines` jest liczbą całkowitą co najmniej 20.” Źle: „wywołanie `_check_int`”. Komentarz opisuje cały blok, także gdy ten zaczyna się od przypisań.
4. **Bloki z wcięciem** (`if`, `for`, `while`, `with`, `try`) są takimi samymi blokami: przed nimi pusta linia i komentarz, **po nich zawsze jedna pusta linia** (także przed `return`). Dotyczy też bloków zagnieżdżonych. Pierwszy blok metody może stać zaraz po docstringu. Jednolinijkowe ciało pętli nie potrzebuje własnego komentarza, jeśli opisuje je komentarz nad pętlą.
5. **Reguła dotyczy też grup atrybutów w `__init__`** (osobne grupy z krótkim opisem) **i testów** (przygotowanie, wykonanie i sprawdzenie to osobne bloki z komentarzami).
6. **Komentarz mówi „co” i „dlaczego”, nigdy nie powtarza kodu.** Nieoczywistą decyzję (np. „bierzemy pierwszą klasę, bo plik może importować klasę bazową”) opisujemy w komentarzu nad blokiem albo w akapicie `Uwaga:` docstringu.
7. **Bez zakomentowanego kodu.** Historia jest w systemie kontroli wersji.

## 9. Docstringi

1. **Każdy moduł, klasa, metoda i funkcja ma docstring.** Docstringi opisują **konkretnie**, pełnymi zdaniami, co jest sprawdzane albo robione. Puste ogólniki („sprawdza”, „obsługuje”, „przetwarza”) bez dopowiedzenia czego są zabronione. Dobrze: „Sprawdza, czy klucz `wiedza` jest zapisany w sekcji `paths`”, „Sprawdza, czy wartość `max_concurrency` jest liczbą całkowitą co najmniej 1”. **Nie oszczędzamy miejsca w docstringach.**
2. **Moduł:** co robi, dlaczego istnieje, rola w warstwie (sekcja 4.1).
3. **Klasa i metoda publiczna:** pierwszy akapit - CO robi (zrozumiały bez powtarzania nazwy); akapit **`Po co:`** - jaką rolę pełni i jaki problem rozwiązuje; opcjonalnie akapit **`Uwaga:`** - niuans, który może zmylić utrzymaniowca (np. „zwraca pustą listę zamiast rzucać wyjątek przy błędzie składni”). Stały znacznik `Uwaga:` pozwala znaleźć wszystkie pułapki jednym wyszukiwaniem.
4. **Metoda z podłogą:** pełnymi zdaniami co robi i jakie błędy zgłasza, plus **atrybuty, które wypełnia i z których korzysta**: `Wypełnia: ...`, `Czyta: ...`, `Zmienia: ...`.
5. **Nie piszemy w docstringach, gdzie coś jest wołane** - ta informacja się starzeje. Nie odwołujemy się też do numerów reguł z dokumentów (numeracja się zmienia), tylko do nazwy reguły albo sekcji.
6. **Punkty rozszerzeń mają instrukcję dla obcego dewelopera.** Metoda, którą ktoś spoza zespołu będzie implementował (kontrakt, sekcja 3.4), ma w docstringu akapit **`Jak zaimplementować:`** - pełnymi zdaniami, krok po kroku, co dokładnie napisać, co zwrócić, jak zachować się przy złych danych i czego nie robić. Piszemy tak, jakby czytelnik nie znał projektu.

## 10. Błędy

1. **Błąd użytkownika lub ustawień** (zła ścieżka, zły config, brakujący plik) zatrzymuje program **na starcie**, zanim zacznie kosztowną albo nieodwracalną pracę, jedną czytelną linią komunikatu: co jest źle, gdzie i co z tym zrobić. Bez tracebacku na ekranie; pełny traceback idzie do logu.
2. **Własne wyjątki** mają klasę z nazwą obszaru (`ConfigError`, `OutputError`) zdefiniowaną w module, który je zgłasza. Komunikat zawiera wartość, która jest zła, i miejsce (np. klucz configu).
3. **Awaria jednego elementu nie przerywa całości**, gdy elementy są niezależne (np. jeden plik z wielu): błąd trafia do logu i do wyniku elementu, przebieg idzie dalej, a podsumowanie mówi, co się nie udało.
4. **Nie łapiemy wyjątków po to, żeby je ukryć.** `except` jest wąski (konkretne klasy wyjątków), a obsługa coś robi: zamienia błąd na czytelny komunikat, zapisuje go albo zwraca „brak danych” zgodnie z kontraktem. Przerwanie przez użytkownika (Ctrl+C) zawsze przechodzi.
5. **Obce dane są niepewne.** Plik od użytkownika albo z analizowanego projektu może mieć dowolne kodowanie i zły format; czytamy go przez jedną odporną funkcję pomocniczą, a zły plik daje pusty wynik z informacją, a nie awarię programu.

## 11. Konfiguracja, sekrety, pliki

1. **Jeden plik konfiguracyjny** projektu. Zmiana środowiska (inny serwer, inny model) to zmiana wartości w nim, a nie w kodzie.
2. **Config trzyma nazwy zmiennych środowiskowych, nigdy wartości kluczy.** Sekretów nie ma w repozytorium ani w logach. Dane wrażliwe maskujemy, zanim opuszczą proces (np. zanim trafią do modelu).
3. **Walidujemy tylko to, co psuje przebieg** (brakujący klucz, nieistniejąca ścieżka, odwołanie do nieistniejącego profilu). Nie sprawdzamy typu każdej wartości „na wszelki wypadek”.
4. **Zapis tylko tam, gdzie wolno.** Program zapisuje wyłącznie we własnym katalogu wyników, oznaczonym znacznikiem; katalogu bez znacznika nie czyści. Ścieżki budowane z danych sprawdzamy, czy nie wychodzą poza katalog.
5. **Zależności:** tylko bezpośrednie, w jednym pliku (`requirements.txt`). Nowa biblioteka wymaga zgody i uzasadnienia, że bez niej byłoby gorzej.

## 12. Testy

1. **pytest w prostej formie:** funkcje `test_*`, `assert`, `tmp_path`, `@pytest.mark.parametrize`, `monkeypatch`. Bez klas testowych, rozbudowanego `conftest.py`, bibliotek do mockowania i pluginów.
2. **Jeden plik testów na jeden moduł** (`tests/unit/test_<moduł>.py`), w środku kilka krótkich funkcji, nie jedna długa.
3. **Testujemy zachowanie, nie implementację:** wynik `run()` klasy-feature i metod publicznych klas usługowych, a nie każdą metodę prywatną.
4. **Bez sieci i kluczy.** Zewnętrzne usługi (model, API) udaje atrapa w kodzie testów. Prawdziwe usługi tylko w osobnych narzędziach diagnostycznych i w ręcznych przebiegach.
5. **Dane testowe** w `tmp_path` albo w małych projektach przykładowych w repozytorium.
6. **Testy stosują te same reguły stylu** (nazwy, sufiksy, bloki z komentarzami: przygotowanie, wykonanie, sprawdzenie) i mają docstring mówiący konkretnie, co sprawdzają.
7. **Każda zmiana logiki dodaje albo zmienia testy w tym samym kroku**, a cały zestaw przechodzi po każdym kroku.
8. **Test sprawdzamy, psując kod.** Po napisaniu testu celowo psujemy sprawdzany fragment kodu (mutacja) i upewniamy się, że test pada; potem przywracamy kod.
9. **Wspólne pomocniki testów** (tworzenie plików projektu, atrapa modelu, przechwycenie wypisanych linii) są w jednym module pomocniczym testów, a nie kopiowane między plikami.
10. **Przykład w dokumentacji jest testem.** Kod pokazany w instrukcji dla deweloperów (np. przykładowa implementacja kontraktu) jest uruchamiany w teście, żeby dokumentacja nie rozjechała się z kodem.
11. **Cel orientacyjny: testy nie większe niż kod.** Gdy testy wyraźnie rosną ponad kod, szukamy duplikacji w testach, a nie usuwamy sprawdzeń.

## 13. Rozmiar kodu

1. **Mierzymy logikę, nie linie pliku.** Logika to linie, które coś robią: bez pustych linii, komentarzy, docstringów i dalszych linii sygnatury. Długie docstringi i komentarze są pożądane i nie mogą „kosztować”.
2. **Cel rozmiaru całości i budżet na moduł** ustala projekt w swoim planie. Moduł może przekroczyć budżet o niewielki, ustalony próg bez pytania (z uzasadnieniem w raporcie); większe przekroczenie albo przekroczenie celu całości wymaga zgody.
3. **Przed dopisaniem kodu wskazujemy, gdzie oszczędzamy**, gdy zapasu jest mało: usunięcie duplikatu, tabela zamiast `if/elif`, wspólna metoda zamiast dwóch podobnych, instrukcja w szablonie zamiast logiki.
4. **Oszczędność nie kosztem czytelności.** Nie skracamy kodu przez sklejanie instrukcji, jednoliterowe nazwy ani usuwanie komentarzy.

## 14. Dokumentacja i punkty rozszerzeń

1. **README projektu** pozwala nowej osobie uruchomić narzędzie od zera bez czytania kodu: po co, instalacja, zmienne środowiskowe, pierwsze sprawdzenie, uruchomienie, co powstaje, ustawienia, testy, gdzie szukać dalej.
2. **Każdy punkt rozszerzenia ma przepis** (osobny `README.md` przy kodzie kontraktu): co dokładnie napisać i w którym pliku, kontrakt w tabeli, wymagania, kroki od pierwszego pliku do sprawdzenia na prawdziwych danych, działający przykład (sprawdzany testem, sekcja 12.10).
3. **Klasa czekająca na implementację** przez innego dewelopera ma w docstringu modułu kroki do wykonania, a w docstringu klasy gotowy szkielet metod z akapitami `Jak zaimplementować:`; sam kod działa bez implementacji (czytelny błąd „brak metody” przy próbie użycia).
4. **Szablony i pliki tekstowe czytane przez kod** mają na górze komentarz dla dewelopera: kto plik pisze, kto czyta, co wolno zmienić bez zmiany kodu, a co wymaga zmiany kodu.
5. **Dziennik decyzji:** decyzje projektowe (wybrany wariant, odrzucone warianty, kto zdecydował) zapisujemy w dzienniku projektu, a nie tylko w rozmowie.

## 15. Praca z modelem AI i rozwój tego dokumentu

Zasady dla modelu AI, który pisze kod razem z zespołem (asystent w IDE, agent kodujący):

1. **Przeczytaj ten dokument i `AGENTS.md` projektu przed pierwszą zmianą.** Stosuj je także do kodu, który tylko poprawiasz.
2. **Jeden krok = jedna rzecz = testy = jeden commit.** Nie przechodź dalej, dopóki testy bieżącego kroku nie przechodzą.
3. **Decyzje są deweloperów.** Zmiana planu, nowa biblioteka, nowa klasa wymiany, odstępstwo od tych zasad albo przekroczenie celu rozmiaru wymaga zgody. Gdy coś da się zrobić na kilka sposobów, przedstaw warianty z zaletami i wadami i wskaż rekomendowany. Nie zmieniaj kierunku po cichu.
4. **Po kroku podaj dokładne polecenia** do sprawdzenia (testy, uruchomienie) i oczekiwany wynik, a decyzje podjęte samodzielnie opisz po fakcie.
5. **Nie wykonuj nieodwracalnych operacji** (system kontroli wersji, usuwanie plików, operacje na danych produkcyjnych), jeśli projekt nie mówi, że wolno.
6. **Dopisywanie nowych zasad do tego dokumentu - tylko za zgodą dewelopera.** Gdy zauważysz, że deweloper wprowadza zasadę niejawnie - poprawia Twój kod zawsze w ten sam sposób, prosi o tę samą zmianę drugi raz, przepisuje nazwy, komentarze albo układ według wzoru, którego tu nie ma - **zaproponuj dopisanie tej zasady** do tego dokumentu: podaj jej treść, sekcję, do której pasuje, i przykład (dobrze / źle). Dopisz ją dopiero po zgodzie, razem z wierszem w tabeli „Historia ustaleń” (data, ustalenie, projekt, z którego pochodzi). Zasadę dotyczącą tylko jednego projektu proponuj do jego `AGENTS.md`, a nie tutaj. Nigdy nie dopisuj ani nie zmieniaj zasad bez zgody i nie traktuj własnych przyzwyczajeń jako zasad zespołu.
7. **Zasady nie są martwe.** Gdy zasada w praktyce przeszkadza (np. wymusza kod mniej czytelny), zgłoś to z przykładem; zespół zdecyduje, czy ją zmienić.

## 16. Lista kontrolna przed oddaniem kroku

- [ ] Logika w klasie-feature: atrybuty w `__init__` (bez I/O), `run()` jako spis treści w ramce, metody prywatne w kolejności wywołań, jedna rzecz na metodę.
- [ ] Funkcje tylko w module pomocniczym i tylko bezstanowe; zależności w jednym kierunku; wymienne części za kontraktem.
- [ ] Docstringi modułu, klas i metod konkretne, pełnymi zdaniami, z `Po co:` / `Uwaga:` / `Wypełnia:` / `Czyta:`, a przy punktach rozszerzeń z `Jak zaimplementować:`.
- [ ] Każdy parametr definicji w osobnej linii, przecinek na końcu, `) -> typ:` w osobnej linii.
- [ ] Nazwy deskryptywne, bez ogólnych i jednoliterowych; kolekcje z `_dic` / `_lst`.
- [ ] Brak pobrań ze słownika wewnątrz wyrażeń; brak literałów kolekcji w wywołaniach.
- [ ] Bloki logiczne oddzielone pustą linią, każdy z rzeczowym komentarzem; pod blokami z wcięciem pusta linia.
- [ ] Wynik przed `return` w zmiennej o opisowej nazwie.
- [ ] Błędy użytkownika zatrzymują program na starcie czytelnym komunikatem; `except` wąskie.
- [ ] Testy w tym samym kroku, w tym samym stylu, sprawdzone mutacją; cały zestaw przechodzi.
- [ ] Rozmiar logiki w budżecie; przekroczenie opisane albo uzgodnione.
- [ ] Brak spacji na końcach linii, zwykłe myślniki, UTF-8, brak zakomentowanego kodu.
- [ ] Nowe zasady zauważone w poprawkach dewelopera zaproponowane do tego dokumentu (sekcja 15.6).

## Historia ustaleń

| Data | Ustalenie | Skąd |
|---|---|---|
| 2026-11-24 | Docstring modułu („dlaczego istnieje”, bez listy wywołujących), `Po co:` / `Uwaga:`, podłoga jako „nie część interfejsu”, import modułów projektu z aliasem, parametr w osobnej linii. | doc-agents, dev-agents |
| 2026-12-08 | Docstringi konkretne, pełnymi zdaniami (bez gołego „sprawdza”); komentarze nad blokami i pusta linia pod blokami z wcięciem. | decodagents v2 |
| 2026-12-08 | Nazwy deskryptywne; literały kolekcji w zmiennych nad wywołaniem; pobranie ze słownika w osobnej zmiennej; sufiksy `_dic` / `_lst`. | decodagents v2 |
| 2026-12-08 | Kod w pełni obiektowy: klasa-feature, atrybuty w `__init__`, `run()` jako spis treści w ramce, metody w kolejności wywołań, klasy wymiany, funkcje tylko w `tools.py`, cienka orkiestracja. | decodagents v2 |
| 2026-12-09 | Miara logiki zamiast linii, budżety modułów z progiem przekroczenia, „tekst przed kodem”. | decodagents v2 |
| 2026-12-10 | Dokument wydzielony z `AGENTS.md` decodagents i `architecture/standardy-programowania.md` jako wspólny standard zespołu; dopisane zasady logiczne (prostota, liniowość, jedna odpowiedzialność, niezależność modułów, oddzielenie stanu od pomocników), kontrakty dla rzeczy wymiennych, `Jak zaimplementować:` w punktach rozszerzeń, przykład w dokumentacji jako test, test sprawdzany mutacją, zasada dopisywania nowych reguł za zgodą dewelopera. | decodagents v2 |
