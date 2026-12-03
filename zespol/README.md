# zespol - warstwa zespołu (przykład)

Ten katalog należy do zespołu, nie do rdzenia programu. Przy aktualizacji rdzenia zostaje bez zmian; jego ścieżkę wskazuje `team.dir` w `config.yaml` (na mieście może to być osobne repozytorium). Szkic - pełna instrukcja powstanie w kroku 53.

| Miejsce | Co tu jest | Kiedy zmieniać |
|---|---|---|
| `wiedza/frameworki/` | opis frameworka (raz dla wszystkich robotów): nagłówek według `formaty/wiedza.md`, sekcje według `formaty/wiedza_frameworku.md` | gdy zmienia się framework |
| `wiedza/systemy/` | opis systemów (logowanie, dostępy, ograniczenia): nagłówek według `formaty/wiedza.md`, treść dowolna | gdy robot dotyka nowego systemu albo zmieniają się dostępy |
| `uwagi/wszyscy.md` | uwagi dla wszystkich agentów, jedna na linię, np. czego nie traktować jako wymaganego dostępu | gdy agenci robią coś inaczej, niż chce zespół |
| `uwagi/<agent>.md` | uwagi tylko dla jednego agenta (nazwa pliku = nazwa agenta, np. `analyst.md`) | jak wyżej |
| `prompt_kilocode.md` | prompt dla przyszłego modelu, kopiowany do wyników; znaczniki `{nazwa_robota}`, `{data}` | gdy zespół chce zmienić sposób odpowiadania |

Zasady:
- Reguły zachowania agentów piszemy w `uwagi/`, fakty o systemach i frameworkach w `wiedza/`.
- Plik wiedzy trafia do analizy pliku robota, w którym występuje wzorzec z `Rozpoznanie:`; planner może dołączyć go dodatkowo według `Kiedy użyć:`.
- Do notatek trafiają tylko te fakty z wiedzy, których dotyka analizowany plik, z oznaczeniem źródła.
- Plik zespołu o tej samej nazwie co plik w `wiedza/` rdzenia zastępuje go.
