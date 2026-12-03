# OMNI

Rodzaj: system
Kiedy użyć: Robot pracuje na danych klientów w systemie OMNI (wyszukiwanie klienta, podgląd kartoteki).
Rozpoznanie: `OMNI_URL`, `OmniPage`

<!-- Opis fikcyjny - przykład warstwy zespołu na Kwadracie, dopasowany do robota testowego 03. -->

## Czym jest
OMNI to wewnętrzny system kartotek klientów, dostępny przez przeglądarkę (aplikacja WWW).

## Logowanie
- Formularz logowania na stronie startowej OMNI; robot loguje się kontem technicznym.
- Login i hasło konta technicznego w zmiennych środowiskowych `OMNI_USER` i `OMNI_PASSWORD` stacji robota.
- Sesja wygasa po 30 minutach bezczynności - dłuższe przetwarzanie wymaga ponownego logowania.
- Po trzech błędnych logowaniach konto blokuje się na 15 minut.

## Dostępy
- Do odczytu kartoteki klienta: rola `OMNI_RPA_READ`.
- Do zmiany danych klienta: rola `OMNI_RPA_WRITE` (robot 03 tylko czyta).
- Wdrożenie robota na stację wymaga dostępu do repozytorium GIT zespołu RPA.

## Ograniczenia
- Wyszukiwarka klientów zwraca najwyżej 50 wyników; wyszukiwanie po numerze klienta zwraca jeden wynik albo komunikat "Nie znaleziono klienta".
- Przerwa serwisowa codziennie 23:00-23:30 - logowanie niemożliwe.
