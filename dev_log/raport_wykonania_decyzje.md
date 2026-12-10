# decodagents v2 - decyzje (tabela)

> Tabela decyzji faz otwartych; wiersze dopisujemy po każdym kroku. Zamknięta faza przechodzi do `dev_log/raport_wykonania_decyzje_fazy_<litera>.md`. Wpisy kroków i stan: `dev_log/raport_wykonania.md`.
> Archiwum: `raport_wykonania_decyzje_fazy_A-C.md` (kroki 1-14), `raport_wykonania_decyzje_fazy_D.md` (15-18), `raport_wykonania_decyzje_fazy_E.md` (19-26), `raport_wykonania_decyzje_fazy_F.md` (27-31).

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| 32 | Przepis zawiera kompletną działającą technologię „Toy” jako jedyny blok Pythona; test wyciąga ten blok z README i uruchamia przez cały graf | osobna klasa-zabawka w teście, niezależna od dokumentu (mogłaby się z nim rozjechać) | tryb mieszany |
| 32 | Sucha próba w `test_technology_contract.py`: technologia jako plik w `fake_technologies_dir`, lista technologii podmieniana w `make_graph_context(technologies_lst=...)` | podmiana modułu w `sys.modules` (nie sprawdza importu z pliku); udawany UiPath w `tests/` (niepotrzebny, kontrakt pokrywa Toy) | tryb mieszany |
| 32 | Nazwę nowej technologii z projektem przykładowym dopisuje się ręcznie do `parametrize` testu kontraktu (opisane w README, krok 4) | automatyczne wykrywanie katalogów `tests/przyklady/*` (więcej kodu w teście) | tryb mieszany |
