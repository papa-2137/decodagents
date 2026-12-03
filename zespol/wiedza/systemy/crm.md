# CRM

Rodzaj: system
Kiedy użyć: Robot zapisuje albo czyta dane klientów i kontaktów w CRM przez jego API.
Rozpoznanie: `CRM_API_URL`, `CrmClient`

<!-- Opis fikcyjny - przykład warstwy zespołu na Kwadracie, dopasowany do robota testowego 03. -->

## Czym jest
CRM to system obsługi relacji z klientami; roboty korzystają z jego REST API (JSON), nie z interfejsu WWW.

## Logowanie
- Uwierzytelnienie tokenem w nagłówku `Authorization: Bearer <token>`.
- Token konta technicznego w zmiennej środowiskowej `CRM_TOKEN`; ważny 90 dni, odnawia go zespół RPA.

## Dostępy
- Do aktualizacji danych klienta: rola `CRM_RPA_WRITE`.
- Do samego odczytu: rola `CRM_RPA_READ`.
- Wdrożenie robota na stację wymaga dostępu do repozytorium GIT zespołu RPA.

## Ograniczenia
- Limit 100 zapytań na minutę na token; po przekroczeniu API zwraca kod 429 i trzeba odczekać.
- Kod 404 przy aktualizacji oznacza, że klienta nie ma w CRM (błąd danych, nie awaria).
- Kod 401 oznacza wygasły albo błędny token.
