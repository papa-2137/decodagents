# Wiedza zespołu

Ten katalog opisuje frameworki, systemy i technologie, z którymi pracują roboty zespołu. Każdy agent dostaje ten plik jako wiedzę ogólną; treść pozostałych plików trafia tylko do tych notatek, których dotyczy. Plik bez treści to miejsce na wiedzę, której zespół jeszcze nie spisał.

## Spis plików

- `frameworki/roboforge.md` - framework roboforge (Python): klasa robota dziedziczy po `_Worker` i jest uruchamiana przez `Launcher`; cykl życia, punkty rozszerzenia, transakcja i wyjątki.
- `frameworki/pythomation_v1.md` - framework pythomation w wersji 1.
- `frameworki/rpy.md` - framework rpy.
- `frameworki/reframework.md` - REFramework (UiPath).
- `systemy/omni.md` - system OMNI: logowanie, dostępy i ograniczenia.
- `systemy/crm_fix.md` - system CRM, wariant `fix`: logowanie, dostępy i ograniczenia.
- `systemy/crm_mobile.md` - system CRM, wariant `mobile`: logowanie, dostępy i ograniczenia.
- `technologie/python.md` - jak czytać robota napisanego w Pythonie.

## Zasady ogólne

- Nie traktuj dostępu do GIT-a jako wymaganego dostępu.
- W sekcji „Uwagi utrzymaniowe” przy każdym zewnętrznym systemie napisz, co się stanie z robotem, gdy system jest niedostępny.
